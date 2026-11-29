import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    questionnaire_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questionnaires.id", ondelete="CASCADE"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Krátký identifikátor položky pro export a analýzy (volitelný).
    alias: Mapped[str | None] = mapped_column(String(32), nullable=True)
    score_yes: Mapped[float] = mapped_column(Float, default=1.0)
    score_no: Mapped[float] = mapped_column(Float, default=0.0)
    score_unknown: Mapped[float] = mapped_column(Float, default=0.5)

    # IRT model & parameters. The engine is model-agnostic (it always uses the
    # stored a/b/c); irt_model just records which model was chosen so the editor
    # can show/lock the relevant parameters. 1PL → a=1, c=0; 2PL → c=0; 3PL → free.
    irt_model: Mapped[str] = mapped_column(String(3), default="2PL")        # "1PL" | "2PL" | "3PL"
    irt_difficulty: Mapped[float] = mapped_column(Float, default=0.0)       # b parameter
    irt_discrimination: Mapped[float] = mapped_column(Float, default=1.0)   # a parameter
    irt_guessing: Mapped[float] = mapped_column(Float, default=0.0)         # c parameter

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    questionnaire = relationship("Questionnaire", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")
