"""
Test: alias (název proměnné v CSV exportu) u položek a polí formuláře.

Pokrývá:
  1. validaci aliasu ve schématech (regex, ořez mezer, prázdný řetězec -> None,
     rozlišení explicitního null od "nezasláno" u PATCH),
  2. čistou funkci find_alias_conflict (kolize bez ohledu na velikost písmen),
  3. hlavičky generate_csv a generate_simple_csv (in-memory SQLite jako
     v test_simple_export.py).
"""
from __future__ import annotations

from types import SimpleNamespace

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from test_helpers import TestRunner

T = TestRunner("alias")

from app.database import Base
from app.models.user import User
from app.models.questionnaire import Questionnaire
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.models.answer import Answer
from app.models.respondent_field import RespondentFormField
from app.models.respondent_data import RespondentFieldData

from app.schemas.question import QuestionCreate, QuestionUpdate
from app.schemas.respondent import FormFieldCreate, FormFieldUpdate
from app.services.export_service import (
    field_columns,
    field_var_name,
    find_alias_conflict,
    generate_csv,
    generate_simple_csv,
    item_columns,
    item_var_name,
)


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: validace aliasu ve schématech")
# ──────────────────────────────────────────────────────────────────────

VALID = ["a", "qa1", "dep_1", "x_response", "A" + "b" * 30 + "c",
         "q", "quality", "information", "infos", "inform", "q_3", "Qx1"]
for v in VALID:
    for cls, kw in ((QuestionCreate, {"text": "t"}), (FormFieldCreate, {"field_label": "l"})):
        try:
            obj = cls(alias=v, **kw)
            T.check(obj.alias == v, f"{cls.__name__} přijme alias {v!r}",
                    f"{cls.__name__} změnil alias {v!r} na {obj.alias!r}")
        except ValidationError:
            T.log_fail(f"{cls.__name__} neprávem odmítl alias {v!r}")

INVALID = {
    "začíná číslicí": "1abc",
    "diakritika": "věk",
    "mezera uvnitř": "a b",
    "pomlčka": "a-b",
    "33 znaků": "a" * 33,
    "začíná podtržítkem": "_a",
    "rezervováno q3": "q3",
    "rezervováno Q12": "Q12",
    "rezervováno q3_response": "q3_response",
    "rezervováno q3_x": "q3_x",
    "rezervováno info_age": "info_age",
    "rezervováno INFO_x": "INFO_x",
    "rezervováno info": "info",
    "rezervováno INFO": "INFO",
}
for label, v in INVALID.items():
    for cls, kw in (
        (QuestionCreate, {"text": "t"}),
        (QuestionUpdate, {}),
        (FormFieldCreate, {"field_label": "l"}),
        (FormFieldUpdate, {}),
    ):
        try:
            cls(alias=v, **kw)
            T.log_fail(f"{cls.__name__} neprávem přijal alias ({label}): {v!r}")
        except ValidationError:
            T.log_ok(f"{cls.__name__} odmítne alias ({label}): {v!r}")

for raw, expected in (("", None), ("   ", None), ("  abc  ", "abc"), (None, None)):
    for cls, kw in (
        (QuestionCreate, {"text": "t"}),
        (QuestionUpdate, {}),
        (FormFieldCreate, {"field_label": "l"}),
        (FormFieldUpdate, {}),
    ):
        obj = cls(alias=raw, **kw)
        T.check(obj.alias == expected,
                f"{cls.__name__}: {raw!r} -> {expected!r}",
                f"{cls.__name__}: {raw!r} dalo {obj.alias!r}, čekáno {expected!r}")

# rezervované názvy mají odlišnou chybovou hlášku
for v in ("q3", "info_x"):
    try:
        QuestionUpdate(alias=v)
        T.log_fail(f"rezervovaný {v!r} přijat")
    except ValidationError as e:
        T.check("reserved" in str(e), f"{v!r}: hláška obsahuje 'reserved'",
                f"{v!r}: hláška bez 'reserved': {e}")

