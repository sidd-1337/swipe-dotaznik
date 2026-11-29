import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.database import Base


class Questionnaire(Base):
    __tablename__ = "questionnaires"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_adaptive: Mapped[bool] = mapped_column(Boolean, default=True)
    max_questions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Práh přesnosti adaptivního testu: skončí při SE(θ) < se_stop_threshold (po
    # cat_min_items položkách). None = kritérium přesnosti vypnuto. Výchozí hodnotu
    # v Pythonu bere z settings.cat_se_stop_threshold (0.32 ≈ reliabilita 0.90);
    # stejné 0.32 je i DEFAULT v migraci 007 a počáteční stav formulářů pro
    # vytvoření a úpravu dotazníku, tyto tři místa je nutné držet ve shodě.
    se_stop_threshold: Mapped[float | None] = mapped_column(
        Float, nullable=True, default=settings.cat_se_stop_threshold
    )
    # Nabízet respondentovi odpověď „Nevím" (DK / swipe nahoru). Default True =
    # stávající chování. Vypnuto u nástrojů s pevně ano/ne formou (např. CES-D).
    allow_dk: Mapped[bool] = mapped_column(Boolean, default=True)
    # Skórování odpovědi „Nevím": 'credit' (default) = DK přispívá score_unknown do
    # hrubého skóre; 'missing' = DK jako nezodpovězeno (mimo skóre, α, point-biserial).
    # Nezávislé na allow_dk (zda se „Nevím" vůbec nabízí).
    dk_scoring: Mapped[str] = mapped_column(String(10), default="credit")

    # Screening klasifikace (volitelná, po vzoru CATO): hranice na škále θ a názvy
    # kategorií. Adaptivní test se ukončí, jakmile interval θ ± ci_multiplier·SE
    # neprotíná žádný cut-point (osobu lze spolehlivě zařadit). category_labels má
    # mít délku len(cut_points)+1. Prázdné/None = klasifikace vypnutá.
    cut_points: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    category_labels: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    ci_multiplier: Mapped[float] = mapped_column(Float, default=1.65)  # 1.65 = 90% CI

    share_token: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    owner = relationship("User", back_populates="questionnaires")
    questions = relationship("Question", back_populates="questionnaire", cascade="all, delete-orphan")
    form_fields = relationship("RespondentFormField", back_populates="questionnaire", cascade="all, delete-orphan")
    sessions = relationship("RespondentSession", back_populates="questionnaire", cascade="all, delete-orphan")
