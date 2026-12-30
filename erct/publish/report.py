"""Build a publication from verified findings and a written brief.

The brief supplies the words and decides where each figure goes. The findings files
supply every number. This module never computes a value, so the web page, the Word
document and the printed PDF cannot disagree with each other or with the analysis.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from jinja2 import Template

from .. import palette as P
from ..contract import chart_index, table_of
from .. import evidence as ev_mod

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"

PRODUCT = "Enterprise Research Communications Toolkit"
PRODUCT_SUB = "open, independent research communications tooling"
DISCLAIMER = ("Independently produced with the Enterprise Research Communications "
              "Toolkit. Not a World Bank publication and not endorsed by the World "
              "Bank Group.")

STRINGS = {
    "en": {"methods": "Methods and limitations", "related": "Related reading",
           "downloads": "Data and downloads", "figure": "Figure", "table": "Table",
           "data_for": "Data for Figure", "show_table": "Show the table",
           "download_chart": "Download the chart (PNG)", "no_data": "no data",
           "footer_note": "Every figure on this page is generated from one verified "
                          "findings file. No number here was retyped."},
    "es": {"methods": "Metodología y limitaciones", "related": "Lecturas relacionadas",
           "downloads": "Datos y descargas", "figure": "Gráfico", "table": "Cuadro",
           "data_for": "Datos del gráfico", "show_table": "Mostrar el cuadro",
           "download_chart": "Descargar el gráfico (PNG)", "no_data": "sin datos",
           "footer_note": "Todos los gráficos de esta página provienen de un único "
                          "archivo de resultados verificados."},
}

LIST_FIELDS = {"tags"}
LINK_FIELDS = {"related_links"}


# --- Brief --------------------------------------------------------------------------

def parse_brief(path: Path):
    """Front matter of `key: value` lines, then Markdown. Absent fields stay absent."""
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.lstrip().startswith("---"):
        _, fm, body = text.split("---", 2)
        key = None
        for line in fm.splitlines():
            if re.match(r"^\s+\S", line) and key:          # a continuation line
                meta[key] += " " + line.strip()
            elif ":" in line:
                key, v = line.split(":", 1)
                key = key.strip().lower()
                meta[key] = v.strip()
    for f in LIST_FIELDS:
        if meta.get(f):
            meta[f] = [t.strip() for t in meta[f].split(",") if t.strip()]
    for f in LINK_FIELDS:
        if meta.get(f):
            links = []
            for part in meta[f].split(";"):
                if "|" in part:
                    label, url = part.split("|", 1)
                    links.append({"label": label.strip(), "url": url.strip()})
            meta[f] = links
    return meta, body.strip()


def claim_span(text, claim):
    badge = {"verified": "verified", "needs review": "needs review",
             "contradicted": "contradicted"}.get(claim.status, claim.status)
    return (f'<span class="claim claim-{claim.status.replace(" ", "-")}" '
            f'data-claim="{claim.claim_id}" role="button" tabindex="0" '
            f'aria-expanded="false" aria-controls="ev-{claim.claim_id}" '
            f'title="{badge}: open the evidence">{text}</span>')


def inline(s: str, claims=None, counter=None) -> str:
    s = html.escape(s)
    if claims is not None:
        def swap(m):
            counter[0] += 1
            text = m.group(3).strip()
            claim = claims.get(counter[0])
            return claim_span(text, claim) if claim else text
        s = ev_mod.CLAIM_PATTERN.sub(swap, s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", s)
    return s


BLOCK_START = r"^(#{1,3}\s|[-*]\s|\d+[.)]\s|>|\[(figure|table):)"


def markdown_to_html(body, figures, tables, sections, claims=None,
                     panels=None):
    claims_by_order = {i + 1: c for i, c in enumerate(claims or [])}
    counter = [0]
    out, lines, i, list_tag = [], body.splitlines(), 0, None

    def close():
        nonlocal list_tag
        if list_tag:
            out.append(f"</{list_tag}></div>")
            list_tag = None

    def para(content, seen_before):
        panel_html = ""
        if panels:
            for n in range(seen_before + 1, counter[0] + 1):
                c = claims_by_order.get(n)
                if c:
                    panel_html += panels(c)
        out.append(f'<div class="col"><p>{content}</p>{panel_html}</div>')

    while i < len(lines):
        s = lines[i].strip()
        m = re.fullmatch(r"\[(figure|table):([A-Za-z0-9_.-]+)\]", s)
        if m:
            close()
            kind, key = m.groups()
            block = (figures if kind == "figure" else tables).get(key)
            if block is None:
                raise KeyError(f"the brief refers to [{kind}:{key}], which no findings "
                               f"file supplies. Available: {sorted(figures)}")
            out.append(block)
            i += 1
            continue
        if not s:
            close()
            i += 1
            continue
        h = re.match(r"^(#{1,3})\s+(.*)$", s)
        if h:
            close()
            level = max(2, len(h.group(1)))
            title = h.group(2)
            anchor = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48]
            if level == 2:
                sections.append({"id": anchor, "title": title})
            out.append(f'<div class="col"><h{min(level,4)} id="{anchor}">'
                       f'{inline(title, claims_by_order, counter)}'
                       f'</h{min(level,4)}></div>')
            i += 1
            continue
        if s.startswith(">"):
            close()
            out.append(f'<div class="col"><blockquote><p>'
                       f'{inline(s.lstrip("> "), claims_by_order, counter)}'
                       f'</p></blockquote></div>')
            i += 1
            continue
        b = re.match(r"^[-*]\s+(.*)$", s)
        n = re.match(r"^\d+[.)]\s+(.*)$", s)
        if b or n:
            want = "ul" if b else "ol"
            if list_tag != want:
                close()
                out.append(f'<div class="col"><{want}>')
                list_tag = want
            out.append(f"<li>{inline((b or n).group(1), claims_by_order, counter)}</li>")
            i += 1
            continue
        close()
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(BLOCK_START, lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        seen_before = counter[0]
        para(inline(" ".join(buf), claims_by_order, counter), seen_before)
    close()
    return "\n".join(out)


# --- Figures ------------------------------------------------------------------------

FIG_REF = re.compile(r"\[fig:([A-Za-z0-9_.-]+)\]")


def resolve_figure_refs(text, numbers, strings):
    """Turn `[fig:level]` into `Figure 3`, at the point where the numbers are known.

    Figures are numbered by the order the piece places them, which is not the order
    the brief defines them and changes whenever a figure moves. A sentence that writes
    the number itself is correct until that happens and silently wrong afterwards,
    which is how a note pointing at the rate chart came to say Figure 1.
    """
    def one(m):
        key = m.group(1)
        if key not in numbers:
            raise KeyError(
                f"a cross-reference points at figure {key!r}, which this piece does "
                f"not place. It places: {', '.join(numbers)}")
        return f"{strings['figure']} {numbers[key]}"
    return FIG_REF.sub(one, text or "")


def table_html(chart, number, strings, standalone=False):
    head, body = table_of(chart)
    caption = (f"{strings['table']} {number}. {html.escape(chart['title'])}" if standalone
               else f"{strings['data_for']} {number}")
    th = "".join(f"<th scope='col'>{html.escape(h)}</th>" for h in head)
    trs = ""
    for row in body:
        cells = [f"<th scope='row'>{html.escape(row[0])}</th>"]
        cells += [f"<td>{html.escape(c)}</td>" for c in row[1:]]
        trs += "<tr>" + "".join(cells) + "</tr>"
    return (f'<table class="data"><caption>{caption}</caption>'
            f"<thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>")


def static_figure_html(chart, number, png_name, strings):
    """A figure for print: the rendered image, its own heading and its own footnote."""
    foot = "".join(f"<div>{html.escape(f)}</div>" for f in chart.get("footer", []))
    sub = (f'<div class="fig-sub">{html.escape(chart["subtitle"])}</div>'
           if chart.get("subtitle") else "")
    return (f'<figure id="fig-{chart["id"]}"><div class="fig-head">'
            f'<div class="fig-no">{strings["figure"]} {number}</div>'
            f'<div class="fig-title">{html.escape(chart["title"])}</div>{sub}</div>'
            f'<img src="{png_name}" alt="{html.escape(chart["title"])}">'
            f'<figcaption class="fig-foot">{foot}</figcaption></figure>')


def figure_html(chart, number, png_name, strings):
    legend = ""
    if len(chart["series"]) > 1 and chart["type"] != "heatmap":
        legend = '<div class="legend">' + "".join(
            f'<span><i class="swatch" style="background:var(--series-{(i % 8) + 1})"></i>'
            f"{html.escape(s)}</span>" for i, s in enumerate(chart["series"])) + "</div>"
    foot = "".join(f"<div>{html.escape(f)}</div>" for f in chart.get("footer", []))
    cid = chart["id"]
    sub = (f'<div class="fig-sub">{html.escape(chart["subtitle"])}</div>'
           if chart.get("subtitle") else "")
    return f"""<figure class="fig" id="fig-{cid}">
  <div class="fig-head">
    <div class="fig-no">{strings['figure']} {number}</div>
    <div class="fig-title">{html.escape(chart['title'])}</div>
    {sub}
  </div>
  {legend}
  <div class="chart" id="chart-{cid}"></div><div class="tip" hidden></div>
  <figcaption class="fig-foot">{foot}</figcaption>
  <div class="fig-tools">
    <button type="button" id="tbl-{cid}" aria-expanded="false"
            aria-controls="table-{cid}">{strings['show_table']}</button>
    <a href="{png_name}" download>{strings['download_chart']}</a>
  </div>
  <div id="table-{cid}" hidden>{table_html(chart, number, strings)}</div>
