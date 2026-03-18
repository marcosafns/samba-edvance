from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.db import get_db

from app.models.exam import TeacherClassSubject
from app.models.base_models import User
from app.models.school import SchoolClass
from app.models.models import Discipline

from app.schemas.teacher_assignment import (
    TeacherAssignmentCreate,
    TeacherAssignmentOut,
)

router = APIRouter(
    prefix="/teacher-assignments",
    tags=["Teacher Assignments"]
)


# ---------------------------------------------------------
# Criar vínculo
# ---------------------------------------------------------

@router.post("", response_model=TeacherAssignmentOut)
def create_assignment(
    data: TeacherAssignmentCreate,
    db: Session = Depends(get_db)
):

    # Bloqueia duplicata do mesmo professor
    existing = db.execute(
        select(TeacherClassSubject).where(
            TeacherClassSubject.teacher_user_id == data.teacher_user_id,
            TeacherClassSubject.class_id == data.class_id,
            TeacherClassSubject.discipline_id == data.discipline_id
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Este professor já está vinculado a essa disciplina nessa turma.")

    # Bloqueia outro professor na mesma turma+disciplina
    outro = db.execute(
        select(TeacherClassSubject).where(
            TeacherClassSubject.class_id == data.class_id,
            TeacherClassSubject.discipline_id == data.discipline_id
        )
    ).scalar_one_or_none()
    if outro:
        teacher = db.get(User, outro.teacher_user_id)
        nome = teacher.name if teacher else f"Professor #{outro.teacher_user_id}"
        raise HTTPException(
            400,
            f"Essa disciplina já está vinculada a {nome} nessa turma. Remova o vínculo anterior primeiro."
        )

    obj = TeacherClassSubject(**data.dict())

    db.add(obj)
    db.commit()
    db.refresh(obj)

    teacher = db.get(User, obj.teacher_user_id)
    school_class = db.get(SchoolClass, obj.class_id)
    discipline = db.get(Discipline, obj.discipline_id)

    return {
        "id": obj.id,
        "teacher_user_id": obj.teacher_user_id,
        "class_id": obj.class_id,
        "discipline_id": obj.discipline_id,
        "teacher_name": teacher.name,
        "class_name": school_class.name,
        "discipline_name": discipline.name,
    }


# ---------------------------------------------------------
# Listar vínculos
# ---------------------------------------------------------

@router.get("", response_model=list[TeacherAssignmentOut])
def list_assignments(db: Session = Depends(get_db)):

    rows = db.execute(
        select(
            TeacherClassSubject,
            User.name,
            SchoolClass.name,
            Discipline.name
        )
        .join(User, User.id == TeacherClassSubject.teacher_user_id)
        .join(SchoolClass, SchoolClass.id == TeacherClassSubject.class_id)
        .join(Discipline, Discipline.id == TeacherClassSubject.discipline_id)
    ).all()

    result = []

    for obj, teacher, class_name, discipline in rows:

        result.append(
            {
                "id": obj.id,
                "teacher_user_id": obj.teacher_user_id,
                "class_id": obj.class_id,
                "discipline_id": obj.discipline_id,
                "teacher_name": teacher,
                "class_name": class_name,
                "discipline_name": discipline,
            }
        )

    return result


# ---------------------------------------------------------
# Remover vínculo
# ---------------------------------------------------------

@router.delete("/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db)
):

    obj = db.get(TeacherClassSubject, assignment_id)

    if not obj:
        raise HTTPException(404, "Vínculo não encontrado")

    db.delete(obj)
    db.commit()

    return {"ok": True}