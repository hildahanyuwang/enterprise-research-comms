"""Indicator definitions, and the denominator confusion they exist to prevent.

The most expensive editorial error in survey communication is not a wrong digit. It is
a right digit attached to the wrong denominator: "0.28 percent of firms have a bank
loan", where 0.28 percent is the share of *investment* financed by banks. The number is
correct, the sentence is false, and nothing in the spreadsheet looks wrong.

So an indicator carries its denominator explicitly, and the checker compares the noun a
sentence puts the number on against the denominator the indicator actually has.

`assets/editorial/indicators.csv` holds the registry: an id, the questionnaire
variables, an English paraphrase of the definition, a proposed Spanish rendering, and
the interpretation note. The Spanish is proposed, not an official equivalent, and the
English paraphrases are paraphrases: both carry their status in the file.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "editorial"

# The noun a share is "of". A sentence that attaches a value to the wrong one of these
# has changed what the number means.
DENOMINATORS = {
    "firms": r"\b(?:firms?|establishments?|enterprises?|businesses|companies)\b",
    "investment": r"\b(?:investment|capital expenditure|fixed assets)\b",
    "working capital": r"\bworking capital\b",
    "sales": r"\b(?:sales|turnover|revenue)\b",
    "workers": r"\b(?:workers?|employees?|employment|staff)\b",
    "applications": r"\b(?:applications?|applicants?)\b",
}


def load_indicators(path: Path | None = None) -> dict:
    path = Path(path or ASSETS / "indicators.csv")
    if not path.exists():
        return {}
    rows = list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))
    out = {}
    for r in rows:
        r["denominator"] = denominator_of(r.get("en_paraphrase", "") + " " +
                                          r.get("interpretation", ""))
        out[r["id"]] = r
    return out


def load_glossary(path: Path | None = None) -> list[dict]:
    path = Path(path or ASSETS / "glossary.csv")
    if not path.exists():
        return []
    return list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))


def load_pairs(path: Path | None = None) -> list[dict]:
    path = Path(path or ASSETS / "editorial_pairs.csv")
    if not path.exists():
        return []
    return list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))


def denominator_of(text: str) -> str:
    """Which population the indicator is a share of, read from its own description."""
    low = (text or "").lower()
    for name, pattern in DENOMINATORS.items():
        if re.search(pattern, low):
            return name
    return ""


def denominator_in_sentence(sentence: str) -> str:
    """Which population the sentence attaches the number to."""
    m = re.search(r"(?:percent|%|share|proportion)\s+of\s+([a-z\s]{3,30})", sentence, re.I)
    if m:
        found = denominator_of(m.group(1))
        if found:
            return found
    for name, pattern in DENOMINATORS.items():
        if re.search(pattern, sentence, re.I):
            return name
    return ""
