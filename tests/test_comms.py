"""The workflow end to end, on a table small enough to check by hand.

Three things are worth a regression test here, and they are the three that broke while
this was being built: a brief that is wrong should fail with a reason rather than half
a publication, the products should all read the same numbers, and a composition that
declares a canvas size should come out at that size.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct.comms import ingest, propose                           # noqa: E402
from erct.comms.brief import BriefError, Plan                    # noqa: E402

CSV = """economy,region,rate_2022,rate_2024,level_change
Alpha,North,9.0,2.0,15.0
Beta,North,6.0,3.0,12.0
Gamma,South,4.0,5.0,9.0
Delta,South,12.0,4.0,22.0
"""

BRIEF = """---
title: A test publication
standfirst: Four economies, two periods, numbers chosen so the arithmetic is obvious.
byline: Test
date: 1 January 2026
source: A test table
access_date: 2026-01-01

dataset:
  file: data.csv

figures:
  - id: rates
    chart: dumbbell
    category: economy
    value: "rate_2022,rate_2024"
    series_labels:
      rate_2022: "2022"
      rate_2024: "2024"
    unit: "%"
    decimals: 1
    sort: desc
    title: Rates in two periods
  - id: level
    chart: barh
    category: economy
    value: level_change
    unit: "%"
    decimals: 1
    title: Change in the level

products:
  - type: article
    figures: [rates, level]
  - type: page
---

{{a: Delta fell by 8 percentage points between 2022 and 2024.}}

[figure:rates]

{{b: The level rose by between 9.0 percent and 22.0 percent.}}

