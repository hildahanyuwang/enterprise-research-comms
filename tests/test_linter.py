"""Regression tests for the claim checker.

Case 1 is the real defect this checker exists for. An earlier draft of the demo brief
said the economy reporting outages most often was not the one holding credit least
often. Every number around that sentence was right; the claim was backwards. In the
2025 data Economy A has both the highest outage share (18 percent) and the lowest
credit share (32 percent), so the sentence was false and no digit-matching check could
have caught it.

    python tests/test_linter.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct.contract import chart_index          # noqa: E402
from erct.editorial import linter              # noqa: E402

FINDINGS = [ROOT / "examples/out/loans/findings.json",
            ROOT / "examples/out/three/findings.json"]

CASES = [
    # (name, text, expected level, a word that must appear in the message)
    ("backwards cross-indicator claim",
     "The economy where firms most often report power outages is not the economy "
     "where firms least often hold a loan.",
     "error", "ends"),
    ("correct cross-indicator claim",
     "The economy where firms most often report power outages is also the economy "
     "where firms least often hold a bank loan.",
     "info", "holds"),
    ("wrong superlative",
     "Economy D has the highest share of firms with bank loans.",
     "error", "but that is"),
    ("right superlative",
     "Economy B has the highest share of firms with bank loans.",
     "info", "indeed"),
    ("wrong range",
     "The share of firms with bank loans runs from 20 percent to 60 percent.",
     "warn", "does not match"),
    ("right range",
     "The share of firms with bank loans runs from 32 percent to 48 percent.",
     "info", "range"),
    ("wrong gap",
     "Twelve percentage points separate the highest economy from the lowest.",
     "error", "does not match"),
    ("right gap",
     "Sixteen percentage points separate the highest economy from the lowest.",
     "info", "matches"),
    ("invented number",
     "Some 37 percent of firms with bank loans reported a loan.",
     "error", "does not appear"),
    ("percent used for a difference",
     "The gap between the two economies is 16 percent.",
     "error", "percentage points"),
    ("causal wording",
     "Power outages cause firms to lose access to bank loans.",
     "warn", "causal"),
    ("compound number word read whole",
     "Twenty-seven percentage points separate the highest economy from the lowest.",
     "error", "does not match"),
    ("editorial filler",
     "Reading the three indicators together complicates the obvious story.",
     "warn", "rhetorical"),
]


def ensure_fixtures():
    if all(f.exists() for f in FINDINGS):
        return
    print("fixtures missing; run tests/render_gallery.py and the demo first")
    sys.exit(2)


def main():
    ensure_fixtures()
    charts, _ = chart_index(FINDINGS)
    failures = 0
    for name, text, want_level, want_word in CASES:
        issues = linter.check_text(text, charts)
        hit = [i for i in issues if i.level == want_level and want_word.lower() in i.message.lower()]
        ok = bool(hit)
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            failures += 1
            for i in issues:
                print(f"        got {i.level}: {i.message}")
            if not issues:
                print("        got nothing at all")
    print(f"\n{len(CASES) - failures}/{len(CASES)} linter cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
