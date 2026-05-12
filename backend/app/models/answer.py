import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Answer(Base):
    __tablename__ = "answers"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_session_question"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("respondent_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    response: Mapped[str] = mapped_column(
        Enum("yes", "no", "dk", name="response_enum"), nullable=False
    )
    swipe_distance: Mapped[float | None] = mapped_column(Float, nullable=True)
    swipe_velocity: Mapped[float | None] = mapped_column(Float, nullable=True)
    fuzzy_certainty: Mapped[float | None] = mapped_column(Float, nullable=True)
    input_method: Mapped[str | None] = mapped_column(
        Enum("swipe", "button", name="input_method_enum"),
        nullable=True,
    )
    theta_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    session = relationship("RespondentSession", back_populates="answers")
    question = relationship("Question", back_populates="answers")
