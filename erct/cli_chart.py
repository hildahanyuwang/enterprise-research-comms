"""Command line: diagnose a workbook, then chart one comparable slice of it.

    python -m erct.cli_chart DATA.xlsx
    python -m erct.cli_chart DATA.xlsx --sheet Indicators \
        --filter "Indicator=Firms with bank loans" --filter "Survey year=2025" \
        --category Economy --value Value --unit "%" --out out/loans

Writes findings.json, calculations.csv, chart.png and chart.svg. findings.json is the
only file the publishing steps read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import analyze
from .charts import static
from .contract import SCHEMA, source_digest

CHART_CHOICES = sorted(static.RENDERERS)


def build_parser():
    p = argparse.ArgumentParser(prog="erct-chart",
                                description="Diagnose a workbook, then chart one slice.")
    p.add_argument("file", help="xlsx or csv")
    p.add_argument("--sheet", help="sheet name or index; default is the first sheet")
    p.add_argument("--header-row", type=int, default=1, dest="header_row",
                   help="1-based row holding the column names, for sheets with a "
                        "title above the table")
    p.add_argument("--filter", action="append", default=[], metavar="COL=VALUE",
                   help='repeatable; supports = != >= <= > < and "COL=A|B"')
    p.add_argument("--category", "--group", dest="category",
                   help="column for the bars or x axis, e.g. Economy")
    p.add_argument("--value", help="numeric column; several comma-separated for a wide sheet")
    p.add_argument("--series", help="column that splits a long sheet into series")
    p.add_argument("--mode", choices=["aggregate", "micro"], default="aggregate")
    p.add_argument("--weight", help="weight column, required for --mode micro")
    p.add_argument("--min-n", type=int, default=30, dest="min_n")
    p.add_argument("--missing", nargs="*", type=float, default=[])
    p.add_argument("--keep-codes", action="store_true", dest="keep_codes")
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--benchmark")
    p.add_argument("--chart", choices=CHART_CHOICES, default="barh")
    p.add_argument("--sort", choices=["desc", "asc", "category", "none"], default="desc")
    p.add_argument("--labels", choices=["auto", "all", "none"], default="auto")
    p.add_argument("--highlight")
    p.add_argument("--derivation", metavar="FILE",
                   help="a record of how the plotted counts were derived, carried into "
                        "findings.json so a claim can show its own arithmetic")
    p.add_argument("--total", type=float, default=None,
                   help="shared denominator, drawn as a track behind each bar")
    p.add_argument("--series-label", action="append", default=[],
                   dest="series_label", metavar="COLUMN=LABEL",
                   help="repeatable; what the legend should call a value column")
    p.add_argument("--reference", default="", metavar="LABEL",
                   help="label for a comparison value drawn behind each row, e.g. a "
                        "regional average; used by dumbbell and dot")
    p.add_argument("--reference-value", action="append", default=[],
                   dest="reference_value", metavar="CATEGORY=VALUE",
                   help="repeatable; the comparison value for one category")
    p.add_argument("--unit", default="")
    p.add_argument("--decimals", type=int, default=1)
    p.add_argument("--title", default="")
    p.add_argument("--subtitle", default="")
    p.add_argument("--source", default="")
    p.add_argument("--access-date", default="", dest="access_date")
    p.add_argument("--note", action="append", default=[])
    p.add_argument("--finding", action="append", default=[])
    p.add_argument("--limitation", action="append", default=[])
    p.add_argument("--id")
    p.add_argument("--width", type=float, default=7.5)
    p.add_argument("--height", type=float, default=4.2)
    p.add_argument("--dpi", type=int, default=300)
    p.add_argument("--out", default="out")
    return p


def _command_line():
    """The command as someone would retype it, with paths relative to where they ran it.

    The absolute path of a module on one machine is not provenance, and a findings file
    is meant to be shared.
    """
    entry = {"__main__": "erct", "cli_chart": "erct chart",
             "cli_report": "erct report"}.get(Path(sys.argv[0]).stem, "erct")
    parts = [entry]
    for raw in sys.argv[1:]:
        try:
            rel = Path(raw).resolve().relative_to(Path.cwd())
            parts.append(rel.as_posix() if Path(raw).exists() else raw)
        except (ValueError, OSError):
            parts.append(raw)
    return " ".join(parts)


def main(argv=None):
    args = build_parser().parse_args(argv)
    path = Path(args.file)
    if not path.exists():
        sys.exit(f"ERROR: {path} not found")
    out = Path(args.out)

    if not args.value:
        analyze.inspect(path, args.sheet, out, args.header_row)
        print("\nNext: pick one indicator, one survey year and one population, then rerun "
              "with --category --value and a --filter for every column that still varies.")
        return 0
    if not args.category:
        sys.exit("ERROR: --category is required once --value is given.")

    log, excluded = [], []
    df, sheet_name, all_sheets = analyze.read_any(path, args.sheet, args.header_row)
    log.append(f"read {path.name}" + (f", sheet {sheet_name!r}" if sheet_name else ""))
    log.append(f"rows read: {len(df)}")
    for w in analyze.sheet_warnings(df):
        log.append(f"diagnostic: {w}")

    before = set(df[args.category].dropna().astype(str)) if args.category in df.columns else set()
    df = analyze.apply_filters(df, args.filter, log)
    if args.category in df.columns:
        lost = sorted(before - set(df[args.category].dropna().astype(str)))
        # A sheet with a title and footnotes puts whole sentences in the category
        # column. Those are not categories, and naming them in a figure's footnote is
        # noise. They stay in the log so the count is still on the record.
        real = [c for c in lost if len(c) <= 40 and not c.rstrip().endswith(".")]
        prose = [c for c in lost if c not in real]
        for c in real:
            excluded.append(f"{c}: removed by the filters, so it is not in this chart - "
                            f"say so if the text implies full coverage")
        if prose:
            log.append(f"{len(prose)} non-data row(s) ignored in the category column, "
                       f"such as {prose[0][:60]!r}")

    stats = {}
    wide, n_table = analyze.build_table(df, args, log, excluded, stats)
    if args.series_label:
        renames = {}
        for item in args.series_label:
            if "=" not in item:
                sys.exit(f"ERROR: --series-label needs COLUMN=LABEL, got {item!r}")
            col, label = item.split("=", 1)
            renames[col.strip()] = label.strip()
        unknown = sorted(set(renames) - {str(c) for c in wide.columns})
        if unknown:
            sys.exit(f"ERROR: --series-label names {', '.join(unknown)}, which is not "
                     f"a column in this chart. Present: "
                     f"{', '.join(str(c) for c in wide.columns)}")
        wide.columns = [renames.get(str(c), c) for c in wide.columns]
        log.append(f"series relabelled: {renames}")

    comp, bench, diff_name = analyze.comparison_table(wide, args)

    def names_of(items, whole_cell=False):
        seen = []
        for e in items:
            label = e.split(":")[0]
            name = label.replace(" / ", ", ") if whole_cell else label.split(" / ")[0]
            if name not in seen:
                seen.append(name)
        return "; ".join(seen[:5]) + ("" if len(seen) <= 5 else f" and {len(seen) - 5} more")

    # A figure is numbered by the piece that places it, and the same figure goes into
    # a story, a card and a slide deck that number nothing. A caption written against
    # one of those numbers is wrong in all the other places the figure appears, so it
    # belongs in the body text, where `[fig:id]` resolves to the right number.
    for field, text in [("--title", args.title), ("--subtitle", args.subtitle),
                        *[("--note", n) for n in args.note]]:
        if text and ("[fig:" in text or re.search(r"\bFigure\s+\d", str(text))):
            sys.exit(f"ERROR: {field} refers to a figure by number: {text!r}\n"
                     f"       A figure's caption travels with it to products that do "
                     f"not number figures.\n"
                     f"       Put the cross-reference in the body text as [fig:id].")

    footer = []
    if args.source:
        footer.append(f"Source: {args.source}"
                      + (f" (accessed {args.access_date})" if args.access_date else ""))
    footer.extend(args.note)
    filtered = [e for e in excluded if "removed by the filters" in e]
    small_n = [e[5:] for e in excluded if e.startswith("NOTE ")]
    no_data = [e for e in excluded if e not in filtered and not e.startswith("NOTE ")]
    if no_data and args.mode == "micro":
        footer.append(f"{stats['records_excluded']} of {stats['records_read']} records "
                      f"excluded as missing or refused; a blank is not a zero.")
    elif no_data:
        multi = len(wide.columns) > 1
        footer.append(f"No data reported for {names_of(no_data, multi)}. "
                      f"A blank is not a zero.")
    if small_n:
        footer.append(f"Fewer than {args.min_n} observations: {names_of(small_n, True)}. "
                      f"Interpret with caution.")
    if filtered:
        covered = " ".join(args.note)
        unnamed = [e for e in filtered if e.split(":")[0] not in covered]
        # A caption that already says which group the figure covers has told the reader
        # it is a subset. Adding "412 other categories in the data are not in it" after
        # "these seventeen G20 economies" says nothing further, and says it in the
        # vocabulary of a dataframe rather than of a caption.
        caption = " ".join(filter(None, [args.title, args.subtitle])).lower()
        scope_tokens = []
        for expr in (args.filter or []):
            for part in re.split(r"[=!<>~]+", expr, maxsplit=1):
                # "iso3=ARG|TUR" is two economies, and a caption that names them has
                # named the scope as surely as one that repeats the filter.
                for token in part.split("|"):
                    token = token.strip().lower()
                    if len(token) > 2:
                        scope_tokens.append(token)
        scope_named = any(tok in caption for tok in scope_tokens)
        if unnamed and not scope_named:
            left_out = len({e.split(":")[0] for e in unnamed})
            # Naming five of a hundred tells a reader nothing and reads as an error.
            # The count is the honest form of the same statement.
            footer.append(
                f"Not covered by this selection: {names_of(unnamed)}."
                if left_out <= 5 else
                f"This figure shows a selection. {left_out} other categories in the "
                f"data are not in it.")
    if args.mode == "micro":
        footer.append("Weighted estimates. Descriptive only: no significance testing.")

    derivation = None
    if args.derivation:
        dpath = Path(args.derivation)
        if not dpath.exists():
            sys.exit(f"ERROR: --derivation {dpath} not found")
        derivation = json.loads(dpath.read_text(encoding="utf-8"))
        # Counts are true of one version of a file. If the economy-level snapshot has
        # been edited since they were computed, every count in the piece is stale, and
        # the piece builds exactly as it did before unless something checks.
        digest = derivation.get("source_sha256")
        named = derivation.get("source_file")
        if digest and named:
            src = dpath.parent / named
            if not src.exists():
                sys.exit(f"ERROR: {dpath.name} was computed from {named}, which is "
                         f"not beside it at {src}")
            now = source_digest(src)
            if now != digest:
                sys.exit(
                    f"ERROR: {named} has changed since the counts in {dpath.name} "
                    f"were computed\n"
                    f"       recorded {digest[:16]}, file is now {now[:16]}\n"
                    f"       Recompute the counts before publishing them.")

    chart_id = args.id or re.sub(r"[^A-Za-z0-9_-]", "_", out.name) or "chart"
    rows = []
    for cat in wide.index:
        row = {"category": str(cat),
               "values": {s: (None if pd.isna(wide.loc[cat, s])
                              else round(float(wide.loc[cat, s]), 6))
                          for s in wide.columns}}
        if args.mode == "micro":
            row["n"] = {s: (None if pd.isna(n_table.loc[cat, s])
                            else int(n_table.loc[cat, s])) for s in n_table.columns}
        rows.append(row)

    reference = None
    if args.reference_value:
        ref_vals = {}
        for item in args.reference_value:
            if "=" not in item:
                raise SystemExit(f"--reference-value needs CATEGORY=VALUE, got {item!r}")
            cat, raw = item.split("=", 1)
            try:
                ref_vals[cat.strip()] = float(raw)
            except ValueError:
                raise SystemExit(f"--reference-value {item!r}: {raw!r} is not a number")
        unknown = sorted(set(ref_vals) - {str(c) for c in wide.index})
        if unknown:
            raise SystemExit(
                f"--reference-value names categories that are not in the chart: "
                f"{', '.join(unknown)}. Present: {', '.join(str(c) for c in wide.index)}")
        reference = {"label": args.reference or "Comparison", "values": ref_vals}
    elif args.reference:
        raise SystemExit("--reference was given without any --reference-value")

    chart = {
        "id": chart_id, "type": args.chart, "title": args.title or args.value,
        "subtitle": args.subtitle, "unit": args.unit, "decimals": args.decimals,
        "category_label": args.category, "series": [str(c) for c in wide.columns],
        "highlight": args.highlight, "labels": args.labels, "height": args.height,
        "total": args.total,
        "rows": rows, "footer": footer, "reference": reference,
        "derivation": derivation,
        "png": "chart.png", "svg": "chart.svg", "csv": "calculations.csv",
    }

    png, svg = static.render(chart, out, width=args.width, dpi=args.dpi)

    calc = wide.copy()
    calc.index.name = args.category
    if args.mode == "micro":
        for c in n_table.columns:
            calc[f"n ({c})"] = n_table[c]
    calc = calc.join(comp.drop(columns=[wide.columns[0]]))
    calc.to_csv(out / "calculations.csv", encoding="utf-8-sig")

    limitations = [
        "Estimates are descriptive. No standard errors, confidence intervals or "
        "significance tests are reported.",
        "Missing values are excluded, not treated as zero.",
    ] + args.limitation
    limitations.append(
        "Published aggregates are used as supplied and are not reweighted."
        if args.mode == "aggregate" else
        f"Weighted with the column {args.weight!r}, chosen by the analyst from the "
        f"survey documentation.")

    findings = {
        "schema": SCHEMA,
        "generated": datetime.now().isoformat(timespec="seconds"),
        "command": _command_line(),
        "dataset": {"file": path.name, "sheet": sheet_name,
                    "header_row": args.header_row, "all_sheets": all_sheets,
                    "filters": args.filter, "rows_after_filters": int(len(df)),
                    "source": args.source, "access_date": args.access_date},
        "analysis": {"mode": args.mode, "category": args.category, "value": args.value,
                     "series": args.series, "weight": args.weight,
                     "missing_codes": args.missing, "scale": args.scale,
                     "unit": args.unit, "decimals": args.decimals,
                     "benchmark": str(bench), "difference_measure": diff_name},
        "charts": [chart],
        "comparison": {
            "benchmark": str(bench), "measure": diff_name,
            "rows": [{"category": str(i),
                      "value": None if pd.isna(r[wide.columns[0]]) else float(r[wide.columns[0]]),
                      diff_name: None if pd.isna(r[diff_name]) else float(r[diff_name]),
                      "relative_change_pct": None if pd.isna(r["relative_change_pct"])
                      else float(r["relative_change_pct"])}
                     for i, r in comp.iterrows()]},
        "findings": [{"id": f"{chart_id}-f{i + 1}", "statement": s, "chart": chart_id,
                      "verified_by": "analyst"} for i, s in enumerate(args.finding)],
        "provenance": log,
        "excluded": excluded,
        "notes": args.note,
        "limitations": limitations,
    }
    (out / "findings.json").write_text(
        json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8")

    print(wide.round(args.decimals + 1).to_string())
    print(f"\nComparison against {bench!r} ({diff_name}):")
    print(comp.to_string())
    if excluded:
        print("\nExcluded or flagged:")
        for e in excluded:
            print(f"  - {e}")
    print(f"\nWritten to {out}: findings.json, calculations.csv, {png.name}, {svg.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