</figure>"""


# --- Word ---------------------------------------------------------------------------

def plain(s):
    """Word gets the sentence, not the claim markers around it."""
    s = ev_mod.CLAIM_PATTERN.sub(lambda m: m.group(3).strip(), s)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\1 (\2)",
                  s.replace("**", "").replace("*", ""))


def docx_blocks(body, charts, numbers, pngs):
    blocks, lines, i = [], body.splitlines(), 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        m = re.fullmatch(r"\[(figure|table):([A-Za-z0-9_.-]+)\]", s)
        if m:
            kind, key = m.groups()
            blocks.append((kind, (charts[key], numbers[key], pngs.get(key))))
            i += 1
            continue
        h = re.match(r"^(#{1,3})\s+(.*)$", s)
        if h:
            blocks.append(("heading", {"level": max(2, len(h.group(1))),
                                       "text": plain(h.group(2))}))
            i += 1
            continue
        if s.startswith(">"):
            blocks.append(("quote", plain(s.lstrip("> "))))
            i += 1
            continue
        b = re.match(r"^[-*]\s+(.*)$", s)
        n = re.match(r"^\d+[.)]\s+(.*)$", s)
        if b or n:
            blocks.append(("bullet" if b else "number", plain((b or n).group(1))))
            i += 1
            continue
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(BLOCK_START, lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        blocks.append(("para", plain(" ".join(buf))))
    return blocks


def build_docx(meta, blocks, methods, strings, out_path):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    def rgb(hex_color):
        return RGBColor(int(hex_color[1:3], 16), int(hex_color[3:5], 16),
                        int(hex_color[5:7], 16))

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(7)
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Inches(1.0)
        sec.top_margin = sec.bottom_margin = Inches(0.85)

    if meta.get("kicker"):
        r = doc.add_paragraph().add_run(meta["kicker"].upper())
        r.bold = True
        r.font.size = Pt(8)
        r.font.color.rgb = rgb(P.BRAND_MID)
    h = doc.add_heading(meta.get("title", "Untitled"), level=0)
    for r in h.runs:
        r.font.color.rgb = rgb(P.INK)
        r.font.name = "Segoe UI"
        r.font.size = Pt(19)
    if meta.get("standfirst"):
        r = doc.add_paragraph().add_run(meta["standfirst"])
        r.font.size = Pt(12)
        r.font.color.rgb = rgb(P.INK_2)
    line = " | ".join(x for x in (meta.get("byline"), meta.get("date")) if x)
    if line:
        r = doc.add_paragraph().add_run(line)
        r.font.size = Pt(8.5)
        r.font.color.rgb = rgb(P.INK_MUTED)

    for kind, payload in blocks:
        if kind == "heading":
            doc.add_heading(payload["text"], level=min(payload["level"], 3))
        elif kind == "para":
            doc.add_paragraph(payload)
        elif kind == "bullet":
            doc.add_paragraph(payload, style="List Bullet")
        elif kind == "number":
            doc.add_paragraph(payload, style="List Number")
        elif kind == "quote":
            doc.add_paragraph(payload, style="Intense Quote")
        elif kind == "figure":
            chart, number, png = payload
            r = doc.add_paragraph().add_run(f"{strings['figure']} {number}. {chart['title']}")
            r.bold = True
            r.font.size = Pt(9.5)
            if chart.get("subtitle"):
                r = doc.add_paragraph().add_run(chart["subtitle"])
                r.font.size = Pt(9)
                r.font.color.rgb = rgb(P.INK_2)
            if png and Path(png).exists():
                doc.add_picture(str(png), width=Inches(6.0))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.LEFT
            for f in chart.get("footer", []):
                p = doc.add_paragraph()
                r = p.add_run(f)
                r.font.size = Pt(7.5)
                r.font.color.rgb = rgb(P.INK_MUTED)
                p.paragraph_format.space_after = Pt(1)
        elif kind == "table":
            chart, number, _ = payload
            head, rows = table_of(chart)
            t = doc.add_table(rows=1, cols=len(head))
            t.style = "Light Grid Accent 1"
            for j, cell in enumerate(head):
                run = t.rows[0].cells[j].paragraphs[0].add_run(cell)
                run.bold = True
                run.font.size = Pt(8.5)
            for row in rows:
                cells = t.add_row().cells
                for j, cell in enumerate(row):
                    run = cells[j].paragraphs[0].add_run(cell)
                    run.font.size = Pt(8.5)

    doc.add_heading(strings["methods"], level=2)
    for m in methods:
        doc.add_paragraph(m, style="List Bullet")
    r = doc.add_paragraph().add_run(DISCLAIMER)
    r.italic = True
    r.font.size = Pt(8)
    r.font.color.rgb = rgb(P.INK_MUTED)
    doc.save(out_path)


def evidence_panel(claim, strings):
    """The record behind one sentence, as a list a reader can read."""
    def row(label, value):
        if not value:
            return ""
        return f"<dt>{html.escape(label)}</dt><dd>{html.escape(str(value))}</dd>"

    vals = []
    for group, series in list(claim.values.items())[:8]:
        parts = ", ".join(f"{k}: {'no data' if v is None else v:g}"
                          if v is not None else f"{k}: no data"
                          for k, v in series.items())
        vals.append(f"{group} ({parts})")
    checks = "".join(f"<li>{html.escape(c)}</li>" for c in claim.checks) or              "<li>no automatic check matched this sentence</li>"
    return (f'<aside class="evidence" id="ev-{claim.claim_id}" hidden>'
            f'<div class="ev-head"><b>Evidence</b>'
            f'<span class="ev-status ev-{claim.status.replace(" ", "-")}">'
            f'{html.escape(claim.status)}</span>'
            f'<span class="ev-id">{html.escape(claim.claim_id)}</span></div>'
            f"<dl>"
            + row("Indicator", claim.indicator)
            + row("Definition", claim.definition)
            + row("Denominator", claim.denominator and f"a share of {claim.denominator}")
            + row("Groups", ", ".join(claim.groups))
            + row("Survey year", ", ".join(claim.survey_years))
            + row("Unit", claim.unit)
            + row("Values", "; ".join(vals))
            + row("Calculation", claim.calculation)
            + row("Source", claim.source + (f" (accessed {claim.access_date})"
                                            if claim.access_date else ""))
            + row("Coverage", claim.coverage)
            + row("Uncertainty", claim.uncertainty)
            + row("Figure", ", ".join(claim.chart_ids))
            + f"<dt>Checks run</dt><dd><ul class='ev-checks'>{checks}</ul></dd>"
            + "</dl></aside>")


# --- Entry point ---------------------------------------------------------------------

def build(brief_path, findings_files, out_dir, layout=None, lang=None, docx=True,
          force=False):
    """Build the publication.

    A claim the checker contradicts stops the final files. The web preview is still
    written, with a banner naming the sentences, so the problem can be read in context;
    the Word document is not, because that is the file that gets sent. Pass force=True
    to override, and the override is stamped on the page.
    """
    brief_path, out = Path(brief_path), Path(out_dir)
    meta, body = parse_brief(brief_path)
    out.mkdir(parents=True, exist_ok=True)

    charts, loaded = chart_index(findings_files)
    language = lang or meta.get("language", "en")
    strings = STRINGS.get(language, STRINGS["en"])

    used, seen = re.findall(r"\[(?:figure|table):([A-Za-z0-9_.-]+)\]", body), []
    for key in used:
        if key not in seen:
            seen.append(key)
    numbers = {k: i + 1 for i, k in enumerate(seen)}
    missing = [k for k in seen if k not in charts]
    if missing:
        raise KeyError(f"the brief refers to {missing}; available ids: {sorted(charts)}")

    # Body text only. A figure's own caption travels with it into a story, a card and
    # a slide deck, none of which number anything, so a caption that says "Figure 2"
    # is wrong everywhere except the page it was written for. `erct chart` refuses
    # one.
    body = resolve_figure_refs(body, numbers, strings)

    static_figs = (layout or meta.get("layout", "editorial")) == "brief"
    pngs = {}
    for key in seen:
        c = charts[key]
        dest = out / f"{key}.png"
        if static_figs:
            # The brief's own figure block supplies the heading and the source line, so
            # the image is drawn bare. Printing both reads as a mistake.
            from ..charts import static as static_render
            bare = dict(c, title="", subtitle="", footer=[])
            made, _ = static_render.render(bare, out / f"_bare_{key}", width=6.6, dpi=200)
            shutil.copy(made, dest)
            pngs[key] = dest
            continue
        src = Path(c["_dir"]) / c["png"]
        if src.exists():
            shutil.copy(src, dest)
            pngs[key] = dest
        csv_src = Path(c["_dir"]) / c["csv"]
        if csv_src.exists():
            shutil.copy(csv_src, out / f"{key}.csv")

    figures = {k: (static_figure_html(charts[k], numbers[k], f"{k}.png", strings)
                   if static_figs else
                   figure_html(charts[k], numbers[k], f"{k}.png", strings)) for k in seen}
    tables = {k: table_html(charts[k], numbers[k], strings, standalone=True) for k in seen}
    sections = []
    claims = ev_mod.build(body, charts)
    if claims:
        ev_mod.save(claims, out / "claims.json")
    body_html = markdown_to_html(body, figures, tables, sections, claims,
                                 lambda c: evidence_panel(c, strings))

    methods = []
    if meta.get("methodology"):
        methods.append(meta["methodology"])
    for data in loaded:
        methods.extend(data.get("limitations", []))
    if meta.get("limitations"):
        methods.append(meta["limitations"])
    best = {}
    for data in loaded:
        src = data["dataset"].get("source")
        if src and (data["dataset"].get("access_date") or src not in best):
            best[src] = data["dataset"].get("access_date", "")
    for src, accessed in best.items():
        methods.append(f"Source: {src}" + (f" (accessed {accessed})" if accessed else ""))
    if meta.get("source_notes"):
        methods.append(meta["source_notes"])
    methods = list(dict.fromkeys(methods))

    downloads = [{"label": charts[k]["title"][:70], "note": f"{k}.png and {k}.csv"}
                 for k in seen]
    if downloads:
        downloads.append({"label": "Verified findings",
                          "note": "findings.json, the single source behind every figure"})

    payload = {k: {f: charts[k][f] for f in
                   ("id", "type", "title", "subtitle", "unit", "decimals",
                    "category_label", "series", "highlight", "rows")} for k in seen}

    contradicted_now = [c for c in claims if c.status == ev_mod.CONTRADICTED]
    banner = ""
    if contradicted_now:
        items = "".join(f"<li><b>{html.escape(c.claim_id)}</b>: "
                        f"{html.escape(c.text[:200])}</li>" for c in contradicted_now)
        banner = (f'<div class="draft-banner"><b>Draft. '
                  f'{len(contradicted_now)} claim(s) contradicted by the data.</b>'
                  f'<ul>{items}</ul>'
                  f'<p>The Word document was not written'
                  + (" (override used, so it was)" if force else "")
                  + ". Fix the sentence or the analysis, then rebuild.</p></div>")

    layout_name = layout or meta.get("layout", "editorial")
    template_file = "brief.html" if layout_name == "brief" else "publication.html"
    tpl = Template((TEMPLATES / template_file).read_text(encoding="utf-8"))
    page = tpl.render(
        banner=banner,
        lang=language,
        layout=layout_name,
        tokens=P.css_variables(),
        strings=strings,
        meta={
            "title": meta.get("title", brief_path.stem),
            "standfirst": meta.get("standfirst") or meta.get("deck", ""),
            "kicker": meta.get("kicker", ""),
            "byline": meta.get("byline", ""),
            "date": meta.get("date", ""),
            "tags": meta.get("tags", []),
            "abstract": meta.get("abstract", ""),
            "related_links": meta.get("related_links", []),
            "contact": meta.get("contact", ""),
            "hero": meta.get("hero", ""),
            "hero_alt": meta.get("hero_alt", ""),
            "image_credit": meta.get("image_credit", ""),
            "call_to_action": meta.get("call_to_action", ""),
            "tabs": [],
            "byline_role": meta.get("byline_role", ""),
            "headline_value": meta.get("headline_value", ""),
            "headline_label": meta.get("headline_label", ""),
            "headline_note": meta.get("headline_note", ""),
            # The masthead belongs to whoever published the piece. Printing the
            # toolkit's own name above the headline puts the software's byline where
            # the author's should be; its attribution is the footer disclaimer.
            "product": meta.get("publication") or meta.get("byline") or PRODUCT,
            "product_sub": (meta.get("publication_sub")
                            or meta.get("byline_role") or PRODUCT_SUB),
            "disclaimer": DISCLAIMER,
            "generated": datetime.now().strftime("%d %B %Y"),
        },
        body=body_html,
        methods=methods,
        sections=sections,
        downloads=downloads,
        charts_json=json.dumps(payload, ensure_ascii=False),
        claim_counts=ev_mod.summarise(claims) if claims else None,
    )
    (out / "index.html").write_text(page, encoding="utf-8")

    contradicted = [c for c in claims if c.status == ev_mod.CONTRADICTED]
    blocked = bool(contradicted) and not force
    if docx and not blocked:
        build_docx(meta, docx_blocks(body, charts, numbers, pngs), methods, strings,
                   out / "report.docx")
    elif blocked:
        stale_docx = out / "report.docx"
        if stale_docx.exists():
            stale_docx.unlink()      # never leave an older file that looks current
    return {"out": out, "figures": numbers, "sections": sections, "methods": methods,
            "claims": claims, "contradicted": contradicted, "blocked": blocked,
            "forced": bool(contradicted) and force}
