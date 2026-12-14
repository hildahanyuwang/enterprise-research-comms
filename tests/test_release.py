"""The data release case, checked for the things that matter.

The case is real: a published notice of 22 panel datasets, verified against the source
page. The checks here are about not overstating it, and about every economy being
visible on the map rather than quietly dropped.

    python tests/test_release.py
"""

from __future__ import annotations

import json
import shutil
import sys
import threading
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct import release                                   # noqa: E402
from erct.charts import geo                                # noqa: E402

RECORD = ROOT / "assets/releases/wbes_2026_12_formal_panel.json"
WORK = ROOT / "examples/out/_release_test"

checks = []


def check(name, ok, detail=""):
    checks.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"\n        {detail}" if not ok else ""))


def release_checks():
    rec = release.load(RECORD)
    check("the record keeps month precision",
          rec["release_date"] == "2026-12" and rec["date_precision"] == "month")
    check("no day is invented", "day" not in json.dumps(rec).lower()
          or rec["date_note"].startswith("The source page states the month"))
    check("every economy carries an ISO3 code",
          all(len(e["iso3"]) == 3 for e in rec["economies"]) and
          len(rec["economies"]) == rec["count"])

    codes = [e["iso3"] for e in rec["economies"]]
    report = geo.unmatched_report(codes, {e["iso3"]: e["name"] for e in rec["economies"]})
    placed = len(report["drawn_as_polygon"]) + len(report["drawn_as_locator_point"])
    check("every economy is placed on the map",
          placed == rec["count"] and not report["not_placed"],
          f"placed {placed} of {rec['count']}, unplaced {report['not_placed']}")
    check("a small state missing from the basemap gets a locator point",
          "CPV" in report["drawn_as_locator_point"])
    check("South Sudan is matched despite the basemap code mismatch",
          "SSD" in report["drawn_as_polygon"])

    if WORK.exists():
        shutil.rmtree(WORK)
    result = release.build_all(rec, WORK, with_assets=False)
    named = release.named_regions(result["regions"])
    check("an unclassifiable economy is counted, not dropped",
          sum(result["regions"]["by_region"].values()) == rec["count"])
    check("the unclassified entry is excluded from the region count",
          release.UNCLASSIFIED not in named and len(named) == 5, str(named))

    portal = (WORK / "index.html").read_text(encoding="utf-8")
    check("the portal states what it is not", rec["scope_note"] in portal)
    check("the portal distinguishes absence from no data",
          rec["coverage_note"] in portal)
    check("the basemap is attributed", "Made with Natural Earth" in portal)
    check("every economy appears in the table",
          all(e["name"] in portal for e in rec["economies"]))
    check("the interactive map carries both code columns",
          '"ISO_A3"' in portal and '"ADM0_A3"' in portal)

    brief = (WORK / "release_brief.md").read_text(encoding="utf-8")
    # The front matter carries the disclaimer, which names these topics in order to
    # rule them out. Only the body is scanned for claims about them.
    body = brief.split("---", 2)[-1].lower()
    for word in ("productivity", "profitability", "employment growth", "obstacle"):
        check(f"the brief body claims nothing about {word}", word not in body)
    check("the brief states that it reports no survey estimates",
          "reports no survey estimates" in brief)
    csv_text = (WORK / "release_economies.csv").read_text(encoding="utf-8-sig")
    check("the metadata CSV has one row per economy",
          len(csv_text.strip().splitlines()) == rec["count"] + 1)
    check("the source and access date travel with every row",
          csv_text.count(rec["accessed"]) == rec["count"])


def main():
    release_checks()
    print("\n--- studio workbench ---")
    print(f"\n{sum(checks)}/{len(checks)} checks passed")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
