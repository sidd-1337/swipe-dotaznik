"""Sdílená validace aliasu (názvu proměnné v CSV exportu)."""

import re
from typing import Annotated

from pydantic import BeforeValidator

ALIAS_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")
# Vyhrazené jmenné prostory výchozích názvů sloupců: q{n} (samotné nebo s
# příponou za podtržítkem) a info (samotné nebo info_ s příponou), bez ohledu
# na velikost písmen. Alias je nesmí napodobit, aby kolize s výchozím názvem
# nemohla vzniknout později (smazání aliasu, nová položka, změna popisku,
# přeřazení); holé "info" je vyhrazené, protože sloupce info_response atd.
# by padly do jmenného prostoru info_{popisek}.
RESERVED_PATTERN = re.compile(r"^(q\d+(_|$)|info(_|$))", re.IGNORECASE)


def _normalize_alias(value):
    """Ořízne okolní mezery, prázdný řetězec převede na None a ověří vzor."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("alias must be a string")
    value = value.strip()
    if value == "":
        return None
    if not ALIAS_PATTERN.fullmatch(value):
        raise ValueError(
            "alias must start with a letter and contain only ASCII letters, "
            "digits and underscore (max 32 characters)"
        )
    if RESERVED_PATTERN.match(value):
        raise ValueError("alias uses a reserved name (q<number>, info or info_ prefix)")
    return value


Alias = Annotated[str | None, BeforeValidator(_normalize_alias)]
