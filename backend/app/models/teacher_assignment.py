# =============================================================================
# app/models/teacher_assignment.py
# =============================================================================
#
# ATENÇÃO:
# O modelo TeacherClassSubject foi movido para:
#
#     app/models/exam.py
#
# Isso foi feito para centralizar as entidades usadas pelo módulo
# de simulados (Exam module).
#
# Este arquivo permanece apenas para evitar erros de importação
# em rotas antigas.
#
# =============================================================================

from app.models.exam import TeacherClassSubject

__all__ = ["TeacherClassSubject"]
