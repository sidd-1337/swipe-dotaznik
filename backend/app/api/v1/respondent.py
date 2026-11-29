"""Public respondent API - no authentication required."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.core.exceptions import BadRequestError, NotFoundError
from app.database import get_db
from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.respondent_data import RespondentFieldData
from app.models.respondent_field import RespondentFormField
from app.models.respondent_session import RespondentSession
from app.schemas.answer import AnswerSubmit, AnswerResponse
from app.schemas.respondent import (
    NextQuestionResponse,
    QuestionnairePublicInfo,
    FormFieldResponse,
    RespondentInfoSubmit,
    SessionStatusResponse,
    StartSessionResponse,
)
from app.services.fuzzy_service import compute_certainty
from app.services.irt_service import (
    build_answer_dicts,
    ci_classifies,
    estimate_theta,
    select_next_question,
    should_stop_adaptive,
    standard_error,
)

router = APIRouter(prefix="/respond", tags=["respondent"])


def _get_questionnaire_by_token(token: str, db: Session) -> Questionnaire:
    q = db.query(Questionnaire).filter(
        Questionnaire.share_token == token,
        Questionnaire.is_active.is_(True),
    ).first()
    if not q:
        raise NotFoundError("Questionnaire not found or inactive")
    return q


@router.get("/{token}", response_model=QuestionnairePublicInfo)
def get_questionnaire_info(token: str, db: Session = Depends(get_db)):
    """Get questionnaire info and form fields for respondent."""
    q = _get_questionnaire_by_token(token, db)
    fields = (
        db.query(RespondentFormField)
        .filter(RespondentFormField.questionnaire_id == q.id)
        .order_by(RespondentFormField.order_index)
        .all()
    )
    return QuestionnairePublicInfo(
        title=q.title,
        description=q.description,
        form_fields=[FormFieldResponse.model_validate(f) for f in fields],
        allow_dk=q.allow_dk,
    )


@router.post("/{token}/start", response_model=StartSessionResponse)
def start_session(
    token: str,
    data: RespondentInfoSubmit,
    db: Session = Depends(get_db),
):
    """Submit respondent info and start a new session."""
    q = _get_questionnaire_by_token(token, db)

    # Validace formulářových polí na serveru, tedy před vytvořením session,
    # aby nevalidní vstup nezanechal osiřelou session.
    form_fields = (
        db.query(RespondentFormField)
        .filter(RespondentFormField.questionnaire_id == q.id)
        .all()
    )
    field_ids = {f.id for f in form_fields}
    if any(field_id not in field_ids for field_id in data.fields):
        raise BadRequestError("Unknown form field")
    missing = [
        f.field_label
        for f in form_fields
        if f.is_required and not str(data.fields.get(f.id, "")).strip()
    ]
    if missing:
        raise BadRequestError(f"Required fields missing: {', '.join(missing)}")

    session = RespondentSession(questionnaire_id=q.id)
    db.add(session)
    db.flush()

    # Save respondent form data
    for field_id, value in data.fields.items():
        field_data = RespondentFieldData(
            session_id=session.id,
            field_id=field_id,
            value=value,
        )
        db.add(field_data)

    db.commit()
    db.refresh(session)

    question_count = (
        db.query(Question)
        .filter(Question.questionnaire_id == q.id, Question.is_active.is_(True))
        .count()
    )

    return StartSessionResponse(
        session_token=session.session_token,
        questionnaire_title=q.title,
        total_questions=question_count,
    )


@router.get("/{token}/next")
def get_next_question(
    token: str,
    session_token: str,
    db: Session = Depends(get_db),
):
    """Get the next question for the respondent (adaptive or sequential)."""
    q = _get_questionnaire_by_token(token, db)

    session = db.query(RespondentSession).filter(
        RespondentSession.session_token == session_token,
        RespondentSession.questionnaire_id == q.id,
    ).first()
    if not session:
        raise NotFoundError("Session not found")

    if session.is_completed:
        return {"completed": True}

    # Get answered question IDs
    answered_ids = [
        a.question_id
        for a in db.query(Answer.question_id).filter(Answer.session_id == session.id).all()
    ]

    # Get available (unanswered, active) questions
    available = (
        db.query(Question)
        .filter(
            Question.questionnaire_id == q.id,
            Question.is_active.is_(True),
            ~Question.id.in_(answered_ids) if answered_ids else True,
        )
        .order_by(Question.order_index)
        .all()
    )

    if not available:
        session.is_completed = True
        session.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {"completed": True}

    # Check max_questions limit
    total_active = (
        db.query(Question)
        .filter(Question.questionnaire_id == q.id, Question.is_active.is_(True))
        .count()
    )
    max_q = q.max_questions or total_active
    if len(answered_ids) >= max_q:
        session.is_completed = True
        session.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {"completed": True}

    # Adaptivní zastavení po dosažení cat_min_items položek (max_questions výše
    # zůstává tvrdým stropem). θ se aktualizuje v submit_answer, takže
    # session.current_theta je aktuální. Dvě kombinovaná pravidla:
    #   (a) přesnost: SE(θ) < práh dotazníku se_stop_threshold (měření θ s danou
    #       reliabilitou); None = kritérium přesnosti vypnuto;
    #   (b) klasifikace (screening): interval θ ± ci_multiplier·SE neprotíná žádný
    #       cut-point, takže osobu lze spolehlivě zařadit do kategorie.
    if q.is_adaptive and len(answered_ids) >= settings.cat_min_items:
        # SE(θ) jen z položek s informativní (ne-DK) odpovědí. DK je v odhadu θ
        # vyloučeno jako missing-at-random (Lord 1980), takže nesmí přispívat ani
        # do testové informace, jinak by SE(θ) bylo podhodnocené a test by se
        # ukončil dřív, než je θ skutečně změřeno s danou přesností.
        informative_ids = [
            a.question_id
            for a in db.query(Answer.question_id).filter(
                Answer.session_id == session.id, Answer.response != "dk"
            ).all()
        ]
        answered_qs = (
            db.query(Question).filter(Question.id.in_(informative_ids)).all()
            if informative_ids
            else []
        )
        se = standard_error(answered_qs, session.current_theta)
        classified = ci_classifies(session.current_theta, se, q.cut_points, q.ci_multiplier)
        if should_stop_adaptive(
            len(answered_ids), se, classified, settings.cat_min_items, q.se_stop_threshold
        ):
            session.is_completed = True
            session.completed_at = datetime.now(timezone.utc)
            db.commit()
            return {"completed": True}

    # Select next question
    if q.is_adaptive and len(answered_ids) > 0:
        next_q = select_next_question(session.current_theta, available)
    else:
        next_q = available[0]  # sequential: first unanswered by order_index

    if not next_q:
        session.is_completed = True
        session.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {"completed": True}

    return NextQuestionResponse(
        question_id=next_q.id,
        text=next_q.text,
        question_number=len(answered_ids) + 1,
        total_questions=max_q,
        is_last=(len(answered_ids) + 1 >= max_q) or (len(available) == 1),
    )


@router.post("/{token}/answer", response_model=AnswerResponse)
def submit_answer(
    token: str,
    session_token: str,
    data: AnswerSubmit,
    db: Session = Depends(get_db),
):
    """Submit an answer with swipe data."""
    q = _get_questionnaire_by_token(token, db)

    session = db.query(RespondentSession).filter(
        RespondentSession.session_token == session_token,
        RespondentSession.questionnaire_id == q.id,
    ).first()
    if not session:
        raise NotFoundError("Session not found")

    # Idempotence: duplicitní odeslání (double-tap na mobilu, network retry)
    # vrátí existující odpověď beze změny; theta ani completion se nepřepočítá.
    # Kontrola běží před validací otázky, aby retry vrátil uloženou odpověď
    # i v případě, že otázka byla mezitím deaktivována.
    existing = db.query(Answer).filter(
        Answer.session_id == session.id,
        Answer.question_id == data.question_id,
    ).first()
    if existing:
        return existing

    # Po dokončení už nové odpovědi nepřijímáme; retry poslední položky vrátí
    # existující záznam výše, takže idempotence zůstává zachována. Bez guardu
    # by šlo po dokončení mutovat thetu a přepsat completed_at.
    if session.is_completed:
        raise BadRequestError("Session already completed")

    question = db.query(Question).filter(
        Question.id == data.question_id,
        Question.questionnaire_id == q.id,
        Question.is_active.is_(True),
    ).first()
    if not question:
        raise NotFoundError("Question not found in this questionnaire")

    # Respektovat vypnutou DK volbu: server odmítne „nevím", i kdyby ji klient
    # poslal (přepínač allow_dk je primárně v UI, tohle je obrana proti obejití).
    if not q.allow_dk and data.response == "dk":
        raise BadRequestError("This questionnaire does not allow 'don't know' answers")

    # Defenzivní invariant: pro tlačítkový vstup neukládáme swipe metriky ani
    # fuzzy_certainty bez ohledu na to, co frontend pošle. fuzzy_certainty má
    # smysl jen u kontinuálního swipe gesta (gesture decisiveness). Legacy
    # klienti bez input_method zachovávají původní chování (None vede do else větve).
    if data.input_method == "button":
        swipe_dist = None
        swipe_vel = None
        fuzzy_cert = None
    else:
        swipe_dist = data.swipe_distance
        swipe_vel = data.swipe_velocity
        fuzzy_cert = compute_certainty(swipe_dist, swipe_vel)

    # Save answer
    answer = Answer(
        session_id=session.id,
        question_id=data.question_id,
        response=data.response,
        swipe_distance=swipe_dist,
        swipe_velocity=swipe_vel,
        fuzzy_certainty=fuzzy_cert,
        input_method=data.input_method,
    )
    # Souběžný duplikát (race mezi kontrolou výše a insertem) zachytí
    # unikátní constraint uq_session_question, takže vrátíme existující záznam.
    try:
        db.add(answer)
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.query(Answer).filter(
            Answer.session_id == session.id,
            Answer.question_id == data.question_id,
        ).first()
        if existing:
            return existing
        raise

    # Update theta estimate if adaptive
    if q.is_adaptive:
        all_answers = (
            db.query(Answer)
            .options(joinedload(Answer.question))
            .filter(Answer.session_id == session.id)
            .all()
        )
        answer_dicts = build_answer_dicts(all_answers)
        new_theta = estimate_theta(answer_dicts)
        session.current_theta = new_theta
        answer.theta_after = new_theta

    # Check if this was the last question, then mark session completed
    answered_ids = [
        a.question_id
        for a in db.query(Answer.question_id).filter(Answer.session_id == session.id).all()
    ]
    total_active = (
        db.query(Question)
        .filter(Question.questionnaire_id == q.id, Question.is_active.is_(True))
        .count()
    )
    max_q = q.max_questions or total_active
    unanswered = (
        db.query(Question)
        .filter(
            Question.questionnaire_id == q.id,
            Question.is_active.is_(True),
            ~Question.id.in_(answered_ids),
        )
        .count()
    )
    if unanswered == 0 or len(answered_ids) >= max_q:
        session.is_completed = True
        session.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(answer)
    return answer


@router.get("/{token}/status", response_model=SessionStatusResponse)
def get_session_status(
    token: str,
    session_token: str,
    db: Session = Depends(get_db),
):
    q = _get_questionnaire_by_token(token, db)
    session = db.query(RespondentSession).filter(
        RespondentSession.session_token == session_token,
        RespondentSession.questionnaire_id == q.id,
    ).first()
    if not session:
        raise NotFoundError("Session not found")

    count = db.query(Answer).filter(Answer.session_id == session.id).count()
    return SessionStatusResponse(
        is_completed=session.is_completed,
        answers_count=count,
        n_meaningful_responses=session.n_meaningful_responses,
        is_evaluable=session.is_evaluable,
        started_at=session.started_at,
        completed_at=session.completed_at,
    )
