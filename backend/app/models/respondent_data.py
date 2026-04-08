import uuid

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RespondentFieldData(Base):
    __tablename__ = "respondent_field_data"
    __table_args__ = (
        UniqueConstraint("session_id", "field_id", name="uq_session_field"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("respondent_sessions.id", ondelete="CASCADE"), nullable=False
    )
    field_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("respondent_form_fields.id", ondelete="CASCADE"), nullable=False
    )
    value: Mapped[str] = mapped_column(Text, nullable=False, default="")

    session = relationship("RespondentSession", back_populates="field_data")
    field = relationship("RespondentFormField", back_populates="field_data")
