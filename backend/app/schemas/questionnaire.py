from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.config import settings


def _validate_screening(cut_points, category_labels, ci_multiplier):
    """Invarianty cut-point screeningu: cut_points striktně vzestupné, počet štítků
    o jedna vyšší než počet hranic a kladný násobitel CI (ci_multiplier <= 0 by
    zhroutil interval θ ± k·SE a test by se ukončil hned po minimu položek)."""
    if cut_points is not None:
        if any(a >= b for a, b in zip(cut_points, cut_points[1:])):
            raise ValueError("cut_points musí být striktně vzestupné")
        if category_labels is not None and len(category_labels) != len(cut_points) + 1:
            raise ValueError("category_labels musí mít délku len(cut_points)+1")
    if ci_multiplier is not None and ci_multiplier <= 0:
        raise ValueError("ci_multiplier musí být kladný (> 0)")


class QuestionnaireCreate(BaseModel):
    title: str
    description: str | None = None
    is_adaptive: bool = True
    max_questions: int | None = Field(default=None, ge=1)
    se_stop_threshold: float | None = Field(default=settings.cat_se_stop_threshold, gt=0, le=1)
    allow_dk: bool = True
    dk_scoring: Literal["credit", "missing"] = "credit"
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float = 1.65

    @model_validator(mode="after")
    def _check_screening(self):
        _validate_screening(self.cut_points, self.category_labels, self.ci_multiplier)
        return self


class QuestionnaireUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    is_active: bool | None = None
    is_adaptive: bool | None = None
    max_questions: int | None = Field(default=None, ge=1)
    se_stop_threshold: float | None = Field(default=None, gt=0, le=1)
    allow_dk: bool | None = None
    dk_scoring: Literal["credit", "missing"] | None = None
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float | None = None

    @model_validator(mode="after")
    def _check_screening(self):
        _validate_screening(self.cut_points, self.category_labels, self.ci_multiplier)
        return self


class QuestionnaireResponse(BaseModel):
    id: str
    owner_id: str
    title: str
    description: str | None
    is_active: bool
    is_adaptive: bool
    max_questions: int | None
    se_stop_threshold: float | None = settings.cat_se_stop_threshold
    allow_dk: bool = True
    dk_scoring: str = "credit"
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float = 1.65
    share_token: str | None
    question_count: int = 0
    session_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
