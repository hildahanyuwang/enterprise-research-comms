"""Regression tests built from the editorial casebook.

Three errors that published numbers invite, each with a correct counterpart:

1. A share of investment described as a share of firms. 0.28 percent is the share of
   investment financed by banks; it is not the share of firms holding a loan.
2. A difference in percentage points described as a relative percentage. 32 against 16
   is 16 percentage points, or twice the share, not "16 percent higher".
3. A multiple stated without checking the ratio.

Figures come from `tests/fixtures_claim_tests.json`, which records them as published
estimates that have not been independently recomputed from microdata.

    python tests/test_casebook.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct.editorial import linter                       # noqa: E402
from erct.editorial.indicators import denominator_of    # noqa: E402

FIXTURES = json.loads((ROOT / "tests/fixtures_claim_tests.json").read_text(encoding="utf-8"))


def chart_from(test, chart_id, indicator_id):
    values = test["values"]
    return {
        "id": chart_id, "type": "barh", "title": test["unit"], "subtitle": "",
        "unit": "%", "decimals": 2 if min(values.values()) < 1 else 0,
        "category_label": "Group", "series": ["value"], "highlight": None,
        "indicator": indicator_id,
        "rows": [{"category": k, "values": {"value": float(v)}} for k, v in values.items()],
        "footer": [f"Source: {FIXTURES['source']}", FIXTURES["status"]],
    }


def registry_from(test, indicator_id):
    return {indicator_id: {"id": indicator_id, "variables": "",
                           "en_paraphrase": test["unit"], "interpretation": "",
                           "denominator": denominator_of(test["unit"])}}


def run(name, text, charts, registry, want_level, want_word):
    issues = linter.check_text(text, charts, registry)
    hit = [i for i in issues if i.level == want_level
           and want_word.lower() in f"{i.kind} {i.message}".lower()]
    ok = bool(hit)
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        for i in issues:
            print(f"        got {i.level}: {i.message}")
        if not issues:
            print("        got nothing at all")
    return ok


def main():
    tests = {t["id"]: t for t in FIXTURES["tests"]}
    denom, gender = tests["denominator"], tests["gender_gap"]

    d_chart = chart_from(denom, "afg_investment", "afg_investment")
    d_reg = registry_from(denom, "afg_investment")
    g_chart = chart_from(gender, "afg_credit", "afg_credit")
    g_reg = registry_from(gender, "afg_credit")

    print(f"denominator read from the indicator description: "
          f"{d_reg['afg_investment']['denominator']!r}")
    print(f"gender-gap denominator: {g_reg['afg_credit']['denominator']!r}\n")

    cases = [
        ("rejects the denominator swap",
         f"In Afghanistan, {denom['values']['Afghanistan']} percent of firms have a "
         f"bank loan.", {"afg_investment": d_chart}, d_reg, "error", "denominator"),
        ("accepts the correct denominator",
         f"Banks financed {denom['values']['Afghanistan']} percent of investment.",
         {"afg_investment": d_chart}, d_reg, "info", "denominator matches"),
        ("rejects percent where percentage points are meant",
         f"Women-led firms are {gender['expected_pp']} percent more likely to be fully "
         f"credit constrained.", {"afg_credit": g_chart}, g_reg, "error", "percentage points"),
        ("accepts the percentage-point statement",
         f"The gap amounts to {gender['expected_pp']} percentage points.",
         {"afg_credit": g_chart}, g_reg, "info", "matches"),
        ("accepts the verified multiple",
         "Women-led firms are twice as likely to be fully credit constrained.",
         {"afg_credit": g_chart}, g_reg, "info", "ratio"),
        ("rejects an unsupported multiple",
         "Women-led firms are five times as likely to be fully credit constrained.",
         {"afg_credit": g_chart}, g_reg, "error", "ratio"),
    ]

    failures = sum(0 if run(*c) else 1 for c in cases)
    print(f"\n{len(cases) - failures}/{len(cases)} casebook cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
