# -*- coding: utf-8 -*-
"""
ROTAS DO MÓDULO DE SIMULADOS

Fluxo principal do sistema:

1️⃣ Coordenador cria o simulado
2️⃣ Coordenador vincula turmas
3️⃣ Coordenador define cotas por disciplina
4️⃣ Coordenador atribui professores
5️⃣ Professores alimentam questões
6️⃣ Sistema acompanha progresso
7️⃣ Coordenador trava o simulado

PASSO 9 (ATUALIZAÇÕES):
- Atualização automática do progresso de professores
- Sincronização de cotas
"""

from typing import List, Dict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

# -----------------------------------
# DEPENDÊNCIAS DE INFRAESTRUTURA
# -----------------------------------

from app.core.db import get_db
from app.core.deps import require_role
from app.core.security import get_current_user

# -----------------------------------
# MODELOS
# -----------------------------------

from app.models.base_models import User
from app.models.models import Discipline
from app.models.school import SchoolClass

from app.models.exam import (
    Exam,
    ExamStatus,
    AnswerSource,
    ExamClassAssignment,
    ExamDisciplineQuota,
    ExamTeacherAssignment,
    Question,
    QuestionOption,
    ExamQuestionLink,
)

# relação professor x turma x disciplina
from app.models.teacher_assignment import TeacherClassSubject

# -----------------------------------
# SCHEMAS
# -----------------------------------

from app.schemas.exam import (
    ExamCreate,
    ExamOut,
    AssignClassesIn,
    SetQuotasIn,
    AssignTeachersIn,
    QuestionCreate,
    BulkPasteIn,
)

# -----------------------------------
# SERVICES
# -----------------------------------

from app.services.question_parser import parse_pasted_questions
from app.services.progress_service import (
    record_question_added,
    sync_quota_change,
)

# -----------------------------------
# ROUTER
# -----------------------------------

router = APIRouter(prefix="/exams", tags=["exams"])


# ============================================================
# LISTAR E DETALHAR SIMULADOS
# ============================================================

@router.get("/", response_model=List[ExamOut])
def list_exams(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna todos os simulados. Coord/Admin veem tudo; professores veem os seus."""
    from app.models.base_models import User as _User
    _u = db.get(_User, current_user.id)
    roles = {r.name for r in (_u.roles if _u else [])}
    is_coord = "COORDINATOR" in roles or "ADMIN" in roles

    if is_coord:
        return db.query(Exam).order_by(Exam.created_at.desc()).all()

    from app.models.exam import ExamTeacherAssignment
    ids = [r[0] for r in (
        db.query(ExamTeacherAssignment.exam_id)
        .filter(ExamTeacherAssignment.teacher_user_id == current_user.id)
        .distinct().all()
    )]
    return db.query(Exam).filter(Exam.id.in_(ids)).order_by(Exam.created_at.desc()).all()


@router.get("/{exam_id}", response_model=ExamOut)
def get_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna um simulado pelo ID."""
    return _get_exam_or_404(db, exam_id)



# ============================================================
# HELPERS
# ============================================================

def _get_exam_or_404(db: Session, exam_id: int) -> Exam:
    """Busca simulado ou retorna erro."""
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Simulado não encontrado.")
    return exam


def _assert_status(exam: Exam, allowed: List[ExamStatus]):
    """Valida se o status do simulado permite a ação."""
    if exam.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Ação inválida no status atual ({exam.status})."
        )


def _validate_options_count(exam: Exam, options: List[Dict]):
    """Valida se alternativas estão corretas."""
    labels = {opt["label"].upper() for opt in options}

    needed = {"A", "B", "C", "D"} if exam.options_count == 4 else {
        "A", "B", "C", "D", "E"}

    if labels != needed:
        raise HTTPException(
            status_code=400,
            detail=f"Alternativas inválidas. Esperado {sorted(needed)}"
        )


def _teacher_can_feed(db, exam, current_user, class_id, discipline_id):
    """Verifica se professor pode alimentar questões."""
    assign = db.query(ExamTeacherAssignment).filter_by(
        exam_id=exam.id,
        class_id=class_id,
        discipline_id=discipline_id,
        teacher_user_id=current_user.id
    ).first()

    if not assign:
        raise HTTPException(
            status_code=403,
            detail="Professor não atribuído a esta turma/disciplina"
        )


def _next_order_idx(db: Session, exam_id: int) -> int:
    """Define ordem das questões no simulado."""
    max_order = db.query(func.max(ExamQuestionLink.order_idx)).filter(
        ExamQuestionLink.exam_id == exam_id
    ).scalar()

    return (max_order or 0) + 1


