"""CSV export service for questionnaire results.

Mirrors the analytics-service split: every per-question and per-session
score is reported twice: unweighted (`base`) and fuzzy-weighted
(`engagement`), so that downstream consumers can run their own
psychometric analyses on the unweighted content score (Cortina 1993)
without losing access to the gesture-decisiveness behavioural overlay.
"""

import csv
import io
from collections import defaultdict

from sqlalchemy.orm import Session, selectinload

from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.respondent_data import RespondentFieldData
from app.models.respondent_field import RespondentFormField
from app.models.respondent_session import RespondentSession

# Number of sessions fetched per batch to keep memory usage bounded
_BATCH_SIZE = 200


# Pevné sloupce exportů (plný i jednoduchý); alias s nimi nesmí kolidovat.
_FIXED_HEAD = ["session_id", "started_at", "completed_at", "is_completed", "final_theta"]
_FIXED_TAIL = [
    "total_base_score",
    "total_engagement_score",
    "average_base_score",
    "average_engagement_score",
    "n_meaningful_responses",
    "total_assigned",
    "is_evaluable",
    "input_method_swipe_pct",
]
_ITEM_SUFFIXES = ["response", "certainty", "input_method", "base", "engagement"]


def item_var_name(q) -> str:
    """Název proměnné položky v exportu: alias, jinak q{order_index}."""
    return q.alias or f"q{q.order_index}"


def field_var_name(ff) -> str:
    """Název proměnné pole formuláře v exportu: alias, jinak info_{field_label}."""
    return ff.alias or f"info_{ff.field_label}"


def item_columns(name: str, simple: bool = False) -> list[str]:
    """Sloupce položky: v jednoduchém exportu holé jméno, v plném jméno + 5 přípon."""
    if simple:
        return [name]
    return [f"{name}_{s}" for s in _ITEM_SUFFIXES]


def field_columns(name: str) -> list[str]:
    """Sloupce pole formuláře: vždy jediný, holé jméno."""
    return [name]


def find_alias_conflict(kind: str, alias: str | None, own_id: str | None, items, fields) -> str | None:
    """Vrátí první sloupec, se kterým by alias kolidoval, jinak None.

    kind je "item" nebo "field". Kandidátní sloupce: pro položku holé jméno
    a pět sloupců plného exportu, pro pole holé jméno. Porovnává se bez ohledu
    na velikost písmen se sloupci všech OSTATNÍCH položek a polí dotazníku
    (alias, jinak fallback název; včetně neaktivních položek, ty se exportují)
    a s pevnými sloupci. Vlastní entita (own_id) se vynechává. Případné
    duplicity mezi ostatními sloupci (starší data) se neřeší.
    """
    if not alias:
        return None
    if kind == "item":
        candidates = [alias] + item_columns(alias)
    else:
        candidates = field_columns(alias)

    taken: set[str] = {c.lower() for c in _FIXED_HEAD + _FIXED_TAIL}
    for q in items:
        if kind == "item" and q.id == own_id:
            continue
        name = item_var_name(q)
        taken.update(c.lower() for c in [name] + item_columns(name))
    for ff in fields:
        if kind == "field" and ff.id == own_id:
            continue
        taken.update(c.lower() for c in field_columns(field_var_name(ff)))

    for c in candidates:
        if c.lower() in taken:
            return c
    return None


def alias_conflict_in_questionnaire(
    db: Session, questionnaire_id: str, kind: str, alias: str | None, own_id: str | None
) -> str | None:
    """Načte položky a pole dotazníku a zavolá find_alias_conflict."""
    items = db.query(Question).filter(Question.questionnaire_id == questionnaire_id).all()
    fields = (
        db.query(RespondentFormField)
        .filter(RespondentFormField.questionnaire_id == questionnaire_id)
        .all()
    )
    return find_alias_conflict(kind, alias, own_id, items, fields)


