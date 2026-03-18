from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base_models import Base


class Blueprint(Base):
    """
    Matriz de referência curricular para simulados.
    
    Define nome e descrição de um blueprint pedagógico
    usado na geração de provas balanceadas por habilidade.
    """
    __tablename__ = "blueprints"

    id:          Mapped[int]    = mapped_column(Integer, primary_key=True)
    name:        Mapped[str]    = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<Blueprint(id={self.id}, name={self.name})>"
