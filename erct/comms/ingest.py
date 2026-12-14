"""Read a folder of research material and report what is actually in it.

The point of this step is to replace guessing. Before anything is charted, someone has
to know that the workbook's header is on row 4, that the value column arrives as text
because of a percent sign, that the PDF is a 40-page methodology annex rather than the
report, and that two files hold the same indicator for different years.

Nothing here interprets. It reports structure, and it reports the problems that will
break the next step if they go unnoticed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .. import comms
from ..analyze import header_hint, sheet_warnings, to_number

TABULAR = {".xlsx", ".xlsm", ".xls", ".csv", ".tsv"}
DOCUMENT = {".pdf", ".docx", ".md", ".markdown", ".txt", ".rst"}
DATA = {".json", ".geojson"}
SKIP_DIRS = {"out", "publication", "__pycache__", ".git", "node_modules", ".venv"}
URL = re.compile(r"https?://[^\s<>\")\]]+")

# A column holding 30 distinct strings out of 32 rows is an identifier, not a grouping.
# The threshold is a heuristic and is reported, never applied silently.
CATEGORY_MAX_UNIQUE = 60
YEARISH = re.compile(r"^(19|20)\d{2}(\.0)?$")


def _year_columns(columns):
    return [str(c) for c in columns if YEARISH.match(str(c).strip())]


def _role_guess(df):
    """Which columns could be the category, the value and the series.

    Offered as candidates with the evidence for each, not as a decision. A workbook
    that breaks the guess is common; a workbook that breaks it silently is the problem.
    """
    cats, values, series = [], [], []
    n = len(df)
    for col in df.columns:
        s = df[col]
        name = str(col)
        numeric = to_number(s)
        share_numeric = float(numeric.notna().mean()) if n else 0.0
        uniques = int(s.nunique(dropna=True))
        if share_numeric >= 0.8 and uniques > 2:
            values.append({"column": name, "numeric_share": round(share_numeric, 3),
                           "min": None if numeric.isna().all() else float(numeric.min()),
                           "max": None if numeric.isna().all() else float(numeric.max())})
        elif uniques and uniques <= CATEGORY_MAX_UNIQUE:
            entry = {"column": name, "distinct": uniques,
                     "examples": [str(x) for x in s.dropna().unique()[:4]]}
            (series if uniques <= 12 else cats).append(entry)
            if uniques <= 12:
                cats.append(entry)
    return {"category_candidates": cats, "value_candidates": values,
            "series_candidates": series}


def _read_table(path: Path, sheet=None, header_row=1):
    if path.suffix.lower() in {".csv", ".tsv"}:
        sep = "\t" if path.suffix.lower() == ".tsv" else ","
        return pd.read_csv(path, sep=sep, header=header_row - 1)
    return pd.read_excel(path, sheet_name=sheet, header=header_row - 1)


def _tabular(path: Path):
    out = {"kind": "table", "sheets": []}
    if path.suffix.lower() in {".csv", ".tsv"}:
        names = [None]
    else:
        try:
            names = pd.ExcelFile(path).sheet_names
        except Exception as e:                                   # noqa: BLE001
            return {"kind": "table", "error": f"{type(e).__name__}: {e}", "sheets": []}
    for name in names:
        try:
            df = _read_table(path, sheet=name)
        except Exception as e:                                   # noqa: BLE001
            out["sheets"].append({"sheet": name, "error": f"{type(e).__name__}: {e}"})
            continue
        hint = header_hint(df)
        entry = {
            "sheet": name if name is not None else path.stem,
            "rows": int(len(df)),
            "columns": [str(c) for c in df.columns],
            "warnings": sheet_warnings(df),
            "year_columns": _year_columns(df.columns),
        }
        if hint:
            entry["header_row_hint"] = hint
            entry["warnings"].append(
                f"the column names look like they are on row {hint}, not row 1; "
                f"pass --header-row {hint}")
        entry.update(_role_guess(df))
        entry["preview"] = json.loads(
            df.head(3).to_json(orient="records", date_format="iso"))
        out["sheets"].append(entry)
    return out


def _pdf(path: Path):
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return {"kind": "document", "format": "pdf",
                "note": "pypdfium2 is not installed, so the PDF was not opened"}
    try:
        doc = pdfium.PdfDocument(path)
        pages = len(doc)
        text = doc[0].get_textpage().get_text_range()[:1200] if pages else ""
        return {"kind": "document", "format": "pdf", "pages": pages,
                "first_page_text": text.strip(),
                "urls": sorted(set(URL.findall(text)))[:10]}
    except Exception as e:                                       # noqa: BLE001
        return {"kind": "document", "format": "pdf",
                "error": f"{type(e).__name__}: {e}"}


def _docx(path: Path):
    try:
        import docx
    except ImportError:
        return {"kind": "document", "format": "docx",
                "note": "python-docx is not installed, so the file was not opened"}
    d = docx.Document(str(path))
    paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    return {"kind": "document", "format": "docx", "paragraphs": len(paras),
            "words": sum(len(p.split()) for p in paras),
            "headings": [p.text.strip() for p in d.paragraphs
                         if p.style.name.startswith("Heading")][:20],
            "opening": " ".join(paras[:2])[:800]}


def _text(path: Path):
    body = path.read_text(encoding="utf-8", errors="replace")
    heads = [ln.strip() for ln in body.splitlines() if ln.startswith("#")][:20]
    return {"kind": "document", "format": path.suffix.lstrip("."),
            "words": len(body.split()), "headings": heads,
            "urls": sorted(set(URL.findall(body)))[:20],
            "opening": body[:800].strip()}


def _json(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return {"kind": "data", "format": "json", "error": f"{type(e).__name__}: {e}"}
    entry = {"kind": "data", "format": "json"}
    if isinstance(data, dict):
        entry["top_level_keys"] = sorted(data)[:30]
        if data.get("schema"):
            entry["schema"] = data["schema"]
    elif isinstance(data, list):
        entry["records"] = len(data)
        if data and isinstance(data[0], dict):
            entry["record_keys"] = sorted(data[0])[:30]
    return entry


def describe(path: Path) -> dict:
    """What one file is, in enough detail to decide what to do with it."""
    suffix = path.suffix.lower()
    if suffix in TABULAR:
        entry = _tabular(path)
    elif suffix == ".pdf":
        entry = _pdf(path)
    elif suffix == ".docx":
        entry = _docx(path)
    elif suffix in DOCUMENT:
        entry = _text(path)
    elif suffix in DATA:
        entry = _json(path)
    else:
        entry = {"kind": "other"}
    entry["path"] = str(path)
    entry["name"] = path.name
    entry["bytes"] = path.stat().st_size
    return entry


def scan(folder, out_path=None) -> dict:
    """Every usable file under `folder`, with its structure and its problems."""
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(f"{folder} is not a folder")
    files = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS or part.startswith(".") for part in p.relative_to(folder).parts[:-1]):
            continue
        if p.suffix.lower() in TABULAR | DOCUMENT | DATA:
            files.append(describe(p))
    report = {"schema": comms.SCHEMA, "folder": str(folder.resolve()),
              "materials": files,
              "tables": sum(1 for f in files if f["kind"] == "table"),
              "documents": sum(1 for f in files if f["kind"] == "document")}
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(report, indent=2, ensure_ascii=False,
                                             default=str), encoding="utf-8")
    return report


def summarise(report: dict) -> str:
    """The scan as something a person reads before deciding anything."""
    lines = [f"{report['folder']}",
             f"{len(report['materials'])} files: {report['tables']} tabular, "
             f"{report['documents']} documents", ""]
    for m in report["materials"]:
        lines.append(f"{m['name']}  ({m['bytes']:,} bytes)")
        if m.get("error"):
            lines.append(f"    could not read: {m['error']}")
        if m["kind"] == "table":
            for s in m.get("sheets", []):
                if s.get("error"):
                    lines.append(f"    sheet {s['sheet']!r}: {s['error']}")
                    continue
                lines.append(f"    sheet {s['sheet']!r}: {s['rows']:,} rows, "
                             f"{len(s['columns'])} columns")
                lines.append(f"      columns: {', '.join(s['columns'][:12])}"
                             + (" ..." if len(s["columns"]) > 12 else ""))
                if s.get("year_columns"):
                    lines.append(f"      year columns: {', '.join(s['year_columns'])}")
                for cand in s.get("value_candidates", [])[:4]:
                    lines.append(f"      numeric: {cand['column']} "
                                 f"({cand['numeric_share']:.0%} parse, "
                                 f"{cand['min']:g} to {cand['max']:g})")
                for cand in s.get("category_candidates", [])[:4]:
                    lines.append(f"      grouping: {cand['column']} "
                                 f"({cand['distinct']} distinct, e.g. "
                                 f"{', '.join(cand['examples'][:3])})")
                for w in s.get("warnings", []):
                    lines.append(f"      ! {w}")
        elif m["kind"] == "document":
            bits = []
            if m.get("pages"):
                bits.append(f"{m['pages']} pages")
            if m.get("words"):
                bits.append(f"{m['words']:,} words")
            lines.append(f"    {m.get('format', '')} {', '.join(bits)}".rstrip())
            for h in m.get("headings", [])[:6]:
                lines.append(f"      {h}")
            if m.get("urls"):
                lines.append(f"      links: {', '.join(m['urls'][:3])}")
        elif m["kind"] == "data":
            keys = m.get("top_level_keys") or m.get("record_keys") or []
            lines.append(f"    json: {', '.join(keys[:10])}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
