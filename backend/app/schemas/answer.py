from datetime import datetime

from pydantic import BaseModel


class AnswerSubmit(BaseModel):
    question_id: str
    response: str  # "yes", "no", "unknown"
    swipe_distance: float | None = None
    swipe_velocity: float | None = None


class AnswerResponse(BaseModel):
    id: str
    session_id: str
    question_id: str
    response: str
    swipe_distance: float | None
    swipe_velocity: float | None
    fuzzy_certainty: float | None
    theta_after: float | None
    answered_at: datetime

    model_config = {"from_attributes": True}
