"""Render one example of every chart type and fail loudly if any of them does not.

    python tests/render_gallery.py

Writes examples/out/<id>/ for each case and a contact sheet at examples/out/_gallery.png
so the output can be looked at, not just counted.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRACTICE = "examples/practice.xlsx"
DEMO = "examples/microdata_demo.xlsx"
WIDE3 = ("--value", "Firms with bank loans,Firms experiencing outages,"
                    "Firms offering formal training")

CASES = [
    ("barh", [PRACTICE, "--sheet", "Indicators",
              "--filter", "Indicator=Firms with bank loans", "--filter", "Survey year=2025",
              "--category", "Economy", "--value", "Value", "--chart", "barh",
              "--title", "Access to bank credit differs by 16 percentage points in 2025",
              "--subtitle", "Share of surveyed firms with a bank loan or line of credit"]),
    ("grouped", [PRACTICE, "--sheet", "Indicators", "--filter", "Survey year=2025",
                 "--category", "Economy", "--value", "Value", "--series", "Indicator",
                 "--chart", "barh",
                 "--title", "Three business-environment indicators, 2025"]),
    ("line", [DEMO, "--sheet", "panel", "--category", "Survey year",
              "--value", "Firms with bank loans", "--series", "Economy",
              "--chart", "line", "--sort", "category", "--height", "2.9",
              "--title", "Access to bank credit rose in both economies, 2019 to 2025"]),
    ("dumbbell", [DEMO, "--sheet", "panel", "--category", "Economy",
                  "--value", "Firms with bank loans", "--series", "Survey year",
                  "--filter", "Survey year=2019|2025", "--chart", "dumbbell",
                  "--title", "Both economies gained, and the gap did not close",
                  "--subtitle", "Share of surveyed firms with a bank loan"]),
    ("slope", [DEMO, "--sheet", "panel", "--category", "Economy",
               "--value", "Firms with bank loans", "--series", "Survey year",
               "--filter", "Survey year=2019|2025", "--chart", "slope", "--height", "2.6",
               "--title", "Change between the two survey rounds"]),
    ("dot", [DEMO, "--sheet", "wide_indicators", "--category", "Economy",
             "--value", "Firms offering formal training", "--chart", "dot",
             "--highlight", "Economy C",
             "--title", "Economy C has the lowest share of firms offering formal training"]),
    ("heatmap", [DEMO, "--sheet", "wide_indicators", "--category", "Economy", *WIDE3,
                 "--chart", "heatmap",
                 "--title", "Three indicators across four economies",
                 "--subtitle", "Share of surveyed firms, most recent survey"]),
    ("smallmult", [DEMO, "--sheet", "wide_indicators", "--category", "Economy", *WIDE3,
                   "--chart", "small_multiples",
                   "--title", "Each indicator on its own panel, one shared axis"]),
    ("micro", [DEMO, "--sheet", "firms", "--category", "region",
               "--value", "k8_has_loan", "--series", "size_class", "--mode", "micro",
               "--weight", "wt_strata", "--missing", "-9", "-99", "--scale", "100",
               "--chart", "barh",
               "--title", "Share of firms with a bank loan, by region and firm size",
               "--subtitle", "Weighted estimates, synthetic microdata extract"]),
]

COMMON = ["--unit", "%", "--decimals", "0", "--sort", "desc",
          "--source", "Synthetic practice data, not World Bank estimates"]


def main():
    failures = []
    for name, args in CASES:
        out = f"examples/out/{name}"
        cmd = [sys.executable, "-m", "erct.cli_chart", args[0], *COMMON, *args[1:],
               "--id", name, "--out", out]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        png = ROOT / out / "chart.png"
        ok = r.returncode == 0 and png.exists()
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            failures.append((name, (r.stderr or r.stdout).strip()[-400:]))

    for name, err in failures:
        print(f"\n--- {name} ---\n{err}")

    try:
        from PIL import Image
        shots = [ROOT / f"examples/out/{n}/chart.png" for n, _ in CASES]
        shots = [p for p in shots if p.exists()]
        imgs = [Image.open(p) for p in shots]
        w = max(i.width for i in imgs)
        sc = [i.resize((w, int(i.height * w / i.width))) for i in imgs]
        h = sum(i.height for i in sc) + 28 * len(sc)
        sheet = Image.new("RGB", (w, h), "white")
        y = 0
        for i in sc:
            sheet.paste(i, (0, y))
            y += i.height + 28
        sheet.resize((int(w * 0.5), int(h * 0.5))).save(ROOT / "examples/out/_gallery.png")
        print(f"\nContact sheet: examples/out/_gallery.png ({len(imgs)} charts)")
    except ImportError:
        pass

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
