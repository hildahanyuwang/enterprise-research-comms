"""Reading, diagnosing, filtering and aggregating a survey workbook.

This module decides nothing on its own. Where a choice changes the number - which
weight, what a negative code means, which rows are comparable - it stops and asks,
because a chart cannot show that the question was never asked.

It produces a table and a comparison. Rendering happens elsewhere, from the findings
file, so no renderer can quietly disagree with the analysis.
"""

from __future__ import annotations

import re
import sys

import pandas as pd
from pathlib import Path

MISSING_CODE_SUSPECTS = {-1, -4, -7, -8, -9, -66, -77, -88, -99, -999, -9999}


def to_number(series):
    """Coerce a column that may carry per cent signs, thousands commas or padding.

    Spreadsheets store "41%" as text. Dropping those rows silently would be worse than
    reading them, and reading them is unambiguous: the per cent sign is the unit, which
    the chart states separately.
    """
    import pandas as pd
    out = pd.to_numeric(series, errors="coerce")
    if out.notna().all():
        return out
    text = series.astype(str).str.strip()
    text = text.str.replace(",", "", regex=False).str.rstrip("%").str.strip()
    return out.fillna(pd.to_numeric(text, errors="coerce"))
FILTER_OPS = ["!=", ">=", "<=", "=", ">", "<"]


# --- Reading and diagnosis --------------------------------------------------------

def read_any(path: Path, sheet: str | None, header_row: int = 1):
    """Return (dataframe, resolved_sheet_name, all_sheet_names).

    header_row is 1-based and counts rows in the sheet as you see them in Excel. Real
    workbooks often carry a title and a note above the column names.
    """
    skip = max(0, int(header_row) - 1)
    if path.suffix.lower() in {".csv", ".txt"}:
        return pd.read_csv(path, skiprows=skip), None, []
    if path.suffix.lower() == ".xls":
        sys.exit("ERROR: .xls is the legacy format. Save it as .xlsx in Excel, "
                 "or run: pip install xlrd")
    book = pd.ExcelFile(path)
    names = book.sheet_names
    if sheet is None:
        chosen = names[0]
    elif sheet.isdigit():
        chosen = names[int(sheet)]
    elif sheet in names:
        chosen = sheet
    else:
        sys.exit(f"ERROR: no sheet named {sheet!r}. Sheets are: {names}")
    return pd.read_excel(book, sheet_name=chosen, skiprows=skip), chosen, names


def sheet_warnings(df: pd.DataFrame) -> list[str]:
    warn = []
    if df.duplicated().sum():
        warn.append(f"{df.duplicated().sum()} fully duplicated row(s) - investigate, "
                    f"do not delete on sight")
    for col in df.columns:
        s = pd.to_numeric(df[col], errors="coerce").dropna()
        if s.empty:
            continue
        hits = sorted({int(v) for v in s.unique() if v in MISSING_CODE_SUSPECTS})
        if hits:
            warn.append(f"{col!r} contains {hits} - these are probably missing or refused "
                        f"codes, not values. Pass them to --missing so they are excluded "
                        f"rather than averaged")
        elif s.min() < 0:
            warn.append(f"{col!r} has negative values (min {s.min():g}) - confirm they are "
                        f"real before plotting")
    for col in df.columns:
        if re.search(r"year", str(col), re.I):
            yrs = sorted(str(v) for v in df[col].dropna().unique())
            if len(yrs) > 1:
                warn.append(f"{col!r} mixes {yrs} - different survey years are not a "
                            f"like-for-like comparison; filter to one, or label it in the chart")
    keys = [c for c in df.columns if df[c].dtype == object and 0 < df[c].nunique() <= 25]
    if len(keys) >= 2 and df.duplicated(subset=keys).sum():
        warn.append(f"rows repeat the same combination of {keys} - this sheet is long "
                    f"format; filter to one row per category, or use --series, before charting")
    return warn


