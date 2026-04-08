"""CSV export service for questionnaire results."""

import csv
import io

from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.question import Question
from app.models.respondent_data import RespondentFieldData
from app.models.respondent_field import RespondentFormField
from app.models.respondent_session import RespondentSession


def generate_csv(db: Session, questionnaire_id: str) -> str:
    """Generate CSV string with all results for a questionnaire."""
    sessions = (
        db.query(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .order_by(RespondentSession.started_at)
        .all()
    )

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

    # Header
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

    # Rows
    for session in sessions:
        row = [
            session.id,
            session.started_at.isoformat() if session.started_at else "",
            session.completed_at.isoformat() if session.completed_at else "",
            session.is_completed,
            session.current_theta,
        ]

        # Respondent info
        field_data = {
            fd.field_id: fd.value
            for fd in db.query(RespondentFieldData)
            .filter(RespondentFieldData.session_id == session.id)
            .all()
        }
        for ff in form_fields:
            row.append(field_data.get(ff.id, ""))

        # Answers
        answers_map = {
            a.question_id: a
            for a in db.query(Answer).filter(Answer.session_id == session.id).all()
        }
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