# ============================================================
# CRIAR SIMULADO
# ============================================================

@router.post(
    "/",
    response_model=ExamOut,
    dependencies=[Depends(require_role("COORDINATOR"))],
)
def create_exam(
    data: ExamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Coordenador cria um novo simulado."""

    if data.options_count not in (4, 5):
        raise HTTPException(
            status_code=400,
            detail="options_count deve ser 4 ou 5"
        )

    exam = Exam(
        title=data.title,
        area=data.area,
        options_count=data.options_count,
        answer_source=data.answer_source,
        status=ExamStatus.COLLECTING,
        created_by_user_id=current_user.id,
    )

    db.add(exam)
    db.commit()
    db.refresh(exam)

    return exam


# ============================================================
# ATRIBUIR TURMAS
# ============================================================

@router.post(
    "/{exam_id}/assign-classes",
    dependencies=[Depends(require_role("COORDINATOR"))],
)
def assign_classes(
    exam_id: int,
    payload: AssignClassesIn,
    db: Session = Depends(get_db),
):
    """Coordenador vincula turmas ao simulado."""

    exam = _get_exam_or_404(db, exam_id)

    classes = db.query(SchoolClass).filter(
        SchoolClass.id.in_(payload.class_ids)
    ).all()

    if len(classes) != len(payload.class_ids):
        raise HTTPException(
            status_code=400,
            detail="Há turmas inválidas."
        )

    existing = {x.class_id for x in exam.class_assignments}

    for cid in payload.class_ids:
        if cid not in existing:
            db.add(
                ExamClassAssignment(
                    exam_id=exam.id,
                    class_id=cid,
                )
            )

    db.commit()

    return {"detail": "Turmas atribuídas."}


@router.get(
    "/{exam_id}/classes",
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN", "TEACHER"))],
)
def list_exam_classes(
    exam_id: int,
    db: Session = Depends(get_db),
):
    """Retorna as turmas vinculadas a um simulado."""
    exam = _get_exam_or_404(db, exam_id)
    result = []
    for a in exam.class_assignments:
        cls = db.get(SchoolClass, a.class_id)
        if cls:
            result.append({
                "class_id":   cls.id,
                "class_name": cls.name,
            })
    return result


# ============================================================
# DEFINIR COTAS
# ============================================================

@router.post(
    "/{exam_id}/quotas",
    dependencies=[Depends(require_role("COORDINATOR"))],
)
def set_quotas(
    exam_id: int,
    payload: SetQuotasIn,
    db: Session = Depends(get_db),
):
    """Define número de questões por disciplina."""

    exam = _get_exam_or_404(db, exam_id)

    existing = {q.discipline_id: q for q in exam.discipline_quotas}

    for it in payload.items:

        if it.quota <= 0:
            # quota=0 significa remover a cota existente
            if it.discipline_id in existing:
                db.delete(existing[it.discipline_id])
                sync_quota_change(db, exam.id, it.discipline_id, 0)
            continue

        if it.discipline_id in existing:
            existing[it.discipline_id].quota = it.quota
        else:
            db.add(
                ExamDisciplineQuota(
                    exam_id=exam.id,
                    discipline_id=it.discipline_id,
                    quota=int(it.quota),
                )
            )

        # sincroniza progresso
        sync_quota_change(db, exam.id, it.discipline_id, it.quota)

    db.commit()

    return {"detail": "Cotas definidas."}


# ============================================================
# ATRIBUIR PROFESSORES
# ============================================================

@router.post(
    "/{exam_id}/assign-teachers",
    dependencies=[Depends(require_role("COORDINATOR"))],
)
def assign_teachers(
    exam_id: int,
    payload: AssignTeachersIn,
    db: Session = Depends(get_db),
):
    """Vincula professores ao simulado."""

    exam = _get_exam_or_404(db, exam_id)

    for it in payload.items:

        # Verifica se professor ministra essa disciplina nessa turma
        exists = db.query(TeacherClassSubject).filter_by(
            class_id=it.class_id,
            discipline_id=it.discipline_id,
            teacher_user_id=it.teacher_user_id,
        ).first()
        if not exists:
            raise HTTPException(
                status_code=400,
                detail=f"Professor {it.teacher_user_id} não ministra essa disciplina nessa turma."
            )

        # Bloqueia duplicata: outra pessoa já atribuída a essa disciplina+turma
        duplicate = db.query(ExamTeacherAssignment).filter_by(
            exam_id=exam.id,
            class_id=it.class_id,
            discipline_id=it.discipline_id,
        ).first()
        if duplicate and duplicate.teacher_user_id != it.teacher_user_id:
            raise HTTPException(
                status_code=400,
                detail=f"Essa disciplina já está atribuída a outro professor nessa turma."
            )

        # Evita duplicata do mesmo professor
        already = db.query(ExamTeacherAssignment).filter_by(
            exam_id=exam.id,
            class_id=it.class_id,
            discipline_id=it.discipline_id,
            teacher_user_id=it.teacher_user_id,
        ).first()
        if already:
            continue  # já atribuído, ignora silenciosamente

        db.add(
            ExamTeacherAssignment(
                exam_id=exam.id,
                class_id=it.class_id,
                discipline_id=it.discipline_id,
                teacher_user_id=it.teacher_user_id,
            )
        )

    db.commit()

    return {"detail": "Professores atribuídos."}


@router.get(
    "/{exam_id}/teacher-assignments",
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN", "TEACHER"))],
)
def list_teacher_assignments(
    exam_id: int,
    db: Session = Depends(get_db),
):
    """Lista todos os professores atribuídos ao simulado."""
    exam = _get_exam_or_404(db, exam_id)
    return [
        {
            "id":              a.id,
            "exam_id":         exam_id,
            "teacher_user_id": a.teacher_user_id,
            "class_id":        a.class_id,
            "discipline_id":   a.discipline_id,
        }
        for a in exam.teacher_assignments
    ]


@router.delete(
    "/{exam_id}/teacher-assignments/{assignment_id}",
    status_code=204,
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN"))],
)
def delete_teacher_assignment(
    exam_id: int,
    assignment_id: int,
    db: Session = Depends(get_db),
):
    """Remove um professor atribuído ao simulado."""
    exam = _get_exam_or_404(db, exam_id)
    assignment = next(
        (a for a in exam.teacher_assignments if a.id == assignment_id), None
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Atribuição não encontrada.")
    db.delete(assignment)
    db.commit()
    return None


@router.get(
    "/{exam_id}/teacher-subjects",
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN"))],
)
def list_teacher_subjects_for_exam(
    exam_id: int,
    teacher_user_id: int,
    class_id: int,
    db: Session = Depends(get_db),
):
    """Retorna as disciplinas que um professor ministra numa turma específica.
    Usado pelo modal de atribuição para filtrar disciplinas válidas."""
    rows = db.query(TeacherClassSubject).filter_by(
        teacher_user_id=teacher_user_id,
        class_id=class_id,
    ).all()
    from app.models.models import Discipline
    result = []
    for r in rows:
        disc = db.get(Discipline, r.discipline_id)
        if disc:
            result.append({"id": disc.id, "name": disc.name})
    return result


# ============================================================
# TRAVAR SIMULADO
# ============================================================

@router.post(
    "/{exam_id}/lock",
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN"))],
)
def lock_exam(
    exam_id: int,
    db: Session = Depends(get_db),
):
    """Trava o simulado — professores não podem mais enviar questões."""
    exam = _get_exam_or_404(db, exam_id)
    if exam.status not in (ExamStatus.COLLECTING, ExamStatus.REVIEW):
        raise HTTPException(
            status_code=400,
            detail=f"Não é possível travar um simulado com status '{exam.status}'."
        )
    exam.status = ExamStatus.LOCKED
    db.add(exam); db.commit(); db.refresh(exam)
    return {"detail": "Simulado travado.", "status": exam.status.value}


# ============================================================
# DESTRAVAR SIMULADO
# ============================================================

@router.post(
    "/{exam_id}/unlock",
    dependencies=[Depends(require_role("COORDINATOR", "ADMIN"))],
)
def unlock_exam(
    exam_id: int,
    db: Session = Depends(get_db),
):
    """Destrava o simulado — volta para COLLECTING e apaga PDFs gerados."""
    import shutil
    from pathlib import Path

    exam = _get_exam_or_404(db, exam_id)
    if exam.status not in (ExamStatus.LOCKED, ExamStatus.GENERATED, ExamStatus.PUBLISHED):
        raise HTTPException(
            status_code=400,
            detail=f"Não é possível destravar um simulado com status '{exam.status}'."
        )

    # Apaga PDFs gerados — resolve o caminho sem importar pdf_generator
    try:
        from app.services.pdf_generator import exam_storage_dir
        storage = exam_storage_dir(exam_id)
        if storage.exists():
            shutil.rmtree(str(storage), ignore_errors=True)
    except Exception as pdf_err:
        # Não falha o unlock se não conseguir apagar os PDFs
        print(f"[unlock] aviso ao apagar PDFs: {pdf_err}")
        try:
            from app.core.settings import settings
            storage_base = getattr(settings, "STORAGE_DIR", None) or "/app/storage"
            storage = Path(storage_base) / "exams" / str(exam_id)
            if storage.exists():
                shutil.rmtree(str(storage), ignore_errors=True)
        except Exception:
            pass

    exam.status = ExamStatus.COLLECTING
    db.add(exam); db.commit(); db.refresh(exam)
    return {"detail": "Simulado destravado.", "status": exam.status.value}


# ============================================================
# MY-ASSIGNMENT  (professor logado)
# ============================================================

@router.get("/{exam_id}/my-assignment")
def get_my_assignment(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna a(s) atribuição(ões) do professor logado neste simulado.
    O frontend usa isso para descobrir class_id e discipline_id ao criar questões."""
    exam = _get_exam_or_404(db, exam_id)

    rows = db.query(ExamTeacherAssignment).filter_by(
        exam_id=exam.id,
        teacher_user_id=current_user.id,
    ).all()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="Você não possui atribuição neste simulado."
        )

    assignments = []
    from app.models.models import Discipline
    from app.models.exam import ExamDisciplineQuota, Question as _Question

    for r in rows:
        cls  = db.get(SchoolClass, r.class_id)
        disc = db.get(Discipline, r.discipline_id)

        # Conta questões enviadas por este professor para esta disciplina NESTA TURMA
        submitted = (
            db.query(_Question)
            .filter_by(exam_id=exam_id, discipline_id=r.discipline_id,
                       author_user_id=current_user.id, class_id=r.class_id)
            .filter(_Question.state.in_(("submitted", "approved")))
            .count()
        )
        # Cota definida para esta disciplina
        quota_row = db.query(ExamDisciplineQuota).filter_by(
            exam_id=exam_id, discipline_id=r.discipline_id
        ).first()
        quota = quota_row.quota if quota_row else 0
        # quota_defined=True quando coordenador definiu um valor > 0
        # quota_defined=False quando não há quota configurada (quota=0 ou sem registro)
        quota_defined = quota_row is not None and quota_row.quota > 0

        assignments.append({
            "id":              r.id,
            "exam_id":         exam_id,
            "teacher_user_id": current_user.id,
            "class_id":        r.class_id,
            "class_name":      cls.name  if cls  else f"Turma #{r.class_id}",
            "discipline_id":   r.discipline_id,
            "discipline_name": disc.name if disc else f"Disciplina #{r.discipline_id}",
            "submitted":       submitted,
            "quota":           quota,
            "quota_defined":   quota_defined,
        })

    # Retorna o primeiro diretamente + lista completa em "assignments"
    first = assignments[0]
    return {**first, "assignments": assignments}


