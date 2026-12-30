"""Claims that carry their evidence with them.

A sentence in a research article is a claim about a number. Normally the link between
the two lives in the author's head: the reader sees "a 16 percentage point gap" and has
to trust it. Here the link is a record. Wrap a sentence in the brief:

    {{A 16-percentage-point gap separates the two economies.}}

and it becomes a claim with an id, the chart and values behind it, the indicator and its
denominator, the survey year, the calculation, the source, and what the checker made of
it. The publication renders the sentence as something a reader can open.

Two further properties follow from recording it rather than asserting it:

* Only a claim that passed a check is marked verified. A claim the checker could not
  evaluate says so, and goes to a review queue.
* Every claim stores a fingerprint of the values it rests on. Re-run the analysis on
  corrected data and `stale()` names the claims, figures and products that are now out
  of date, instead of leaving old numbers in a finished page.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path

from .contract import values_of
from .editorial import linter
from .editorial import _counts
from .editorial.indicators import load_indicators

CLAIM_PATTERN = linter.CLAIM_MARKS   # one definition, used by both
SCHEMA = "erct-claims/1"

VERIFIED = "verified"
NEEDS_REVIEW = "needs review"
CONTRADICTED = "contradicted"


def evidence_hash(chart: dict) -> str:
    """A fingerprint of exactly the values a chart plots, nothing else."""
    rows = []
    for r in chart["rows"]:
        for s in chart["series"]:
            rows.append(f"{r['category']}|{s}|{r['values'].get(s)}")
    payload = chart["id"] + "::" + ";".join(sorted(rows))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass
class Claim:
    claim_id: str
    text: str
    status: str = NEEDS_REVIEW
    chart_ids: list = field(default_factory=list)
    finding_ids: list = field(default_factory=list)
    indicator: str = ""
    definition: str = ""
    denominator: str = ""
    groups: list = field(default_factory=list)
    survey_years: list = field(default_factory=list)
    unit: str = ""
    values: dict = field(default_factory=dict)
    calculation: str = ""
    source: str = ""
    access_date: str = ""
    coverage: str = ""
    uncertainty: str = ""
    checks: list = field(default_factory=list)
    evidence_hash: str = ""            # the primary figure
    evidence_hashes: dict = field(default_factory=dict)   # every figure cited
    reviewed_by: str = ""
    reviewed_at: str = ""


def extract(body: str):
    """Pull the wrapped sentences out of a brief, in order."""
    claims, n = [], 0
    for m in CLAIM_PATTERN.finditer(body):
        n += 1
        named = [x for x in (m.group(2) or "").split(",") if x]
        claims.append({"id": m.group(1) or f"c{n}", "figures": named,
                       "text": m.group(3).strip(), "span": m.span()})
    return claims


def strip_markers(body: str) -> str:
    return CLAIM_PATTERN.sub(lambda m: m.group(3).strip(), body)


def _survey_years(chart, source_meta):
    years = []
    for f in (source_meta or {}).get("filters", []):
        if "year" in f.lower():
            years.append(f.split("=", 1)[-1].strip())
    text = f"{chart.get('title','')} {chart.get('subtitle','')}"
    years += re.findall(r"\b(19|20)\d{2}\b", text) and re.findall(r"\b(?:19|20)\d{2}\b", text) or []
    return sorted(set(years))


def _coverage(chart):
    label = str(chart.get("category_label") or "group")
    n = len(chart["rows"])
    plural = label if n == 1 else (label[:-1] + "ies" if label.endswith("y")
                                   else label + "s")
    notes = "; ".join(chart.get("footer", [])[1:3])
    return f"{n} {plural.lower()} plotted" + (f"; {notes}" if notes else "")


def _derived_count(chart, text):
    """The counting rule a sentence invokes, written out so a reader can repeat it.

    A figure of counts is not a figure of values: the number in the sentence was not
    read off a bar, it was produced by applying a predicate to an economy-level file.
    Reporting the largest bar minus the smallest, which is what the general case does,
    describes arithmetic nobody performed.
    """
    d = chart.get("derivation") or {}
    rules = d.get("rules") or []
    if not rules:
        return ""
    # Which rules the sentence invokes, read the way the count checker reads them. A
    # sentence that states two counts rests on two rules, and showing one of them is
    # how the evidence panel came to describe a calculation the sentence never made.
    said = [c for c, _ in _counts.stated(text)]
    used = [r for n in said for r in rules if int(r["count"]) == n]
    seen, chosen = set(), []
    for r in used:
        if r["id"] not in seen:
            seen.add(r["id"])
            chosen.append(r)
    if not chosen:
        return ""
    where = (f"counted by this project from {d.get('source_file', 'the source file')}"
             if d.get("computed_here") else "as published")
    lines = []
    for r in chosen:
        cols = ", ".join(r.get("columns", []))
        lines.append(f"{r['count']} of {r['denominator']} satisfy {r['predicate']}"
                     + (f", reading {cols}" if cols else ""))
    parts = ["; ".join(lines) + f" ({where})."]
    if d.get("inclusion"):
        parts.append(d["inclusion"])
    if d.get("excluded_count"):
        parts.append(f"{d['excluded_count']} of {d.get('rows_in_source', '?')} rows in "
                     f"the source file are left out for missing values.")
    return " ".join(parts)


def _calculation(chart, issues, text=""):
    """What arithmetic, if any, the claim rests on, in words the reader can check."""
    counted = _derived_count(chart, text)
    if counted:
        return counted
    for i in issues:
        if i.level == "info" and i.kind == "verified":
            return i.message
    vals = values_of(chart)
    if len(vals) >= 2:
        hi, lo = max(vals, key=vals.get), min(vals, key=vals.get)
        unit = "percentage points" if chart["unit"].strip() == "%" else chart["unit"]
        return (f"{hi} {vals[hi]:g} minus {lo} {vals[lo]:g} = "
                f"{vals[hi] - vals[lo]:g} {unit}".strip())
    return "value read directly from the table"


def build(brief_body: str, charts: dict, findings_files=None, registry=None) -> list[Claim]:
    """One Claim per wrapped sentence, each checked and each carrying its provenance."""
    registry = load_indicators() if registry is None else registry
    out = []
    for raw in extract(brief_body):
        issues = linter.check_text(raw["text"], charts, registry)
        errors = [i for i in issues if i.level == "error"]
        verified = [i for i in issues if i.level == "info"]
        warns = [i for i in issues if i.level == "warn"]
        status = (CONTRADICTED if errors else
                  VERIFIED if verified and not warns else NEEDS_REVIEW)

        # Which figure the sentence is about, decided the same way the checker decides
        # it, so the evidence panel and the verdict never point at different charts.
        ev = linter.Evidence.from_charts(charts)
        scored = sorted(((linter._score(c["words"], raw["text"]), c)
                         for c in linter.columns(ev)), key=lambda t: -t[0])
        used = []
        for score, col in scored:
            cid = col["key"][0]
            if score > 0 and cid not in used:
                used.append(cid)
        for cid, c in charts.items():
            if cid not in used and any(str(r["category"]).lower() in raw["text"].lower()
                                       for r in c["rows"]):
                used.append(cid)
        # An explicit binding wins. Word overlap is a fallback, and it was the reason
        # a claim about 174 economies cited a chart of seventeen.
        if raw.get("figures"):
            unknown = [f for f in raw["figures"] if f not in charts]
            if unknown:
                raise KeyError(
                    f"claim {raw['id']!r} names figure(s) {', '.join(unknown)}, which "
                    f"this publication does not have. It has: {', '.join(charts)}")
            used = list(raw["figures"])
        used = used or list(charts)[:1]
        chart = charts[used[0]]
        meta = chart.get("_source", {})
        ind = registry.get(chart.get("indicator") or "", {})

        out.append(Claim(
            claim_id=raw["id"], text=raw["text"], status=status,
            chart_ids=used,
            finding_ids=[f"{cid}" for cid in used],
            indicator=chart.get("indicator", "") or ind.get("id", ""),
            definition=ind.get("en_paraphrase", "") or chart.get("subtitle", ""),
            denominator=ind.get("denominator", ""),
            groups=[r["category"] for r in chart["rows"]],
            survey_years=_survey_years(chart, meta),
            unit=chart.get("unit", ""),
            values={r["category"]: r["values"] for r in chart["rows"]},
            calculation=_calculation(chart, issues, raw["text"]),
            source=meta.get("source", ""),
            access_date=meta.get("access_date", ""),
            coverage=_coverage(chart),
            uncertainty="No standard errors or confidence intervals are reported, so "
                        "no difference here is a test of significance.",
            checks=[f"{i.level}: {i.kind}: {i.message}" for i in issues],
            evidence_hash=evidence_hash(chart),
            evidence_hashes={cid: evidence_hash(charts[cid]) for cid in used},
        ))
    return out


def save(claims, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema": SCHEMA,
               "generated": datetime.now().isoformat(timespec="seconds"),
               "counts": summarise(claims),
               "claims": [asdict(c) for c in claims]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Claim(**c) for c in data["claims"]]


def summarise(claims):
    counts = {VERIFIED: 0, NEEDS_REVIEW: 0, CONTRADICTED: 0}
    for c in claims:
        counts[c.status] = counts.get(c.status, 0) + 1
    return counts


def stale(claims, charts):
    """Claims whose underlying values have changed since they were checked.

    Each cited figure is compared with its own recorded fingerprint. Comparing every
    figure against a single hash would report a claim as stale simply for citing two
    different charts, which is how this was wrong the first time.
    """
    out = []
    for c in claims:
        recorded = c.evidence_hashes or {cid: c.evidence_hash for cid in c.chart_ids[:1]}
        for cid, was in recorded.items():
            if cid not in charts:
                out.append((c, f"figure {cid} no longer exists"))
                break
            now = evidence_hash(charts[cid])
            if now != was:
                out.append((c, f"figure {cid} changed: {was} -> {now}"))
                break
    return out


def review_queue(claims):
    return [c for c in claims if c.status != VERIFIED]
