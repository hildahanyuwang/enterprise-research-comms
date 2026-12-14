"""The whole workflow on synthetic data, end to end.

    python examples/run_demo.py

Analysis, figures, a project manifest, the editorial check, the publication in HTML and
Word, a printed PDF, social cards and an animation. Every step prints the command it
ran, so the demo doubles as the documentation for how the pieces fit together.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = "examples/out"

STEPS = [
    ("Diagnose the workbook",
     ["chart", "examples/practice.xlsx", "--out", f"{OUT}/_profile"]),

    ("Figure 1: one indicator, one year",
     ["chart", "examples/practice.xlsx", "--sheet", "Indicators",
      "--filter", "Indicator=Firms with bank loans", "--filter", "Survey year=2025",
      "--category", "Economy", "--value", "Value", "--unit", "%", "--decimals", "0",
      "--id", "loans",
      "--title", "Access to bank credit differs by 16 percentage points across the "
                 "economies surveyed in 2025",
      "--subtitle", "Share of surveyed firms with a bank loan or line of credit",
      "--source", "Synthetic practice workbook, not World Bank estimates",
      "--access-date", "2026-12-12",
      "--note", "Economy C is excluded: its most recent survey round is 2024.",
      "--out", f"{OUT}/loans"]),

    ("Figure 2: three indicators, grouped",
     ["chart", "examples/practice.xlsx", "--sheet", "Indicators",
      "--filter", "Survey year=2025", "--category", "Economy", "--value", "Value",
      "--series", "Indicator", "--unit", "%", "--decimals", "0", "--id", "three",
      "--title", "Three business-environment indicators, 2025",
      "--subtitle", "Share of surveyed firms, by economy",
      "--source", "Synthetic practice workbook, not World Bank estimates",
      "--access-date", "2026-12-12", "--out", f"{OUT}/three"]),

    ("Project manifest over both findings files",
     ["project", f"{OUT}/loans/findings.json", f"{OUT}/three/findings.json",
      "--title", "Credit and the business environment, synthetic demonstration",
      "--out", f"{OUT}/project.json"]),

    ("Check the prose against the data",
     ["lint", "--brief", "examples/brief_credit.md",
      "--findings", f"{OUT}/loans/findings.json", f"{OUT}/three/findings.json"]),

    ("Publication: HTML, Word and PDF",
     ["report", "--brief", "examples/brief_credit.md",
      "--findings", f"{OUT}/loans/findings.json", f"{OUT}/three/findings.json",
      "--out", f"{OUT}/report", "--pdf"]),

    ("Social cards",
     ["cards", f"{OUT}/loans/findings.json", "--kicker", "Enterprise analysis",
      "--title", "Access to bank credit differs by 16 percentage points",
      "--cta", "Read the brief", "--out", f"{OUT}/cards"]),

    ("Animated figure",
     ["animate", f"{OUT}/loans/findings.json", "--motion", "reveal",
      "--frames", "20", "--hold", "10", "--out", f"{OUT}/anim"]),
]


def main():
    failures = []
    for title, args in STEPS:
        print("\n" + "=" * 74)
        print(title)
        print("  python -m erct " + " ".join(
            a if " " not in a else f'"{a}"' for a in args))
        print("=" * 74)
        r = subprocess.run([sys.executable, "-m", "erct", *args], cwd=ROOT)
        if r.returncode != 0:
            failures.append(title)
    print("\n" + "=" * 74)
    if failures:
        print("FAILED: " + "; ".join(failures))
    else:
        print(f"All {len(STEPS)} steps completed. Open {OUT}/report/index.html")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