# PATCH: explicitní null se liší od nezaslaného pole
for cls in (QuestionUpdate, FormFieldUpdate):
    sent = cls(alias=None).model_dump(exclude_unset=True)
    not_sent = cls().model_dump(exclude_unset=True)
    T.check("alias" in sent and sent["alias"] is None,
            f"{cls.__name__}: explicitní null je v exclude_unset dumpu",
            f"{cls.__name__}: explicitní null chybí: {sent}")
    T.check("alias" not in not_sent,
            f"{cls.__name__}: nezaslaný alias v dumpu není",
            f"{cls.__name__}: nezaslaný alias v dumpu je: {not_sent}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: pomocné funkce názvů sloupců")
# ──────────────────────────────────────────────────────────────────────

def item(id_, order, alias=None):
    return SimpleNamespace(id=id_, order_index=order, alias=alias)


def fld(id_, label, alias=None):
    return SimpleNamespace(id=id_, field_label=label, alias=alias)


T.check(item_var_name(item("i", 3)) == "q3", "položka bez aliasu -> q3", "fallback položky")
T.check(item_var_name(item("i", 3, "dep1")) == "dep1", "položka s aliasem -> alias", "alias položky")
T.check(field_var_name(fld("f", "Věk")) == "info_Věk", "pole bez aliasu -> info_Věk", "fallback pole")
T.check(field_var_name(fld("f", "Věk", "age")) == "age", "pole s aliasem -> alias", "alias pole")
T.check(item_columns("dep1") == [
    "dep1_response", "dep1_certainty", "dep1_input_method", "dep1_base", "dep1_engagement"],
    "item_columns = pět sloupců plného exportu", f"item_columns: {item_columns('dep1')}")
T.check(item_columns("dep1", simple=True) == ["dep1"],
        "item_columns(simple) = holé jméno", "item_columns simple")
T.check(field_columns("age") == ["age"], "field_columns = holé jméno", "field_columns")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: find_alias_conflict")
# ──────────────────────────────────────────────────────────────────────

items = [item("i1", 1, "dep1"), item("i2", 2), item("i3", 3)]
fields = [fld("f1", "Věk", "age"), fld("f2", "Pohlaví")]


def conflict(kind, alias, own_id=None, its=items, fls=fields):
    return find_alias_conflict(kind, alias, own_id, its, fls)


T.check(conflict("item", "DEP1", "i2") is not None,
        "duplicitní alias v jiné velikosti písmen = kolize", "DEP1 vs dep1 nezachyceno")
T.check(conflict("item", "dep1", "i2") is not None,
        "stejný alias jiné položky = kolize", "dep1 nezachyceno")
T.check(conflict("item", "q3", "i2") is not None,
        "alias = fallback jiné položky (q3) = kolize", "q3 nezachyceno")
T.check(conflict("item", "Q3", "i2") is not None,
        "alias Q3 vs fallback q3 = kolize", "Q3 nezachyceno")
T.check(conflict("item", "session_id", "i2") is not None,
        "alias = pevný sloupec session_id = kolize", "session_id nezachyceno")
T.check(conflict("item", "final_theta", "i2") is not None,
        "alias = pevný sloupec final_theta = kolize", "final_theta nezachyceno")
T.check(conflict("item", "Total_Base_Score", "i2") is not None,
        "alias = pevný sloupec total_base_score (jiná velikost) = kolize", "total_base_score")
T.check(conflict("field", "q3", "f2") is not None,
        "alias pole = fallback položky = kolize", "field q3 nezachyceno")
T.check(conflict("field", "info_Pohlaví", "f1") is not None,
        "alias pole = fallback jiného pole = kolize", "info_Pohlaví nezachyceno")
T.check(conflict("field", "AGE", "f2") is not None,
        "alias pole = alias jiného pole v jiné velikosti = kolize", "AGE nezachyceno")

# item x vs pole x_response: sloupce položky x_response kolidují s aliasem pole
fields_x = [fld("f1", "Věk", "x_response")]
T.check(conflict("item", "x", "i2", items, fields_x) is not None,
        "alias položky x vs alias pole x_response = kolize", "x vs x_response nezachyceno")
items_x = [item("i1", 1, "x")]
T.check(conflict("field", "x_response", "f9", items_x, []) is not None,
        "alias pole x_response vs alias položky x = kolize", "pole x_response vs položka x")
