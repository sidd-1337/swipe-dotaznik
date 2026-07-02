from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AnswerSubmit(BaseModel):
    question_id: str
    response: Literal["yes", "no", "dk"]
    # Klient posílá metriky gesta normalizované do [0, 1]; mimo rozsah = porušení
    # kontraktu (znečistilo by agregace ve swipe analytice).
    swipe_distance: float | None = Field(default=None, ge=0.0, le=1.0)
    swipe_velocity: float | None = Field(default=None, ge=0.0, le=1.0)
    input_method: Literal["swipe", "button"] | None = None


class AnswerResponse(BaseModel):
    id: str
    session_id: str
    question_id: str
    response: str
    swipe_distance: float | None
    swipe_velocity: float | None
    fuzzy_certainty: float | None
    input_method: Literal["swipe", "button"] | None
    theta_after: float | None
    answered_at: datetime

    model_config = {"from_attributes": True}
