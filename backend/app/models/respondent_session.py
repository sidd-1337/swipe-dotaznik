import math
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RespondentSession(Base):
    __tablename__ = "respondent_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    questionnaire_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questionnaires.id", ondelete="CASCADE"), nullable=False
    )
    session_token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True, default=lambda: uuid.uuid4().hex
    )
    current_theta: Mapped[float] = mapped_column(Float, default=0.0)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    questionnaire = relationship("Questionnaire", back_populates="sessions")
    answers = relationship("Answer", back_populates="session", cascade="all, delete-orphan")
    field_data = relationship("RespondentFieldData", back_populates="session", cascade="all, delete-orphan")

    @property
    def n_meaningful_responses(self) -> int:
        return sum(1 for a in self.answers if a.response in ("yes", "no"))

    @property
    def total_assigned(self) -> int:
        return len(self.answers)

    @property
    def is_evaluable(self) -> bool:
        if self.total_assigned == 0:
            return False
        threshold = max(3, math.ceil(self.total_assigned / 3))
        return self.n_meaningful_responses >= threshold
