"""Count how many economies each statement is true of, and record how each count was
reached.

Three counts, one denominator. The figures elsewhere show a readable subset of
economies; this file is what lets the piece say how far the pattern goes.

Nothing is estimated. Each row is a comparison of two published numbers, counted. The
derivation file written beside the counts names, for every row, the predicate applied,
the columns it used, the denominator, and which economies satisfied it, so a reader can
go from "155" back to the economy-level rows without taking anything on trust.

These counts are computed here. They are not published by the World Bank, and the
derivation records that distinction.

    python data/prepare.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

from erct.contract import source_digest

HERE = Path(__file__).resolve().parent
SOURCE = "wdi_prices_wide.csv"

# Each row of the figure: the sentence, the test, and the columns the test reads.
RULES = [
    {
        "id": "level_above_2021",
        "statement": "Consumer prices higher in 2024 than in 2021",
        "predicate": "cumulative_price_rise_pct > 0",
        "columns": ["cumulative_price_rise_pct"],
        "test": lambda d: d.cumulative_price_rise_pct > 0,
    },
    {
        "id": "rate_lower_2024",
        "statement": "Inflation lower in 2024 than in 2022",
        "predicate": "inflation_2024 < inflation_2022",
        "columns": ["inflation_2022", "inflation_2024"],
        "test": lambda d: d.inflation_2024 < d.inflation_2022,
    },
    {
        "id": "rate_below_3",
        "statement": "Inflation below 3 percent in 2024",
        "predicate": "inflation_2024 < 3",
        "columns": ["inflation_2024"],
        "test": lambda d: d.inflation_2024 < 3,
    },
    {
        # Counted but not drawn. The figure answers one question in three rows; this
        # count appears in a sentence elsewhere, and a sentence that states a count
        # needs a rule behind it whether or not the count is on a chart.
        "id": "falling_prices_2024",
        "statement": "Prices falling in 2024",
        "predicate": "inflation_2024 < 0",
        "columns": ["inflation_2024"],
        "test": lambda d: d.inflation_2024 < 0,
        "plot": False,
    },
]

INCLUSION = ["inflation_2022", "inflation_2024", "cumulative_price_rise_pct"]

# A second population, with its own rules. The figures that show the G20 plot the two
# end years; a sentence about which of the four years ran highest is a statement about
# 2021 and 2023 as well, and is only checkable if something counts them.
G20_YEARS = ["inflation_2021", "inflation_2022", "inflation_2023", "inflation_2024"]
G20_POPULATION = ("The G20 economies in the rate figures: members with a complete run "
                  "of 2021, 2022, 2023 and 2024, excluding Argentina and Turkiye, "
                  "whose rates are far outside the range of the rest.")


def g20_frame(raw):
    g = raw[(raw.g20 == "yes") & (~raw.iso3.isin(["ARG", "TUR"]))]
    return g.dropna(subset=G20_YEARS)


G20_RULES = [
    {
        "id": "peak_2022",
        "statement": "2022 was the highest of the four years from 2021",
        "predicate": "max(inflation_2021..2024) is inflation_2022",
        "columns": G20_YEARS,
        "test": lambda d: d[G20_YEARS].idxmax(axis=1) == "inflation_2022",
    },
]

# Summary statistics the text uses and no figure plots. Recorded with the method that
# produced them, so a sentence quoting one can be checked rather than trusted.
STATISTICS = [
    {"id": "median_rise", "statement": "Median cumulative price rise, 2021 to 2024",
     "column": "cumulative_price_rise_pct", "method": "median", "unit": "%"},
    {"id": "min_rise", "statement": "Smallest cumulative price rise",
     "column": "cumulative_price_rise_pct", "method": "min", "unit": "%"},
    {"id": "max_rise", "statement": "Largest cumulative price rise",
     "column": "cumulative_price_rise_pct", "method": "max", "unit": "%"},
]

# Economies the figures leave out and the text still names. A reader who sees 320.2 in
# a footnote should be able to find where it came from; it is in the source file, not
# in any chart.
NAMED_OUTSIDE_THE_FIGURES = ["TUR", "ARG"]


def main():
    source = HERE / SOURCE
    raw = pd.read_csv(source)
    complete = raw.dropna(subset=INCLUSION)
    n = len(complete)
    excluded = sorted(set(raw.economy) - set(complete.economy))

    rows, derivations = [], []
    for rule in RULES:
        hit = complete[rule["test"](complete)]
        if rule.get("plot", True):
            rows.append((rule["statement"], len(hit)))
        derivations.append({
            "id": rule["id"],
            "statement": rule["statement"],
            "count": int(len(hit)),
            "denominator": n,
            "predicate": rule["predicate"],
            "columns": rule["columns"],
            "population": (f"The {n} economies with a complete run of "
                           f"{', '.join(INCLUSION)}."),
            "economies": sorted(hit.economy.tolist()),
        })

    g20 = g20_frame(raw)
    for rule in G20_RULES:
        hit = g20[rule["test"](g20)]
        derivations.append({
            "id": rule["id"],
            "statement": rule["statement"],
            "count": int(len(hit)),
            "denominator": int(len(g20)),
            "population": G20_POPULATION,
            "predicate": rule["predicate"],
            "columns": rule["columns"],
            "economies": sorted(hit.economy.tolist()),
        })

    out = pd.DataFrame(rows, columns=["statement", "economies"])
    out["of"] = n
    counts_path = HERE / "how_many.csv"
    out.to_csv(counts_path, index=False, encoding="utf-8")

    stats = []
    for s in STATISTICS:
        col = complete[s["column"]]
        value = {"median": col.median, "min": col.min, "max": col.max}[s["method"]]()
        stats.append({**s, "value": round(float(value), 2), "denominator": n,
                      "statement": f"{s['statement']} ({s['method']} of "
                                   f"{s['column']} over {n} economies)"})

    outside = []
    for iso in NAMED_OUTSIDE_THE_FIGURES:
        row = raw[raw.iso3 == iso]
        if row.empty:
            continue
        r = row.iloc[0]
        outside.append({
            "iso3": iso, "economy": str(r.economy),
            "values": {c: (None if pd.isna(r[c]) else round(float(r[c]), 2))
                       for c in INCLUSION},
            "note": "Named in the text, left out of the figures.",
        })

    derivation = {
        "schema": "erct-derivation/1",
        "computed_here": True,
        # The counts are only true of this version of the file. Recording its digest
        # lets a build refuse to publish a count that was computed from an older one,
        # instead of relying on whoever edits the data to remember this script.
        "source_sha256": source_digest(source),
        "note": ("Counted by this project from the economy-level file named below. "
                 "These counts are not published by the World Bank."),
        "source_file": SOURCE,
        "source": ("World Bank, World Development Indicators "
                   "(FP.CPI.TOTL.ZG, FP.CPI.TOTL), CC BY 4.0"),
        "rows_in_source": int(len(raw)),
        "denominator": n,
        "inclusion": (f"An economy is counted only where all of {', '.join(INCLUSION)} "
                      f"are present."),
        "excluded_count": len(excluded),
        "excluded": excluded,
        "rules": derivations,
        "statistics": stats,
        "outside_the_figures": outside,
    }
    derivation_path = HERE / "how_many.derivation.json"
    derivation_path.write_text(
        json.dumps(derivation, indent=2, ensure_ascii=False), encoding="utf-8")

    print(out.to_string(index=False))
    print(f"\ndenominator {n} of {len(raw)} rows; {len(excluded)} excluded for missing "
          f"values")
    print(f"-> {counts_path.name}, {derivation_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
