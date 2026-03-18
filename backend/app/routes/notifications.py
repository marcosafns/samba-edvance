# app/routes/notifications.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_role, get_current_user
from app.models.base_models import User
from app.models.exam import Exam, ExamStatus, ExamTeacherAssignment, ExamDisciplineQuota, Question

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", dependencies=[Depends(require_role("COORDINATOR", "ADMIN", "TEACHER"))])
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_roles = {r.name for r in current_user.roles}
    notifications = []

    if "COORDINATOR" in user_roles or "ADMIN" in user_roles:
        collecting = db.query(Exam).filter(Exam.status == ExamStatus.COLLECTING).all()
        for exam in collecting:
            quotas = {q.discipline_id: q.quota for q in exam.discipline_quotas}
            total_quota = sum(quotas.values())

            submitted = (
                db.query(Question)
                .filter(
                    Question.exam_id == exam.id,
                    Question.state.in_(("submitted", "approved")),
                )
                .count()
            )

            # FIX: quota=0 sem questões não é "pronto" — só notifica se há questões
            if submitted == 0:
                continue

            if total_quota > 0 and submitted >= total_quota:
                notifications.append({
                    "id":       f"ready_{exam.id}",
                    "type":     "ready_to_lock",
                    "exam_id":  exam.id,
                    "title":    exam.title,
                    "message":  f'"{exam.title}" está completo e pronto para ser travado.',
                    "link":     f"/dashboard/coordenador/simulados/{exam.id}",
                })
            elif total_quota == 0 and submitted > 0:
                # Sem cota mas há questões: notifica que há envios
                notifications.append({
                    "id":       f"submitted_{exam.id}",
                    "type":     "submitted",
                    "exam_id":  exam.id,
                    "title":    exam.title,
                    "message":  f'"{exam.title}" recebeu {submitted} questão(ões) (sem cota definida).',
                    "link":     f"/dashboard/coordenador/simulados/{exam.id}",
                })
            elif total_quota > 0 and submitted > 0:
                remaining = total_quota - submitted
                notifications.append({
                    "id":       f"progress_{exam.id}",
                    "type":     "submitted",
                    "exam_id":  exam.id,
                    "title":    exam.title,
                    "message":  f'"{exam.title}" recebeu questões. Faltam {remaining}.',
                    "link":     f"/dashboard/coordenador/simulados/{exam.id}",
                })

    if "TEACHER" in user_roles:
        assignments = (
            db.query(ExamTeacherAssignment)
            .filter(ExamTeacherAssignment.teacher_user_id == current_user.id)
            .all()
        )
        # Agrupa por exam_id para uma notificação por simulado
        exam_ids = list({a.exam_id for a in assignments})
        exams = db.query(Exam).filter(
            Exam.id.in_(exam_ids),
            Exam.status == ExamStatus.COLLECTING,
        ).all()

        for exam in exams:
            exam_assignments = [a for a in assignments if a.exam_id == exam.id]
            total_quota = 0
            submitted_total = 0

            for a in exam_assignments:
                # FIX: cota e submitted filtrados pela disciplina do assignment
                quota_row = db.query(ExamDisciplineQuota).filter_by(
                    exam_id=exam.id, discipline_id=a.discipline_id
                ).first()
                quota = quota_row.quota if quota_row else 0
                total_quota += quota

                submitted = (
                    db.query(Question)
                    .filter(
                        Question.exam_id == exam.id,
                        Question.author_user_id == current_user.id,
                        Question.discipline_id == a.discipline_id,
                        Question.state.in_(("submitted", "approved")),
                    )
                    .count()
                )
                submitted_total += submitted

            # Notifica só se há cota definida E ainda falta enviar
            if total_quota > 0 and submitted_total < total_quota:
                faltam = total_quota - submitted_total
                notifications.append({
                    "id":       f"pending_{exam.id}_{current_user.id}",
                    "type":     "pending_questions",
                    "exam_id":  exam.id,
                    "title":    exam.title,
                    "message":  f'Faltam {faltam} questão(ões) em "{exam.title}".',
                    "link":     f"/dashboard/professor/simulados/{exam.id}",
                })

    return notifications