def _csv_safe(value: str) -> str:
    """Prefix apostrophe to neutralize Excel formula injection (=, +, -, @, tab, CR)."""
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def generate_csv(db: Session, questionnaire_id: str) -> str:
    """Generate CSV string with all results for a questionnaire."""
    questionnaire = (
        db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    )
    # Stejná politika DK jako v analytics: dk_scoring="missing" nechává
    # kontribuce DK prázdné (jako neadministrovanou položku) a nepočítá je
    # do součtů ani průměrů; surová odpověď "dk" ve sloupci response zůstává.
    exclude_dk = questionnaire is not None and questionnaire.dk_scoring == "missing"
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

    header = list(_FIXED_HEAD)
    for ff in form_fields:
        header.extend(field_columns(field_var_name(ff)))
    for q in questions:
        header.extend(item_columns(item_var_name(q)))
    header.extend(_FIXED_TAIL)
    writer.writerow(header)

    offset = 0
    while True:
        batch = (
            db.query(RespondentSession)
            .filter(RespondentSession.questionnaire_id == questionnaire_id)
            .options(selectinload(RespondentSession.answers))
            .order_by(RespondentSession.started_at)
            .limit(_BATCH_SIZE)
            .offset(offset)
            .all()
        )
        if not batch:
            break

        session_ids = [s.id for s in batch]

        answers_by_session: dict[str, dict[str, Answer]] = defaultdict(dict)
        for s in batch:
            for a in s.answers:
                answers_by_session[s.id][a.question_id] = a

        batch_field_data = (
            db.query(RespondentFieldData)
            .filter(RespondentFieldData.session_id.in_(session_ids))
            .all()
        )
        field_data_by_session: dict[str, dict[str, str]] = defaultdict(dict)
        for fd in batch_field_data:
            field_data_by_session[fd.session_id][fd.field_id] = fd.value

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
                row.append(_csv_safe(field_data.get(ff.id, "")))

            answers_map = answers_by_session.get(session.id, {})
            total_base = 0.0
            total_engagement = 0.0
            answered_count = 0
            scored_count = 0
            swipe_count = 0
            for q in questions:
                ans = answers_map.get(q.id)
                if ans:
                    row.append(ans.response)
                    row.append(f"{ans.fuzzy_certainty:.3f}" if ans.fuzzy_certainty is not None else "")
                    row.append(ans.input_method or "")
                    if exclude_dk and ans.response == "dk":
                        row.extend(["", ""])
                    else:
                        base = _get_base_contribution(q, ans)
                        engagement = _get_engagement_contribution(q, ans)
                        row.append(f"{base:.3f}")
                        row.append(f"{engagement:.3f}")
                        total_base += base
                        total_engagement += engagement
                        scored_count += 1
                    answered_count += 1
                    if ans.input_method == "swipe":
                        swipe_count += 1
                else:
                    row.extend(["", "", "", "", ""])

            row.append(f"{total_base:.3f}")
            row.append(f"{total_engagement:.3f}")
            row.append(f"{total_base / scored_count:.3f}" if scored_count > 0 else "0")
            row.append(f"{total_engagement / scored_count:.3f}" if scored_count > 0 else "0")
            row.append(session.n_meaningful_responses)
            row.append(session.total_assigned)
            row.append(session.is_evaluable)
            row.append(
                f"{swipe_count / answered_count * 100:.1f}" if answered_count > 0 else "0.0"
            )
            writer.writerow(row)

        if len(batch) < _BATCH_SIZE:
            break
        offset += _BATCH_SIZE

    return output.getvalue()


def generate_simple_csv(db: Session, questionnaire_id: str) -> str:
    """Stripped-down CSV: respondent form data + raw item answers.

    One row per respondent keyed by session_id: demographic form-field
    values (info_* columns, same convention as the full export) followed
    by one column per question (the raw yes/no/dk response, blank if the
    item was not administered). No fuzzy certainty, behavioural or scoring
    columns, so the output stays a plain response matrix.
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

    writer.writerow(
        ["session_id"]
        + [c for ff in form_fields for c in field_columns(field_var_name(ff))]
        + [c for q in questions for c in item_columns(item_var_name(q), simple=True)]
    )

    offset = 0
    while True:
        batch = (
            db.query(RespondentSession)
            .filter(RespondentSession.questionnaire_id == questionnaire_id)
            .options(selectinload(RespondentSession.answers))
            .order_by(RespondentSession.started_at)
            .limit(_BATCH_SIZE)
            .offset(offset)
            .all()
        )
        if not batch:
            break

        session_ids = [s.id for s in batch]
        batch_field_data = (
            db.query(RespondentFieldData)
            .filter(RespondentFieldData.session_id.in_(session_ids))
            .all()
        )
        field_data_by_session: dict[str, dict[str, str]] = defaultdict(dict)
        for fd in batch_field_data:
            field_data_by_session[fd.session_id][fd.field_id] = fd.value

        for session in batch:
            answers_map = {a.question_id: a for a in session.answers}
            field_data = field_data_by_session.get(session.id, {})
            row = [session.id]
            for ff in form_fields:
                row.append(_csv_safe(field_data.get(ff.id, "")))
            for q in questions:
                ans = answers_map.get(q.id)
                row.append(ans.response if ans else "")
            writer.writerow(row)

        if len(batch) < _BATCH_SIZE:
            break
        offset += _BATCH_SIZE

    return output.getvalue()


def _get_base_contribution(question: Question, answer: Answer) -> float:
    """Unweighted base contribution: yes/no/dk → score_yes/score_no/score_unknown."""
    return {
        "yes": question.score_yes,
        "no": question.score_no,
        "dk": question.score_unknown,
    }.get(answer.response, 0.0)


def _get_engagement_contribution(question: Question, answer: Answer) -> float:
    """Fuzzy-weighted contribution. DK is invariant w.r.t. certainty
    (weight forced to 1.0); button input has NULL certainty by invariant
    and falls back to weight 1.0; swipe yes/no use the stored certainty."""
    base = _get_base_contribution(question, answer)
    if answer.response == "dk":
        return base
    certainty = answer.fuzzy_certainty if answer.fuzzy_certainty is not None else 1.0
    return base * certainty
