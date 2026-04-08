from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.questionnaires import router as questionnaires_router
from app.api.v1.questions import router as questions_router
from app.api.v1.respondent_form import router as respondent_form_router
from app.api.v1.respondent import router as respondent_router
from app.api.v1.export import router as export_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(questionnaires_router)
api_router.include_router(questions_router)
api_router.include_router(respondent_form_router)
api_router.include_router(respondent_router)
api_router.include_router(export_router)