[figure:level]
"""

CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


@case("inspect reports the columns and the roles")
def t_inspect(tmp):
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    report = ingest.scan(tmp)
    sheet = report["materials"][0]["sheets"][0]
    assert sheet["rows"] == 4, sheet["rows"]
    assert "economy" in sheet["columns"]
    values = {c["column"] for c in sheet["value_candidates"]}
    assert {"rate_2022", "rate_2024", "level_change"} <= values, values
    cats = {c["column"] for c in sheet["category_candidates"]}
    assert "region" in cats, cats


@case("propose computes the change and names the mover")
def t_propose(tmp):
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    report = propose.candidates(tmp / "data.csv", category="economy",
                                value="rate_2022,rate_2024", unit="%", decimals=1)
    kinds = {c["kind"] for c in report["candidates"]}
    assert {"highest", "lowest", "spread", "change", "mixed_direction"} <= kinds, kinds
    change = next(c for c in report["candidates"] if c["kind"] == "change")
    assert change["evidence"]["category"] == "Delta", change["evidence"]
    assert change["evidence"]["difference"] == -8.0, change["evidence"]


@case("a brief naming a figure that is not defined says so")
def t_bad_figure(tmp):
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    bad = BRIEF.replace("figures: [rates, level]", "figures: [rates, missing]")
    (tmp / "B.md").write_text(bad, encoding="utf-8")
    try:
        Plan(tmp / "B.md")
    except BriefError as e:
        assert "missing" in str(e), e
        return
    raise AssertionError("an undefined figure was accepted")


@case("a brief naming a file that is not there says which file")
def t_bad_file(tmp):
    bad = BRIEF.replace("file: data.csv", "file: nowhere.csv")
    (tmp / "B.md").write_text(bad, encoding="utf-8")
    try:
        Plan(tmp / "B.md")
    except BriefError as e:
        assert "nowhere.csv" in str(e), e
        return
    raise AssertionError("a missing data file was accepted")


@case("the run computes each figure once and every product reads it")
def t_run(tmp):
    from erct.comms import produce
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    (tmp / "PRODUCTION_BRIEF.md").write_text(BRIEF, encoding="utf-8")
    plan = Plan(tmp / "PRODUCTION_BRIEF.md")
    manifest = produce.run(plan, tmp / "run", quiet=True)
    assert manifest["ok"], manifest["stopped"] or manifest["steps"]
    assert manifest["check"]["errors"] == 0, manifest["check"]["issues"]
    findings = json.loads((tmp / "run/figures/rates/findings.json").read_text(
        encoding="utf-8"))
    chart = findings["charts"][0]
    assert chart["series"] == ["2022", "2024"], chart["series"]
    delta = next(r for r in chart["rows"] if r["category"] == "Delta")
    assert delta["values"]["2022"] == 12.0, delta
    assert (tmp / "run/products/article/report.docx").exists()


@case("a sentence the data contradicts stops the build and names itself")
def t_contradiction(tmp):
    from erct.comms import produce
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    # 17 is not a value, a spread or any pairwise difference in this table. 3 would
    # be: the checker confirms a number exists as some difference in the findings,
    # not as the particular difference the sentence has in mind.
    bad = BRIEF.replace("Delta fell by 8 percentage points",
                        "Delta fell by 17 percentage points")
    (tmp / "B.md").write_text(bad, encoding="utf-8")
    plan = Plan(tmp / "B.md")
    manifest = produce.run(plan, tmp / "run2", quiet=True)
    assert not manifest["ok"], "a contradicted claim was published"
    assert manifest["check"]["errors"] >= 1, manifest["check"]
    assert not (tmp / "run2/products/article/report.docx").exists()


@case("a composition comes out at the size it declares")
def t_infographic(tmp):
    from erct.comms import produce
    from erct.publish import infographic
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    (tmp / "PRODUCTION_BRIEF.md").write_text(BRIEF, encoding="utf-8")
    plan = Plan(tmp / "PRODUCTION_BRIEF.md")
    produce.run(plan, tmp / "run", quiet=True, only=["page"])
    figures = produce._figure_index(tmp / "run/figures")
    spec = {"id": "t", "blocks": [
        {"kind": "title", "headline": "A heading", "standfirst": "A standfirst."},
        {"kind": "units", "span": 6, "total": 40, "value": 40, "columns": 10},
        {"kind": "stat", "span": 6, "value": "40", "label": "of 40"},
        {"kind": "bars", "span": 12, "findings": "level", "unit": "%"},
    ]}
    try:
        written = infographic.render(spec, tmp / "card", figures, size="square")
    except ImportError:
        return "skipped: no browser"
    png = next(p for p in written if p.suffix == ".png")
    from PIL import Image
    with Image.open(png) as im:
        w, h = im.size
    # Rendered at a device scale factor of two, and allowed a few pixels of slack
    # where a grid row cannot be split.
    assert abs(w - 2160) <= 4, w
    assert abs(h - 2160) <= 24, h


@case("a story is one file with no outside references")
def t_story(tmp):
    from erct.comms import produce
    from erct.publish import story
    (tmp / "data.csv").write_text(CSV, encoding="utf-8")
    (tmp / "PRODUCTION_BRIEF.md").write_text(BRIEF, encoding="utf-8")
    plan = Plan(tmp / "PRODUCTION_BRIEF.md")
    produce.run(plan, tmp / "run", quiet=True, only=["page"])
    figures = produce._figure_index(tmp / "run/figures")
    spec = {"id": "s", "title": "T", "standfirst": "S",
            "scenes": [{"heading": "One", "text": ["x"], "figure": "rates",
                        "view": "dumbbell"},
                       {"heading": "Two", "text": ["y"], "figure": "level",
                        "view": "bars", "sort": "desc"}]}
    result = story.build(spec, tmp / "story", figures)
    text = Path(result["html"]).read_text(encoding="utf-8")
    # The SVG namespace is a name, not an address: nothing is fetched from it.
    fetched = re.findall(r'(?:src|href)\s*=\s*["\']https?://[^"\']+', text)
    fetched += re.findall(r"@import|fetch\s*\(|XMLHttpRequest", text)
    assert not fetched, f"the story reaches outside itself: {fetched[:3]}"
    assert "\"rates\"" in text and "\"level\"" in text


def main():
    passed = 0
    for name, fn in CASES:
        with tempfile.TemporaryDirectory() as d:
            try:
                note = fn(Path(d))
            except AssertionError as e:
                print(f"FAIL  {name}\n        {e}")
                continue
            except Exception as e:                               # noqa: BLE001
                print(f"ERROR {name}\n        {type(e).__name__}: {e}")
                continue
        passed += 1
        print(f"PASS  {name}" + (f"  ({note})" if note else ""))
    print(f"\n{passed}/{len(CASES)} workflow cases passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