T.check(conflict("field", "x_certainty", "f9", items_x, []) is not None,
        "alias pole x_certainty vs sloupce položky x = kolize", "x_certainty")

# vlastní sloupce nekolidují
T.check(conflict("item", "dep1", "i1") is None,
        "znovuuložení vlastního aliasu projde", "vlastní alias označen za kolizi")
T.check(conflict("item", "q2", "i2") is None,
        "alias = vlastní fallback (q2) projde", "vlastní fallback označen za kolizi")
T.check(conflict("field", "age", "f1") is None,
        "znovuuložení vlastního aliasu pole projde", "vlastní alias pole")
T.check(conflict("item", "dep2", "i2") is None,
        "nekolidující alias projde", "dep2 neprávem odmítnut")
T.check(conflict("item", "dep", "i2") is None,
        "alias dep (pouhý prefix dep1) není kolize", "dep prefix")

# create: own_id None
T.check(conflict("item", "dep1", None) is not None,
        "create: duplicitní alias = kolize", "create dep1")

# bez aliasu se nekontroluje
T.check(conflict("item", None, "i2") is None and conflict("item", "", "i2") is None,
        "žádný alias = žádná kontrola", "prázdný alias kontrolován")

# starší data: dvě položky se stejným order_index nesmí zablokovat nesouvisející alias
legacy = [item("a", 1), item("b", 1), item("c", 2)]
T.check(conflict("item", "dep9", "c", legacy, []) is None,
        "duplicitní sloupce ze starších dat nebrání nesouvisejícímu aliasu", "legacy duplicity")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: hlavičky generate_csv a generate_simple_csv")
# ──────────────────────────────────────────────────────────────────────

engine = create_engine("sqlite:///:memory:", future=True)
Base.metadata.create_all(
    engine,
    tables=[
        User.__table__,
        Questionnaire.__table__,
        Question.__table__,
        RespondentSession.__table__,
        Answer.__table__,
        RespondentFormField.__table__,
        RespondentFieldData.__table__,
    ],
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
db = SessionLocal()

db.add_all([
    User(id="uA", email="uA@example.com", password_hash="x", full_name="t"),
    Questionnaire(id="qa", owner_id="uA", title="Alias", is_adaptive=False),
])


def mkq(i, alias=None):
    return Question(
        id=f"qa_q{i}", questionnaire_id="qa", text=f"Q{i}", order_index=i,
        score_yes=1.0, score_no=0.0, score_unknown=0.0,
        irt_discrimination=1.0, irt_difficulty=0.0, irt_guessing=0.0, alias=alias,
    )


db.add_all([mkq(1, "dep1"), mkq(2), mkq(3, "Anx")])
db.add_all([
    RespondentFormField(id="ff_age", questionnaire_id="qa", field_label="Věk",
                        field_type="number", order_index=1, alias="age"),
    RespondentFormField(id="ff_gender", questionnaire_id="qa", field_label="Pohlaví",
                        field_type="text", order_index=2),
])
db.commit()

SUFFIXES = ["response", "certainty", "input_method", "base", "engagement"]
header = generate_csv(db, "qa").splitlines()[0].split(";")
expected_full = (
    ["session_id", "started_at", "completed_at", "is_completed", "final_theta"]
    + ["age", "info_Pohlaví"]
    + [f"dep1_{s}" for s in SUFFIXES]
    + [f"q2_{s}" for s in SUFFIXES]
    + [f"Anx_{s}" for s in SUFFIXES]
    + ["total_base_score", "total_engagement_score", "average_base_score",
       "average_engagement_score", "n_meaningful_responses", "total_assigned",
       "is_evaluable", "input_method_swipe_pct"]
)
T.check(header == expected_full,
        "generate_csv: alias nahrazuje q{n} i info_{label}, bez aliasu fallback",
        f"generate_csv hlavička:\n    {header}\n  čekáno:\n    {expected_full}")

simple_header = generate_simple_csv(db, "qa").splitlines()[0].split(";")
T.check(simple_header == ["session_id", "age", "info_Pohlaví", "dep1", "q2", "Anx"],
        "generate_simple_csv: alias nahrazuje q{n} i info_{label}, bez aliasu fallback",
        f"generate_simple_csv hlavička: {simple_header}")

import sys
sys.exit(T.summary())
