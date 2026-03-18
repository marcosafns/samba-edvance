# app/routes/pdf.py
# -*- coding: utf-8 -*-
"""
Rotas de PDF:
  POST /exams/{id}/pdf/generate   — gera caderno + OMR (COORDINATOR)
  GET  /exams/{id}/pdf/download   — download individual por aluno
  GET  /exams/{id}/pdf/status     — quais turmas já têm PDFs gerados
  GET  /exams/{id}/pdf/batch      — download em lote por turma

Nomes salvos pelo gerador (pdf_generator.py):
  caderno_{RA_DIGITS}_{NOME_TRUNCADO}.pdf
  resposta_{RA_DIGITS}_{NOME_TRUNCADO}_V1.pdf   (ou omr_exam{id}_student{id}_V1.pdf no formato antigo)

Nomes de download entregues ao browser:
  caderno_000XXXXX-D_PrimeiroNome.pdf
  resposta_000XXXXX-D_PrimeiroNome_V1.pdf

Lote:
  TurmaXX_cadernos.pdf / TurmaXX_omr.pdf / TurmaXX_individual.zip
"""

from __future__ import annotations

import glob
import logging
import os
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_role
from app.core.security import get_current_user
from app.core.settings import settings
from app.models.base_models import User
from app.models.exam import Exam, ExamStatus
from app.models.school import SchoolClass, Student

logger = logging.getLogger(__name__)
router = APIRouter(tags=["pdf"])


# ---------------------------------------------------------------------------
# Importação lazy do gerador
# ---------------------------------------------------------------------------

def _pdf_gen():
    try:
        from app.services import pdf_generator as _pg
        return _pg
    except Exception as exc:
        logger.error("pdf_generator unavailable: %s", exc)
        raise HTTPException(500, f"Módulo de geração de PDF indisponível: {exc}")


# ---------------------------------------------------------------------------
# Helpers de caminho
# ---------------------------------------------------------------------------

def _storage_root() -> str:
    raw = getattr(settings, "STORAGE_DIR", None) or "/app/storage"
    if os.path.isabs(raw):
        return raw
    return os.path.join("/app", raw)


def _exam_dir(exam_id: int) -> str:
    return os.path.join(_storage_root(), "exams", str(exam_id))


# ---------------------------------------------------------------------------
# Helpers de RA
# ---------------------------------------------------------------------------

def _ra_digits(student: Student) -> str:
    """
    Retorna os dígitos do RA exatamente como o banco os armazena,
    removendo apenas traços/espaços (sem reordenar nem reformatar).
    Ex: '0001107152914' -> '0001107152914'
        '000109513405X' -> '000109513405'  (X não é dígito)
    """
    raw = str(
        getattr(student, "ra", "")
        or getattr(student, "number", "")
        or student.id
    )
    return re.sub(r"\D", "", raw)


def _ra_display(student: Student) -> str:
    """
    RA formatado para nome de download: 000XXXXXXXX-D
    Usa os últimos 10 dígitos para compatibilidade com o formato de exibição.
    """
    digits = _ra_digits(student)
    last10 = digits[-10:] if len(digits) >= 10 else digits
    if len(last10) >= 2:
        return f"000{last10[:-1]}-{last10[-1]}"
    return digits or f"id{student.id}"


