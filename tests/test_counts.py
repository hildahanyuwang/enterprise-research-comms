"""Regression tests for count claims and for the figure a claim is bound to.

Both defects these cover were live in the published example.

A sentence saying inflation was lower in 155 of 174 economies was recorded against a
chart of seventeen G20 members, with the calculation "Russian Federation 13.74 minus
China 1.97 = 11.77 percentage points" — arithmetic nobody had performed, attached to a
population the figure does not hold. The claim was picked by word overlap, and the words
that would have identified the right figure were filtered out as too common.

The counts themselves were unverifiable. 155 is not a value any chart plots, so every
check passed over it and the claim went out marked for review, which is the same state
a wrong count would have reached.

    python tests/test_counts.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct import evidence                        # noqa: E402
from erct.editorial import linter                # noqa: E402

DERIVATION = {
    "schema": "erct-derivation/1",
    "computed_here": True,
    "source_file": "panel.csv",
    "rows_in_source": 185,
    "denominator": 174,
    "inclusion": "An economy is counted only where all three columns are present.",
    "excluded_count": 11,
    "rules": [
        {"id": "level", "statement": "Prices higher than in 2021", "count": 174,
         "denominator": 174, "predicate": "rise_pct > 0", "columns": ["rise_pct"]},
        {"id": "lower", "statement": "Inflation lower than in 2022", "count": 155,
         "denominator": 174, "predicate": "y2024 < y2022",
         "columns": ["y2022", "y2024"]},
        {"id": "below3", "statement": "Inflation below 3 percent", "count": 87,
         "denominator": 174, "predicate": "y2024 < 3", "columns": ["y2024"]},
    ],
}

COUNTS = {
    "id": "how_many", "type": "barh", "title": "How many economies",
    "subtitle": "Number of economies", "unit": "", "decimals": 0,
    "category_label": "statement", "series": ["economies"], "footer": [],
    "derivation": DERIVATION,
    "rows": [{"category": "Prices higher than in 2021", "values": {"economies": 174}},
             {"category": "Inflation lower than in 2022", "values": {"economies": 155}},
             {"category": "Inflation below 3 percent", "values": {"economies": 87}}],
}

# A second figure, so a claim has something wrong to be bound to. These are the two
# economies the word-overlap fallback used to reach for.
RATES = {
    "id": "rates", "type": "dumbbell", "title": "Inflation, 2022 and 2024",
    "subtitle": "Annual percent", "unit": "%", "decimals": 1,
    "category_label": "economy", "series": ["2022", "2024"], "footer": [],
    "rows": [{"category": "China", "values": {"2022": 1.97, "2024": 0.2}},
             {"category": "Russia", "values": {"2022": 13.74, "2024": 8.4}}],
}

CHARTS = {"how_many": COUNTS, "rates": RATES}

CASES = [
    ("count stated correctly",
     "Inflation was lower in 2024 than in 2022 in 155 of those 174 economies.",
     "info", "y2024 < y2022"),
    ("second count in the same sentence",
     "Inflation was lower in 155 of those 174 economies, and below 3 percent in 87 "
     "of them.",
     "info", "y2024 < 3"),
    ("count nothing derives",
     "Inflation was lower in 2024 than in 2022 in 150 of those 174 economies.",
     "error", "not a count"),
    ("denominator nothing counts within",
     "Inflation was lower in 155 of those 180 economies.",
     "error", "not a population"),
    ("count larger than its denominator",
     "Inflation was lower in 200 of those 174 economies.",
     "error", "more than the population"),
    ("every one of them",
     "In all 174, consumer prices in 2024 stood above their 2021 level.",
     "info", "rise_pct > 0"),
    ("none of them, read as a remainder",
     "In none of the 174 were consumer prices back to where they stood in 2021.",
     "info", "remainder"),
    ("the remainder stated as a count",
     "Inflation was no lower in 19 of those 174 economies.",
     "info", "remainder"),
]


def check(text):
    return linter.check_text(text, CHARTS)


def case_results():
    for name, text, level, word in CASES:
        issues = check(text)
        hit = any(i.level == level and word.lower() in i.message.lower()
                  for i in issues)
        yield name, hit, issues


def a_figures_own_rows_are_a_population():
    """`one of the two economies here` counts inside a chart, not inside a derivation.

    The derivation knows one population, of 174. Reading its denominator as the only
    legitimate one turns a sentence about a two-row figure into a reported error.
    """
    issues = check("Inflation was lower in 2024 in one of the two economies here.")
    wrong = [i for i in issues if i.kind in {"wrong denominator", "impossible count"}]
    return not wrong, issues


def no_duplicate_verdicts():
    """One stated count, one verdict. Two readings of the same number read as doubt."""
    issues = check("Inflation was lower in 2024 than in 2022 in 155 of those 174 "
                   "economies, and below 3 percent in 87 of them.")
    counted = [i for i in issues if "155 of 174" in i.message]
    warns = [i for i in issues if i.level == "warn"]
    return len(counted) == 1 and not warns, issues


def bound_to_the_named_figure():
    """`{{id@figure: ...}}` decides the figure; word overlap does not get a vote."""
    body = ("{{fell@how_many: Inflation was lower in 2024 than in 2022 in 155 of those "
            "174 economies.}}")
    claim = evidence.build(body, CHARTS)[0]
    ok = (claim.chart_ids == ["how_many"]
          and claim.status == evidence.VERIFIED
          and "y2024 < y2022" in claim.calculation
          and "minus" not in claim.calculation
          and set(claim.evidence_hashes) == {"how_many"})
    return ok, claim


def calculation_names_its_source():
    """The evidence panel has to say the counts were made here, not published."""
    body = "{{level@how_many: In all 174, prices stood above their 2021 level.}}"
    claim = evidence.build(body, CHARTS)[0]
    ok = ("panel.csv" in claim.calculation
          and "174 of 174" in claim.calculation
          and "11 of 185" in claim.calculation)
    return ok, claim


def unknown_figure_is_refused():
    try:
        evidence.build("{{a@nowhere: One hundred economies.}}", CHARTS)
    except KeyError as e:
        return "nowhere" in str(e), str(e)
    return False, "no error raised"


def unbound_claim_still_works():
    """Briefs written before figure binding existed must keep building."""
    claims = evidence.build("{{Inflation fell in China between 2022 and 2024.}}",
                            CHARTS)
    return len(claims) == 1 and bool(claims[0].chart_ids), claims


def main():
    failures = 0
    for name, ok, issues in case_results():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            failures += 1
            for i in issues:
                print(f"        got {i.level}: {i.message}")
            if not issues:
                print("        got nothing at all")

    for name, (ok, detail) in [
            ("a figure's own rows are a population too",
             a_figures_own_rows_are_a_population()),
            ("one verdict per stated count", no_duplicate_verdicts()),
            ("claim bound to the figure it names", bound_to_the_named_figure()),
            ("calculation names its source file", calculation_names_its_source()),
            ("a figure that does not exist is refused", unknown_figure_is_refused()),
            ("an unbound claim still builds", unbound_claim_still_works())]:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            failures += 1
            print(f"        got {detail}")

    total = len(CASES) + 6
    print(f"\n{total - failures}/{total} count cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
