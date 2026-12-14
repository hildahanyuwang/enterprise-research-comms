"""Count how many economies each statement is true of.

Three counts, one denominator. The figures elsewhere show a readable subset of
economies; this file is what lets the piece say how far the pattern goes without
asking a reader to take it on trust.

Nothing is estimated here. Each row is a comparison of two published numbers, counted.

    python data/prepare.py
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def main():
    d = pd.read_csv(HERE / "wdi_prices_wide.csv")
    complete = d.dropna(subset=["inflation_2022", "inflation_2024",
                                "cumulative_price_rise_pct"])
    n = len(complete)
    rows = [
        ("Consumer prices higher in 2024 than in 2021",
         int((complete.cumulative_price_rise_pct > 0).sum())),
        ("Inflation lower in 2024 than in 2022",
         int((complete.inflation_2024 < complete.inflation_2022).sum())),
        ("Inflation below 3 percent in 2024",
         int((complete.inflation_2024 < 3).sum())),
    ]
    out = pd.DataFrame(rows, columns=["statement", "economies"])
    out["of"] = n
    path = HERE / "how_many.csv"
    out.to_csv(path, index=False, encoding="utf-8")
    print(out.to_string(index=False))
    print(f"\n-> {path.name} ({n} economies with data for 2021, 2022 and 2024)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