# ============================================================
# PROGRESSO DO SIMULADO
# ============================================================

@router.get("/{exam_id}/progress")
def exam_progress(
    exam_id: int,
    db: Session = Depends(get_db),
):
    """Mostra progresso de alimentação de questões."""

    exam = _get_exam_or_404(db, exam_id)

    quotas = {q.discipline_id: q.quota for q in exam.discipline_quotas}

    q_counts = (
        db.query(Question.discipline_id)
        .filter(Question.exam_id == exam.id)
        .all()
    )

    agg: Dict[int, int] = {}

    for (disc_id,) in q_counts:
        agg[disc_id] = agg.get(disc_id, 0) + 1

    items = []

    for disc_id, quota_total in quotas.items():
        items.append(
            {
                "discipline_id": disc_id,
                "quota": quota_total,
                "submitted": agg.get(disc_id, 0),
                "remaining": max(0, quota_total - agg.get(disc_id, 0)),
            }
        )

    return {
        "exam_id": exam.id,
        "status": exam.status,
        "disciplines": items,
    }


# ============================================================
# DEBUG — inspecionar questões por turma (remover em prod)
# ============================================================
@router.get("/{exam_id}/debug-questions")
def debug_questions(exam_id: int, db: Session = Depends(get_db)):
    from app.models.exam import Question as _Q
    from app.models.models import Discipline
    from app.models.school import SchoolClass
    rows = db.query(_Q).filter_by(exam_id=exam_id).all()
    result = []
    for q in rows:
        cls  = db.get(SchoolClass, q.class_id)
        disc = db.get(Discipline, q.discipline_id)
        result.append({
            "id": q.id,
            "class_id": q.class_id,
            "class_name": cls.name if cls else None,
            "discipline_id": q.discipline_id,
            "discipline_name": disc.name if disc else None,
            "author_user_id": q.author_user_id,
            "state": str(q.state),
        })
    # Group summary
    from collections import Counter
    summary = Counter((r["class_name"], r["discipline_name"]) for r in result)
    return {"total": len(result), "summary": dict(summary), "questions": result}
