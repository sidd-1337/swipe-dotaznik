"""CSV export service for questionnaire results."""

import csv
import io
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.question import Question
from app.models.respondent_data import RespondentFieldData
from app.models.respondent_field import RespondentFormField
from app.models.respondent_session import RespondentSession

# Number of sessions fetched per batch to keep memory usage bounded
_BATCH_SIZE = 200


def generate_csv(db: Session, questionnaire_id: str) -> str:
    """Generate CSV string with all results for a questionnaire.

    Sessions are processed in batches of ``_BATCH_SIZE`` so that answers and
    field-data are fetched with a single IN-query per batch rather than one
    query per session, keeping peak memory proportional to the batch size
    rather than the total dataset size.
    """
    questions = (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id)
        .order_by(Question.order_index)
        .all()
    )

    form_fields = (
        db.query(RespondentFormField)
        .filter(RespondentFormField.questionnaire_id == questionnaire_id)
        .order_by(RespondentFormField.order_index)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    # Header — written once before any session data
    header = ["session_id", "started_at", "completed_at", "is_completed", "final_theta"]
    for ff in form_fields:
        header.append(f"info_{ff.field_label}")
    for q in questions:
        header.append(f"q{q.order_index}_response")
        header.append(f"q{q.order_index}_certainty")
        header.append(f"q{q.order_index}_score")
    header.append("total_score")
    header.append("average_score")
    writer.writerow(header)

    # Stream sessions in batches to avoid loading the full table into memory
    offset = 0
    while True:
        batch = (
            db.query(RespondentSession)
            .filter(RespondentSession.questionnaire_id == questionnaire_id)
            .order_by(RespondentSession.started_at)
            .limit(_BATCH_SIZE)
            .offset(offset)
            .all()
        )
        if not batch:
            break

        session_ids = [s.id for s in batch]

        # Fetch all answers for this batch in one query
        batch_answers = (
            db.query(Answer)
            .filter(Answer.session_id.in_(session_ids))
            .all()
        )
        answers_by_session: dict[str, dict[str, Answer]] = defaultdict(dict)
        for a in batch_answers:
            answers_by_session[a.session_id][a.question_id] = a

        # Fetch all field-data for this batch in one query
        batch_field_data = (
            db.query(RespondentFieldData)
            .filter(RespondentFieldData.session_id.in_(session_ids))
            .all()
        )
        field_data_by_session: dict[str, dict[str, str]] = defaultdict(dict)
        for fd in batch_field_data:
            field_data_by_session[fd.session_id][fd.field_id] = fd.value

        # Write one CSV row per session in this batch
        for session in batch:
            row = [
                session.id,
                session.started_at.isoformat() if session.started_at else "",
                session.completed_at.isoformat() if session.completed_at else "",
                session.is_completed,
                session.current_theta,
            ]

            field_data = field_data_by_session.get(session.id, {})
            for ff in form_fields:
                row.append(field_data.get(ff.id, ""))

            answers_map = answers_by_session.get(session.id, {})
            total_score = 0.0
            answered_count = 0
            for q in questions:
                ans = answers_map.get(q.id)
                if ans:
                    row.append(ans.response)
                    row.append(f"{ans.fuzzy_certainty:.3f}" if ans.fuzzy_certainty is not None else "")
                    score = _get_score(q, ans)
                    row.append(f"{score:.3f}")
                    total_score += score
                    answered_count += 1
                else:
                    row.extend(["", "", ""])

            row.append(f"{total_score:.3f}")
            row.append(f"{total_score / answered_count:.3f}" if answered_count > 0 else "0")
            writer.writerow(row)

        if len(batch) < _BATCH_SIZE:
            break
        offset += _BATCH_SIZE

    return output.getvalue()


def _get_score(question: Question, answer: Answer) -> float:
    """Calculate score for an answer, weighted by fuzzy certainty."""
    base_score = {
        "yes": question.score_yes,
        "no": question.score_no,
        "unknown": question.score_unknown,
    }.get(answer.response, 0.0)

    certainty = answer.fuzzy_certainty if answer.fuzzy_certainty is not None else 1.0
    return base_score * certainty