def header_hint(df) -> int | None:
    """Where the column names probably are, when they are not on the first row.

    Looks for the first row whose cells are mostly short text and which is followed by
    rows that are mostly filled. It suggests; it never silently re-reads the file.
    """
    import pandas as pd
    unnamed = sum(1 for c in df.columns if str(c).startswith("Unnamed"))
    if unnamed < max(1, len(df.columns) // 2):
        return None
    for i in range(min(8, len(df) - 1)):
        row = df.iloc[i]
        filled = row.notna().sum()
        texty = sum(1 for v in row if isinstance(v, str) and 0 < len(v) <= 40)
        below = df.iloc[i + 1:i + 4].notna().sum().sum()
        if filled == len(df.columns) and texty >= max(2, len(df.columns) - 1) and below:
            return i + 2          # 1-based, and the header is the row after the skip
    return None


def inspect(path: Path, sheet_arg: str | None, out: Path, header_row: int = 1):
    skip = max(0, int(header_row) - 1)
    if path.suffix.lower() in {".csv", ".txt"}:
        sheets = {"(csv)": pd.read_csv(path, skiprows=skip)}
    else:
        book = pd.ExcelFile(path)
        wanted = book.sheet_names if sheet_arg is None else [read_any(path, sheet_arg)[1]]
        sheets = {s: pd.read_excel(book, sheet_name=s, skiprows=skip) for s in wanted}
        print(f"Workbook {path.name}: {len(book.sheet_names)} sheet(s) - {book.sheet_names}\n")

    out.mkdir(parents=True, exist_ok=True)
    for name, df in sheets.items():
        print("=" * 78)
        print(f"SHEET {name!r} - {len(df)} rows x {len(df.columns)} columns")
        print("=" * 78)
        rows = []
        for col in df.columns:
            nn = df[col].dropna()
            rows.append({"column": col, "dtype": str(df[col].dtype),
                         "missing": int(df[col].isna().sum()),
                         "unique": int(df[col].nunique(dropna=True)),
                         "example": "" if nn.empty else str(nn.iloc[0])[:30]})
        prof = pd.DataFrame(rows)
        print(prof.to_string(index=False))
        print("\nFirst rows:")
        print(df.head(6).to_string(index=False))
        print("\nDistinct values (columns with 25 or fewer) - write your filters from these:")
        for col in df.columns:
            u = df[col].dropna().unique()
            if 0 < len(u) <= 25:
                print(f"  {col}: " + ", ".join(str(v) for v in u))
        warn = sheet_warnings(df)
        hint = header_hint(df)
        if hint:
            warn.insert(0, f"the column names look like they are on row {hint}, not "
                           f"row 1. Re-read with --header-row {hint}")
        if warn:
            print("\nCHECK BEFORE YOU PLOT:")
            for w in warn:
                print(f"  ! {w}")
        print()
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", str(name))
        prof.to_csv(out / f"profile_{safe}.csv", index=False, encoding="utf-8-sig")
    print(f"Profiles written to {out}")


# --- Filtering --------------------------------------------------------------------

def apply_filters(df: pd.DataFrame, specs: list[str], log: list[str]) -> pd.DataFrame:
    for spec in specs:
        op = next((o for o in FILTER_OPS if o in spec), None)
        if op is None:
            sys.exit(f"ERROR: --filter {spec!r} needs one of = != >= <= > <")
        col, raw = (s.strip() for s in spec.split(op, 1))
        if col not in df.columns:
            sys.exit(f"ERROR: --filter column {col!r} not in sheet. Columns: {list(df.columns)}")
        before = len(df)
        series = df[col]
        if op in {">=", "<=", ">", "<"}:
            num = pd.to_numeric(series, errors="coerce")
            val = float(raw)
            mask = {">=": num >= val, "<=": num <= val, ">": num > val, "<": num < val}[op]
        else:
            wanted = [w.strip() for w in raw.split("|")]
            mask = series.astype(str).str.strip().isin(wanted)
            if not mask.any():          # 2025 stored as 2025.0, or as a number
                num = pd.to_numeric(series, errors="coerce")
                try:
                    mask = num.isin([float(w) for w in wanted])
                except ValueError:
                    pass
            if op == "!=":
                mask = ~mask
        df = df[mask.fillna(False)]
        log.append(f"filter {col} {op} {raw}: {before} -> {len(df)} rows")
        if df.empty:
            sys.exit(f"ERROR: filter {spec!r} left no rows. Run the tool without --value "
                     f"to list the distinct values of {col!r}.")
    return df


# --- Building the table -----------------------------------------------------------

def build_table(df, args, log, excluded, stats):
    """Return (wide value table indexed by category, matching table of n)."""
    cat = args.category
    if cat not in df.columns:
        sys.exit(f"ERROR: --category {cat!r} not in sheet. Columns: {list(df.columns)}")
    value_cols = [v.strip() for v in args.value.split(",")]
    for v in value_cols:
        if v not in df.columns:
            sys.exit(f"ERROR: --value {v!r} not in sheet. Columns: {list(df.columns)}")
    if len(value_cols) > 1 and args.series:
        sys.exit("ERROR: use either several comma-separated --value columns (wide sheet) "
                 "or --series (long sheet), not both.")
    if args.series and args.series not in df.columns:
        sys.exit(f"ERROR: --series {args.series!r} not in sheet. Columns: {list(df.columns)}")

    if len(value_cols) > 1:
        tidy = df.melt(id_vars=[cat], value_vars=value_cols,
                       var_name="__series", value_name="__value")
        log.append(f"wide sheet melted: {len(value_cols)} value columns -> series")
    else:
        tidy = pd.DataFrame({
            cat: df[cat].values,
            "__series": df[args.series].astype(str).values if args.series else args.value,
            "__value": df[value_cols[0]].values,
        }, index=df.index)

    if args.mode == "micro":
        if not args.weight:
            sys.exit("ERROR: --mode micro needs --weight COLUMN. Pick the weight the survey "
                     "documentation specifies for this estimate; the tool will not guess one.")
        if args.weight not in df.columns:
            sys.exit(f"ERROR: --weight {args.weight!r} not in sheet.")
        tidy["__w"] = pd.to_numeric(df[args.weight], errors="coerce").values

    tidy["__value"] = to_number(tidy["__value"])

    # Stop rather than average a code. -9 / -99 and friends are answers like "don't know"
    # or "refused"; silently treating them as numbers is the quietest way to be wrong.
    present = sorted({int(v) for v in tidy["__value"].dropna().unique()
                      if v in MISSING_CODE_SUSPECTS and v not in set(args.missing)})
    if present and not args.keep_codes:
        sys.exit(f"ERROR: {args.value!r} contains {present}. These look like missing or "
                 f"refused codes, and averaging them would corrupt every estimate.\n"
                 f"  Check the questionnaire or codebook, then either\n"
                 f"    --missing {' '.join(str(v) for v in present)}   (exclude them), or\n"
                 f"    --keep-codes                     (you have confirmed they are real values)")

    def note_excluded(mask, reason):
        if not mask.any():
            return
        for (c, s), k in tidy[mask].groupby([cat, "__series"], sort=False).size().items():
            if args.mode == "micro":
                excluded.append(f"{c} / {s}: {k} record(s) excluded, {reason}")
            else:
                excluded.append(f"{c} / {s}: {reason}")

    blank = tidy["__value"].isna()
    note_excluded(blank, "no value reported, excluded (a blank is not a zero)")

    coded = pd.Series(False, index=tidy.index)
    if args.missing:
        coded = tidy["__value"].isin(args.missing).fillna(False)
        note_excluded(coded, f"missing or refused code in {list(args.missing)}")
        log.append(f"codes {args.missing} excluded as missing")

    if args.scale != 1.0:
        tidy["__value"] = tidy["__value"] * args.scale
        log.append(f"values multiplied by {args.scale:g}")

    stats['records_excluded'] = int((blank | coded).sum())
    stats['records_read'] = int(len(tidy))
    tidy = tidy[~(blank | coded)]
    if tidy.empty:
        sys.exit("ERROR: nothing left to plot once missing values are removed.")

    if args.mode == "micro":
        tidy = tidy[tidy["__w"].gt(0) & tidy["__w"].notna()]
        if tidy.empty:
            sys.exit("ERROR: no rows left with a positive weight.")
        tidy["__wv"] = tidy["__value"] * tidy["__w"]
        g = tidy.groupby([cat, "__series"], sort=False)
        est = (g["__wv"].sum() / g["__w"].sum()).rename("value").reset_index()
        est = est.merge(g.size().rename("n").reset_index(), on=[cat, "__series"])
        log.append("weighted estimate = sum(weight x value) / sum(weight); "
                   "n is the unweighted observation count")
        small = est[est["n"] < args.min_n]
        for _, r in small.iterrows():
            excluded.append(f"NOTE {r[cat]} / {r['__series']}: only {int(r['n'])} observations "
                            f"(below --min-n {args.min_n}); report with caution or suppress")
    else:
        dup = tidy.duplicated(subset=[cat, "__series"], keep=False)
        if dup.any():
            offenders = tidy[dup]
            varying = [c for c in df.columns
                       if c != cat and c != args.series and c not in value_cols
                       and df.loc[offenders.index, c].nunique() > 1]
            hint = ""
            for c in varying[:3]:
                vals = ", ".join(str(v) for v in df.loc[offenders.index, c].unique()[:8])
                hint += f'\n    --filter "{c}=..."   (values seen: {vals})'
            sys.exit(
                "ERROR: more than one row per category in aggregate mode. Charting now would "
                "silently average or drop values.\n"
                f"  Columns that still vary: {varying or '(none found - check for repeated rows)'}"
                f"{hint}\n"
                "  Or use --series COLUMN to draw them as separate series, or "
                "--mode micro --weight COL to aggregate records with a named weight.\n"
                f"  Example offending rows:\n"
                f"{offenders[[cat, '__series', '__value']].head(8).to_string(index=False)}")
        est = tidy.rename(columns={"__value": "value"})[[cat, "__series", "value"]]
        est["n"] = pd.NA
        log.append("aggregate mode: published values used as supplied, not reweighted")

    order = list(dict.fromkeys(tidy["__series"]))
    wide = est.pivot(index=cat, columns="__series", values="value").reindex(columns=order)
    n_table = est.pivot(index=cat, columns="__series", values="n").reindex(
        index=wide.index, columns=order)

    if args.sort in {"desc", "asc"}:
        wide = wide.sort_values(wide.columns[0], ascending=args.sort == "asc")
    elif args.sort == "category":
        wide = wide.sort_index()
    return wide, n_table.reindex(wide.index)


def comparison_table(wide, args):
    """Differences against a benchmark category, in the unit's own terms."""
    first = wide.columns[0]
    col = wide[first].astype(float)
    lookup = {str(i): i for i in wide.index}
    bench_key = lookup.get(str(args.benchmark)) if args.benchmark else col.idxmax()
    if bench_key is None:
        sys.exit(f"ERROR: --benchmark {args.benchmark!r} is not one of the categories: "
                 f"{[str(i) for i in wide.index]}")
    bench = str(bench_key)
    base = col.loc[bench_key]
    diff_name = "diff_pp" if args.unit.strip() == "%" else "difference"
    out = pd.DataFrame({
        first: col.round(args.decimals + 2),
        diff_name: (col - base).round(args.decimals + 2),
        "relative_change_pct": ((col - base) / base * 100).round(1) if base else pd.NA,
    })
    return out, bench, diff_name