def _sanitize(text: str, max_len: int = 20) -> str:
    """Remove acentos e caracteres especiais para uso em nomes de arquivo."""
    # Tabela 48×48 verificada par a par
    _TR = str.maketrans(
        "áàãâäéèêëíìîïóòõôöúùûüçñÁÀÃÂÄÉÈÊËÍÌÎÏÓÒÕÔÖÚÙÛÜÇÑ",
        "aaaaaeeeeiiiiooooouuuucnAAAAAEEEEIIIIOOOOOUUUUCN",
    )
    text = (text or "").strip().translate(_TR)
    text = re.sub(r"[^\w\-]", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text[:max_len] or "x"


def _first_name_safe(student: Student) -> str:
    return _sanitize((student.name or "").split()[0], max_len=15) if student.name else f"aluno{student.id}"


# ---------------------------------------------------------------------------
# Localização de arquivos existentes
#
# Estratégia: glob por prefixo usando os dígitos brutos do RA.
# O pdf_generator salva como: caderno_{RA_DIGITS}_{NOME}.pdf
# Fallback para o formato antigo: booklet_exam{id}_student{id}.pdf
# ---------------------------------------------------------------------------

def _find_booklet(base_dir: str, exam_id: int, student: Student) -> Optional[str]:
    """Retorna o caminho do caderno se existir, ou None."""
    ra = _ra_digits(student)

    # 1. Novo formato: caderno_{ra_digits}*.pdf  (glob)
    if ra:
        matches = glob.glob(os.path.join(base_dir, f"caderno_{ra}*.pdf"))
        if matches:
            return matches[0]

    # 2. Formato antigo: booklet_exam{id}_student{id}.pdf
    old = os.path.join(base_dir, f"booklet_exam{exam_id}_student{student.id}.pdf")
    if os.path.isfile(old):
        return old

    return None


def _find_omr(base_dir: str, exam_id: int, student: Student) -> Optional[str]:
    """Retorna o caminho da folha OMR/resposta se existir, ou None."""
    ra = _ra_digits(student)

    # 1. Novo formato: resposta_{ra_digits}*.pdf  (glob)
    if ra:
        matches = glob.glob(os.path.join(base_dir, f"resposta_{ra}*.pdf"))
        if matches:
            return matches[0]

    # 2. Formato antigo: omr_exam{id}_student{id}_V1.pdf
    old = os.path.join(base_dir, f"omr_exam{exam_id}_student{student.id}_V1.pdf")
    if os.path.isfile(old):
        return old

    return None


# ---------------------------------------------------------------------------
# Helpers de banco
# ---------------------------------------------------------------------------

def _get_exam_or_404(db: Session, exam_id: int) -> Exam:
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(404, "Simulado não encontrado.")
    return exam


def _get_student_or_404(db: Session, student_id: int) -> Student:
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(404, f"Aluno {student_id} não encontrado.")
    return st


def _class_slug(cls: SchoolClass) -> str:
    return _sanitize(cls.name or str(cls.id), max_len=12)


# ---------------------------------------------------------------------------
# POST /exams/{exam_id}/pdf/generate
# ---------------------------------------------------------------------------

@router.post(
    "/exams/{exam_id}/pdf/generate",
    dependencies=[Depends(require_role("COORDINATOR"))],
)
def generate_pdfs(
    exam_id: int,
    class_id: Optional[int] = None,
    student_id: Optional[int] = None,
    logo_path: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Gera PDFs para uma turma (class_id) ou um aluno (student_id). Exame precisa estar LOCKED."""
    exam = _get_exam_or_404(db, exam_id)

    if exam.status != ExamStatus.LOCKED:
        raise HTTPException(400, "Exame precisa estar LOCKED para gerar PDFs.")
    if class_id is None and student_id is None:
        raise HTTPException(400, "Informe class_id (turma) OU student_id (aluno).")
    if class_id is not None and student_id is not None:
        raise HTTPException(400, "Informe apenas um: class_id OU student_id.")

    pg = _pdf_gen()
    try:
        if class_id is not None:
            cls = db.get(SchoolClass, class_id)
            if not cls:
                raise HTTPException(400, "Turma inválida.")
            result = pg.generate_exam_pdfs_for_class(db, exam, class_id, logo_path=logo_path)
            return {"detail": "PDFs gerados para a turma.", "result": result}
        else:
            st = _get_student_or_404(db, student_id)
            result = pg.generate_exam_pdfs_for_student(db, exam, st.id, logo_path=logo_path)
            return {"detail": "PDFs gerados para o aluno.", "result": result}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Erro ao gerar PDFs exam=%s", exam_id)
        raise HTTPException(500, f"Erro interno ao gerar PDFs: {exc}") from exc


# ---------------------------------------------------------------------------
# GET /exams/{exam_id}/pdf/download   — individual por aluno
# ---------------------------------------------------------------------------

@router.get("/exams/{exam_id}/pdf/download")
def download_pdf(
    exam_id: int,
    student_id: int,
    type: Literal["booklet", "answer_sheet"] = "booklet",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Download de caderno ou cartão-resposta de um aluno.
    Localiza o arquivo via glob pelo RA bruto, com fallback para formato antigo.
    Nome de download: caderno_000XXXXX-D_PrimeiroNome.pdf
    """
    _get_exam_or_404(db, exam_id)
    student  = _get_student_or_404(db, student_id)
    base_dir = _exam_dir(exam_id)

    try:
        if type == "booklet":
            file_path = _find_booklet(base_dir, exam_id, student)
            dl_name   = f"{_ra_display(student)}_{_first_name_safe(student)}_caderno.pdf"
        else:
            file_path = _find_omr(base_dir, exam_id, student)
            dl_name   = f"{_ra_display(student)}_{_first_name_safe(student)}_resposta.pdf"
    except Exception as exc:
        logger.exception("Erro ao localizar PDF student=%s", student_id)
        raise HTTPException(500, f"Erro ao localizar arquivo: {exc}") from exc

    if not file_path:
        ra = _ra_digits(student)
        existing = sorted(os.listdir(base_dir))[:10] if os.path.isdir(base_dir) else []
        logger.warning(
            "PDF não encontrado | student=%s ra=%s base=%s | existentes=%s",
            student_id, ra, base_dir, existing,
        )
        raise HTTPException(
            404,
            f"PDF não encontrado para {student.name!r} (RA: {ra}). "
            "Gere os cadernos antes de baixar.",
        )

    return FileResponse(path=file_path, filename=dl_name, media_type="application/pdf")


# ---------------------------------------------------------------------------
# GET /exams/{exam_id}/pdf/status
# ---------------------------------------------------------------------------

@router.get("/exams/{exam_id}/pdf/status")
def pdf_status(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna, por turma vinculada, quantos PDFs já foram gerados."""
    from app.models.exam import ExamClassAssignment

    _get_exam_or_404(db, exam_id)
    base_dir    = _exam_dir(exam_id)
    assignments = db.query(ExamClassAssignment).filter_by(exam_id=exam_id).all()
    result      = []

    for ca in assignments:
        cls = db.get(SchoolClass, ca.class_id)
        if not cls:
            continue

        students = db.query(Student).filter_by(class_id=ca.class_id).all()

        if not students:
            result.append({
                "class_id": ca.class_id, "class_name": cls.name,
                "generated": False, "students_total": 0, "students_done": 0,
            })
            continue

        done = sum(
            1 for st in students
            if _find_booklet(base_dir, exam_id, st) and _find_omr(base_dir, exam_id, st)
        )

        result.append({
            "class_id":       ca.class_id,
            "class_name":     cls.name,
            "generated":      done == len(students),
            "students_total": len(students),
            "students_done":  done,
        })

    return result


# ---------------------------------------------------------------------------
# GET /exams/{exam_id}/pdf/batch   — lote por turma
# ---------------------------------------------------------------------------

@router.get("/exams/{exam_id}/pdf/batch")
def download_batch(
    exam_id: int,
    class_id: int,
    type: Literal["booklets", "omr", "individual"] = "booklets",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Download em lote para uma turma.
      booklets   → TurmaXX_cadernos.pdf
      omr        → TurmaXX_omr.pdf
      individual → TurmaXX_individual.zip
    """
    exam = _get_exam_or_404(db, exam_id)

    if exam.status not in (ExamStatus.LOCKED, ExamStatus.GENERATED, ExamStatus.PUBLISHED):
        raise HTTPException(400, "Exame precisa estar travado ou gerado para baixar lotes.")

    cls = db.get(SchoolClass, class_id)
    if not cls:
        raise HTTPException(400, "Turma inválida.")

    try:
        output_path = _pdf_gen().generate_batch_for_class(db, exam, class_id, batch_type=type)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        logger.exception("Erro ao gerar lote exam=%s class=%s", exam_id, class_id)
        raise HTTPException(500, f"Erro interno ao gerar lote: {exc}") from exc

    if not os.path.isfile(output_path):
        raise HTTPException(500, "Arquivo de lote não foi gerado corretamente.")

    slug = _class_slug(cls)

    if type == "booklets":
        filename, media_type = f"{slug}_cadernos.pdf", "application/pdf"
    elif type == "omr":
        filename, media_type = f"{slug}_omr.pdf", "application/pdf"
    else:
        filename, media_type = f"{slug}_individual.zip", "application/zip"

    return FileResponse(path=output_path, filename=filename, media_type=media_type)