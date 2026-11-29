import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RespondentFormField(Base):
    __tablename__ = "respondent_form_fields"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    questionnaire_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questionnaires.id", ondelete="CASCADE"), nullable=False
    )
    field_label: Mapped[str] = mapped_column(String(255), nullable=False)
    field_type: Mapped[str] = mapped_column(
        Enum("text", "textarea", "number", "email", "date", "dropdown", "radio", "checkbox",
             name="field_type_enum"),
        nullable=False,
        default="text",
    )
    placeholder: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    # Na PostgreSQL zůstává JSONB; generický JSON umožňuje SQLite v testech.
    options: Mapped[dict | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=True
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    # Krátký identifikátor pole pro export a analýzy (volitelný).
    alias: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    questionnaire = relationship("Questionnaire", back_populates="form_fields")
    field_data = relationship("RespondentFieldData", back_populates="field", cascade="all, delete-orphan")
