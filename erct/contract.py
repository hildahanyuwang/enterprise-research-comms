"""The data contract: what a verified finding is, and how several of them combine.

One rule holds the whole toolkit together. Numbers are computed once, by the analysis
step, and written to a findings file. Every renderer after that point reads the file.
A chart, a table, a social card, an animation frame and a Word document that disagree
are impossible, because only one of them ever did arithmetic.

A findings file carries, for every chart it describes:

    dataset     file, sheet, filters, source, access date, rows surviving each filter
    analysis    mode, category, measure, series, weight, missing codes, scale, unit
    charts[]    the plotted values, the chart type, the labels, the footnotes
    comparison  differences against a named benchmark, in the unit's own terms
    findings[]  statements an analyst has signed off against the table
    excluded[]  what was dropped and why
    limitations what the estimate cannot support

A project file is a manifest: it points at several findings files and keeps their
numbers untouched. Merging never recomputes, rounds, reweights or rewrites a source.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

SCHEMA = "erct-findings/1"
PROJECT_SCHEMA = "erct-project/1"

CHART_TYPES = {
    # P0 - the shapes a survey comparison actually needs
    "barh", "bar", "line", "dumbbell", "dot", "slope", "small_multiples", "heatmap",
    # P1
    "lollipop", "stacked", "stacked100", "scatter",
    # geography
    "choropleth", "symbol_map",
}


def load_findings(path: str | Path) -> dict:
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"{path} is not a {SCHEMA} file")
    for c in data.get("charts", []):
        c["_dir"] = path.parent
    return data


def chart_index(findings_files: list[str | Path]) -> tuple[dict, list[dict]]:
    """Every chart from every file, keyed by id. Duplicate ids are an error, not a merge."""
    charts, loaded = {}, []
    for f in findings_files:
        data = load_findings(f)
        loaded.append(data)
        for c in data["charts"]:
            if c["id"] in charts:
                raise ValueError(
                    f"two findings files both define chart id {c['id']!r}. "
                    f"Rerun one of them with a different --id or --out.")
            c["_source"] = data["dataset"]
            c["_limitations"] = data.get("limitations", [])
            charts[c["id"]] = c
    return charts, loaded


def build_project(findings_files: list[str | Path], title: str, out: Path) -> dict:
    """A manifest over several findings files. Values are referenced, never copied in
    a modified form, so the project file cannot drift from the files it points at."""
    charts, loaded = chart_index(findings_files)
    entries = []
    for data in loaded:
        for c in data["charts"]:
            entries.append({
                "chart_id": c["id"],
                "findings_file": str(Path(c["_dir"]) / "findings.json"),
                "chart_type": c["type"],
                "measure": data["analysis"]["value"],
                "unit": c["unit"],
                "dimension": c["category_label"],
                "series": c["series"],
                "mode": data["analysis"]["mode"],
                "weight": data["analysis"]["weight"],
                "missing_codes": data["analysis"]["missing_codes"],
                "benchmark": data["analysis"].get("benchmark"),
                "survey_years": survey_years(data),
                "source": data["dataset"].get("source", ""),
                "access_date": data["dataset"].get("access_date", ""),
                "dataset_file": data["dataset"]["file"],
                "filters": data["dataset"]["filters"],
                "excluded": data.get("excluded", []),
                "limitations": data.get("limitations", []),
                "statements": [f["statement"] for f in data.get("findings", [])],
                "provenance": data.get("provenance", []),
            })
    project = {
        "schema": PROJECT_SCHEMA,
        "title": title,
        "generated": datetime.now().isoformat(timespec="seconds"),
        "charts": entries,
        "note": "A manifest. Values live in the findings files listed here and are not "
                "recomputed, rounded or reweighted by this file.",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(project, indent=2, ensure_ascii=False), encoding="utf-8")
    return project


def survey_years(data: dict) -> list[str]:
    """Whatever the filters pinned down about time, stated rather than inferred."""
    years = []
    for f in data["dataset"].get("filters", []):
        if "year" in f.lower():
            years.append(f.split("=", 1)[-1].strip())
    return years


def table_of(chart: dict) -> tuple[list[str], list[list[str]]]:
    """Header and rows exactly as plotted, for an accessible table or a CSV."""
    head = [chart["category_label"]] + chart["series"]
    has_n = bool(chart["rows"]) and "n" in chart["rows"][0]
    if has_n:
        head += [f"n, {s}" for s in chart["series"]]
    body = []
    for r in chart["rows"]:
        cells = [r["category"]]
        for s in chart["series"]:
            v = r["values"].get(s)
            cells.append("no data" if v is None else f"{v:,.{chart['decimals']}f}")
        if has_n:
            cells += ["no data" if r["n"].get(s) is None else f"{r['n'][s]:,}"
                      for s in chart["series"]]
        body.append(cells)
    return head, body


def source_digest(path) -> str:
    """A digest of a data file that survives a checkout.

    Hashing the raw bytes looked right and was not: git hands the same CSV to Windows
    with CRLF and to Linux with LF, so a digest recorded on one machine never matched
    on the other and a correct file looked like a changed one. Line endings are not
    data, so they are normalised before hashing; anything that is data still changes
    the digest.
    """
    raw = Path(path).read_bytes()
    raw = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(raw).hexdigest()


def values_of(chart: dict, series: str | None = None) -> dict[str, float]:
    """Category to value, for the one series asked for. Missing values stay missing."""
    s = series or chart["series"][0]
    return {r["category"]: r["values"].get(s) for r in chart["rows"]
            if r["values"].get(s) is not None}
