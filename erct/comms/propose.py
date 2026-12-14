"""Candidate findings, computed rather than suggested.

Every comparison a table supports is arithmetic: which category is highest, how far
apart the ends are, which moved most between two periods, which changed places, which
report nothing. This module works all of them out and attaches the numbers that make
each one true.

It does not rank them by interest, because interest is not a property of the table. A
twenty-point gap can be the whole story or an artefact of two categories that should
never have been compared, and only someone who knows the subject can tell. What this
step guarantees is narrower and more useful: whatever is chosen, the arithmetic behind
it is right, and the sentence offered for it is one the checker will verify.

The wide table is built by the same code path as `erct chart`, so a candidate's numbers
and the figure's numbers cannot drift apart.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from .. import comms
from ..analyze import apply_filters, build_table, read_any

DEFAULTS = dict(mode="aggregate", weight=None, missing=(), keep_codes=False,
                min_n=30, scale=1.0, sort="none", benchmark=None, unit="", decimals=1)


def _pp(unit):
    return " percentage points" if str(unit).strip() == "%" else ""


def _fmt(v, decimals, unit):
    s = f"{v:,.{decimals}f}"
    return f"{s}%" if str(unit).strip() == "%" else s


def wide_table(path, *, sheet=None, header_row=1, filters=(), category, value,
               series=None, unit="", decimals=1, missing=(), scale=1.0,
               keep_codes=False):
    """The category-by-series table the figure would plot."""
    df, sheet_name, all_sheets = read_any(Path(path), sheet, header_row)
    log, excluded, stats = [], [], {}
    df = apply_filters(df, list(filters), log)
    if df.empty:
        raise ValueError(f"no rows left after filters {list(filters)}")
    args = SimpleNamespace(**{**DEFAULTS, "category": category, "value": value,
                              "series": series, "unit": unit, "decimals": decimals,
                              "missing": list(missing), "scale": scale,
                              "keep_codes": keep_codes})
    wide, _n = build_table(df, args, log, excluded, stats)
    return wide, {"sheet": sheet_name, "rows_after_filters": int(len(df)),
                  "filters": list(filters), "log": log, "excluded": excluded}


def _chart_args(base, **extra):
    out = dict(base)
    out.update(extra)
    return out


def candidates(path, *, sheet=None, header_row=1, filters=(), category, value,
               series=None, unit="", decimals=1, benchmark=None, missing=(),
               scale=1.0, source="", access_date="") -> dict:
    """Every comparison the table supports, each with its evidence."""
    wide, meta = wide_table(path, sheet=sheet, header_row=header_row, filters=filters,
                            category=category, value=value, series=series, unit=unit,
                            decimals=decimals, missing=missing, scale=scale)
    cols = [str(c) for c in wide.columns]
    wide.columns = cols
    unit_label = str(unit).strip()
    base_chart = {"file": str(path), "sheet": sheet, "header_row": header_row,
                  "filter": list(filters), "category": category, "value": value,
                  "series": series, "unit": unit, "decimals": decimals,
                  "source": source, "access_date": access_date}
    out = []

    def add(kind, statement, evidence, chart, note=""):
        out.append({"id": f"c{len(out) + 1:02d}", "kind": kind,
                    "statement": statement, "evidence": evidence,
                    "chart": chart, "note": note})

    # --- one series at a time: ends, spread, emptiness ---------------------------
    for col in cols:
        s = wide[col].dropna()
        if len(s) < 2:
            continue
        top, bottom = s.idxmax(), s.idxmin()
        hi, lo = float(s.max()), float(s.min())
        add("highest",
            f"{top} has the highest {col.lower()} of the {len(s)} shown, at "
            f"{_fmt(hi, decimals, unit)}.",
            {"category": str(top), "series": col, "value": hi, "n": len(s)},
            _chart_args(base_chart, chart="barh", sort="desc", value=col if series is None and len(cols) > 1 else value,
                        highlight=str(top)))
        add("lowest",
            f"{bottom} has the lowest {col.lower()} of the {len(s)} shown, at "
            f"{_fmt(lo, decimals, unit)}.",
            {"category": str(bottom), "series": col, "value": lo, "n": len(s)},
            _chart_args(base_chart, chart="barh", sort="asc", highlight=str(bottom)))
        add("spread",
            f"{round(hi - lo, decimals):g}{_pp(unit)} separate {top} from {bottom}.",
            {"high": {"category": str(top), "value": hi},
             "low": {"category": str(bottom), "value": lo},
             "difference": round(hi - lo, decimals)},
            _chart_args(base_chart, chart="barh", sort="desc"))
        clustered = int(((s >= lo) & (s <= lo + (hi - lo) * 0.25)).sum())
        if clustered >= max(3, len(s) // 2):
            add("clustered",
                f"{clustered} of the {len(s)} fall in the bottom quarter of the range, "
                f"between {_fmt(lo, decimals, unit)} and "
                f"{_fmt(lo + (hi - lo) * 0.25, decimals, unit)}.",
                {"series": col, "in_band": clustered, "of": len(s),
                 "band": [lo, round(lo + (hi - lo) * 0.25, 6)]},
                _chart_args(base_chart, chart="dot", sort="desc"),
                "A crowded band is worth saying plainly. It is also the case where a "
                "ranking chart invites a reader to see order that the data does not "
                "support.")
        blank = [str(i) for i in wide.index if pd.isna(wide.loc[i, col])]
        if blank:
            add("missing",
                f"{len(blank)} of {len(wide)} report nothing for {col.lower()}: "
                f"{', '.join(blank[:6])}" + (" ..." if len(blank) > 6 else "") + ".",
                {"series": col, "missing": blank},
                _chart_args(base_chart, chart="barh", sort="desc"),
                "Missing is not zero. Say which categories report nothing, or drop them "
                "and say that instead.")

    # --- two series: change, direction, reordering -------------------------------
    if len(cols) == 2:
        a, b = cols
        both = wide[[a, b]].dropna()
        if len(both) >= 1:
            diff = (both[b] - both[a]).round(decimals)
            rose = diff[diff > 0]
            fell = diff[diff < 0]
            if len(diff):
                biggest = diff.abs().idxmax()
                add("change",
                    f"{biggest} moved most between {a} and {b}, from "
                    f"{_fmt(float(both.loc[biggest, a]), decimals, unit)} to "
                    f"{_fmt(float(both.loc[biggest, b]), decimals, unit)}, a difference "
                    f"of {abs(float(diff[biggest])):g}{_pp(unit)}.",
                    {"category": str(biggest), "from": float(both.loc[biggest, a]),
                     "to": float(both.loc[biggest, b]),
                     "difference": float(diff[biggest])},
                    _chart_args(base_chart, chart="dumbbell", sort="none"))
            if len(rose) and len(fell):
                add("mixed_direction",
                    f"Between {a} and {b}, {len(rose)} rose and {len(fell)} fell.",
                    {"rose": [str(i) for i in rose.index],
                     "fell": [str(i) for i in fell.index]},
                    _chart_args(base_chart, chart="dumbbell", sort="none"),
                    "A mixed direction is a finding. An average over it is usually not.")
            elif len(diff) and (diff > 0).all():
                add("same_direction",
                    f"Every one of the {len(diff)} rose between {a} and {b}.",
                    {"n": len(diff), "direction": "up"},
                    _chart_args(base_chart, chart="dumbbell", sort="none"))
            elif len(diff) and (diff < 0).all():
                add("same_direction",
                    f"Every one of the {len(diff)} fell between {a} and {b}.",
                    {"n": len(diff), "direction": "down"},
                    _chart_args(base_chart, chart="dumbbell", sort="none"))
            if len(both) >= 3:
                order_a = both[a].rank(ascending=False)
                order_b = both[b].rank(ascending=False)
                moved = (order_b - order_a).abs()
                swapped = [str(i) for i in moved[moved >= 2].index]
                if swapped:
                    add("reordering",
                        f"{len(swapped)} changed position by two places or more between "
                        f"{a} and {b}: {', '.join(swapped[:6])}"
                        + (" ..." if len(swapped) > 6 else "") + ".",
                        {"moved": swapped},
                        _chart_args(base_chart, chart="slope", sort="none"),
                        "A slope chart is the shape that shows crossings. A dumbbell "
                        "shows size of change and hides the crossings.")

    # --- against a named comparator ----------------------------------------------
    if benchmark and benchmark in wide.index:
        for col in cols:
            s = wide[col].dropna()
            if benchmark not in s.index or len(s) < 2:
                continue
            ref = float(s[benchmark])
            gaps = (s - ref).drop(index=benchmark).round(decimals)
            if not len(gaps):
                continue
            above = [str(i) for i in gaps[gaps > 0].index]
            far = gaps.abs().idxmax()
            add("vs_benchmark",
                f"{far} is furthest from {benchmark} on {col.lower()}, by "
                f"{abs(float(gaps[far])):g}{_pp(unit)}.",
                {"benchmark": str(benchmark), "benchmark_value": ref,
                 "category": str(far), "value": float(s[far]),
                 "difference": float(gaps[far]), "above_benchmark": above},
                _chart_args(base_chart, chart="barh", sort="desc",
                            highlight=str(far), benchmark=str(benchmark)))

    report = {"schema": comms.SCHEMA, "dataset": meta, "columns": cols,
              "unit": unit_label, "decimals": decimals,
              "table": json.loads(wide.to_json(orient="index")),
              "candidates": out}
    return report


def summarise(report: dict) -> str:
    lines = [f"{len(report['candidates'])} candidate findings from "
             f"{report['dataset']['rows_after_filters']:,} rows "
             f"(sheet {report['dataset']['sheet']!r})", ""]
    for c in report["candidates"]:
        lines.append(f"[{c['id']}] {c['kind']}")
        lines.append(f"    {c['statement']}")
        if c.get("note"):
            lines.append(f"    note: {c['note']}")
        lines.append(f"    figure: {c['chart'].get('chart')}")
        lines.append("")
    lines.append("None of these is the story. They are the comparisons the table")
    lines.append("supports, with the arithmetic already checked.")
    return "\n".join(lines) + "\n"


def write(report: dict, out_path) -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str),
                 encoding="utf-8")
    return p
