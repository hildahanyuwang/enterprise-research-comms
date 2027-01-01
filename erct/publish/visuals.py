"""Composable visual assets, in two modes, at the sizes a feed actually uses.

A social asset is not an article at 40 per cent scale. It carries one idea, in type
large enough to read on a phone, with enough empty space that the eye knows where to
land. So assets here are built from components rather than poured into a frame:

    cover            the opening: kicker, one headline, optional standfirst
    lead_finding     one sentence that is the finding, set large
    big_number       a figure at display size with its label and its qualifier
    comparison       two or three values side by side, directly labelled
    annotated_chart  a rendered figure with one pointed annotation
    geo_release      a release map with a short caption
    context          supporting prose, kept short
    method_source    definitions, coverage, source and the independence note
    closing          what to do next, and the byline

Two modes:

    light   Editorial Light, the publication mode: paper, dark type
    dark    Visual Story Dark, the media mode: midnight, light type, one idea per page

The author controls theme, scale, spacing, accent, alignment and chart placement
through the spec; nothing here is fixed except the rule that a dark asset is an export
the author chose, never a theme a browser turned on.
"""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path

from . import _browser

from jinja2 import Template

from .. import palette as P

SIZES = {
    "portrait": (1080, 1350),
    "square": (1080, 1080),
    "landscape": (1200, 627),
    "video": (1920, 1080),
    "poster": (1200, 1500),
}

PAGE_HTML = """<!DOCTYPE html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="color-scheme" content="{{ 'dark' if mode == 'dark' else 'light' }}">
<style>
:root {
{{ tokens }}
  --pad: {{ pad }}px;
  --gap: {{ gap }}px;
  --unit: {{ unit }}px;
}
* { box-sizing: border-box; margin: 0; }
html, body { background: var(--page); }
body { font-family: "Open Sans","Segoe UI",system-ui,Arial,sans-serif;
  color: var(--ink); -webkit-font-smoothing: antialiased; }
.asset { width: {{ w }}px; height: {{ h }}px; background: var(--page);
  display: flex; flex-direction: column; overflow: hidden; position: relative;
  text-align: {{ align }}; }
.asset.has-wash::before { content: ""; position: absolute; inset: 0;
  background: radial-gradient(120% 90% at {{ '100% 0%' if align == 'left' else '0% 0%' }},
  {{ wash }} 0%, transparent 62%); pointer-events: none; }
.byline { display: flex; align-items: center; gap: .55em; padding: var(--pad)
  var(--pad) 0; font-size: calc(var(--unit) * .62); color: var(--ink-2);
  letter-spacing: .01em; position: relative; }
.byline b { color: var(--ink); font-weight: 700; }
.byline .sep { width: 1px; height: 1.1em; background: var(--rule); }
.byline .mark { width: calc(var(--unit) * 2.2); height: 3px; background: var(--brand-mid);
  border-radius: 2px; }
.body { flex: 1; min-height: 0; padding: var(--pad); display: flex;
  flex-direction: column; gap: var(--gap); justify-content: {{ justify }};
  position: relative; }
.kicker { font-size: calc(var(--unit) * .64); letter-spacing: .18em;
  text-transform: uppercase; color: var(--brand-mid); font-weight: 700; }
h1 { font-size: calc(var(--unit) * 2.5); line-height: 1.08; font-weight: 700;
  letter-spacing: -.022em; color: var(--ink); }
h1 em { font-style: normal; color: var(--brand-mid); }
h2 { font-size: calc(var(--unit) * 1.5); line-height: 1.18; font-weight: 650;
  letter-spacing: -.015em; color: var(--ink); }
.lead { font-size: calc(var(--unit) * 1.18); line-height: 1.34; color: var(--ink-2);
  font-weight: 400; max-width: 22ch; }
.prose { font-size: calc(var(--unit) * .92); line-height: 1.5; color: var(--ink-2);
  max-width: 34ch; }
.figure { font-size: calc(var(--unit) * 5.4); line-height: .88; font-weight: 700;
  letter-spacing: -.045em; color: var(--brand-mid); }
.figure.accent { color: var(--editorial); }
.figure-label { font-size: calc(var(--unit) * .95); color: var(--ink-2);
  line-height: 1.35; max-width: 24ch; }
.qualifier { font-size: calc(var(--unit) * .66); color: var(--ink-muted);
  line-height: 1.4; max-width: 34ch; }
.compare { display: flex; gap: calc(var(--gap) * 1.6); align-items: flex-end; }
.compare div { flex: 1; }
.compare .v { font-size: calc(var(--unit) * 2.9); font-weight: 700; line-height: .95;
  letter-spacing: -.035em; color: var(--brand-mid); }
.compare .v.muted { color: var(--ink-muted); }
.compare .k { font-size: calc(var(--unit) * .7); color: var(--ink-2); margin-top: .35em; }
.bar-row { display: flex; flex-direction: column; gap: calc(var(--gap) * .5); }
.bar { display: grid; grid-template-columns: minmax(6ch, 9ch) 1fr auto; gap: .8em;
  align-items: center; font-size: calc(var(--unit) * .76); color: var(--ink-2); }
.bar .track { height: calc(var(--unit) * .84); background: var(--muted-mark);
  border-radius: 2px; opacity: .35; position: relative; }
.bar .fill { position: absolute; inset: 0 auto 0 0; background: var(--brand-mid);
  border-radius: 2px; }
.bar .fill.accent { background: var(--editorial); }
.bar .num { font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; }
img.chart { width: 100%; display: block; max-height: 100%;
  object-fit: contain; object-position: left center; }
.chartbox { background: {{ 'transparent' if mode == 'dark' else 'var(--page)' }};
  border-radius: 4px; overflow: hidden; min-height: 0; flex: 1 1 auto;
  display: flex; align-items: center; }
.note { font-size: calc(var(--unit) * .58); color: var(--ink-muted); line-height: 1.45; }
.foot { padding: 0 var(--pad) var(--pad); display: flex; justify-content: space-between;
  gap: var(--gap); font-size: calc(var(--unit) * .58); color: var(--ink-muted);
  border-top: 1px solid var(--rule); margin: 0 var(--pad); padding-left: 0;
  padding-right: 0; padding-top: calc(var(--gap) * .7); }
.foot .right { text-align: right; white-space: nowrap; }
.rule { height: 4px; width: calc(var(--unit) * 3.2); background: var(--brand-mid);
  border-radius: 2px; }
.pagenum { position: absolute; top: var(--pad); right: var(--pad);
  font-size: calc(var(--unit) * .62); color: var(--ink-muted);
  font-variant-numeric: tabular-nums; }
dl.meta { display: grid; grid-template-columns: auto 1fr; gap: .35em 1em;
  font-size: calc(var(--unit) * .66); }
dl.meta dt { color: var(--ink-muted); }
dl.meta dd { color: var(--ink-2); }
</style></head>
<body><div class="asset {{ 'has-wash' if wash else '' }}">
  {% if page_number %}<div class="pagenum">{{ page_number }}</div>{% endif %}
  {% if byline %}<div class="byline"><span class="mark"></span><b>{{ byline }}</b>
    <span class="sep"></span><span>{{ byline_role }}</span></div>{% endif %}
  <div class="body">{{ content }}</div>
  {% if footer_left or footer_right %}
  <div class="foot"><div>{{ footer_left }}</div><div class="right">{{ footer_right }}</div></div>
  {% endif %}
</div></body></html>"""


def _esc(x):
    return html.escape(str(x)) if x else ""


def _data_uri(path):
    path = Path(path)
    mime = {"png": "image/png", "svg": "image/svg+xml",
            "jpg": "image/jpeg"}.get(path.suffix.lstrip(".").lower(), "image/png")
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


# --- Components ---------------------------------------------------------------------

def c_cover(c):
    out = ""
    if c.get("kicker"):
        out += f'<div class="kicker">{_esc(c["kicker"])}</div>'
    out += f'<h1>{c["headline"]}</h1>'
    if c.get("standfirst"):
        out += f'<p class="lead">{_esc(c["standfirst"])}</p>'
    out += '<div class="rule"></div>'
    return out


def c_lead_finding(c):
    out = ""
    if c.get("kicker"):
        out += f'<div class="kicker">{_esc(c["kicker"])}</div>'
    out += f'<h2>{c["text"]}</h2>'
    if c.get("qualifier"):
        out += f'<p class="qualifier">{_esc(c["qualifier"])}</p>'
    return out


def c_big_number(c):
    cls = "figure accent" if c.get("accent") else "figure"
    out = ""
    if c.get("kicker"):
        out += f'<div class="kicker">{_esc(c["kicker"])}</div>'
    out += f'<div class="{cls}">{_esc(c["value"])}</div>'
    if c.get("label"):
        out += f'<p class="figure-label">{_esc(c["label"])}</p>'
    if c.get("qualifier"):
        out += f'<p class="qualifier">{_esc(c["qualifier"])}</p>'
    return out


def c_comparison(c):
    cells = ""
    for i, item in enumerate(c["items"]):
        muted = " muted" if item.get("muted") else ""
        cells += (f'<div><div class="v{muted}">{_esc(item["value"])}</div>'
                  f'<div class="k">{_esc(item["label"])}</div></div>')
    out = ""
    if c.get("kicker"):
        out += f'<div class="kicker">{_esc(c["kicker"])}</div>'
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    out += f'<div class="compare">{cells}</div>'
    if c.get("qualifier"):
        out += f'<p class="qualifier">{_esc(c["qualifier"])}</p>'
    return out


def c_bars(c):
    """Direct-labelled bars drawn in CSS, for a card that needs a chart but not a
    rendered figure. Values are taken as given and never rescaled."""
    vals = [float(r["value"]) for r in c["rows"]]
    vmax = max(vals) or 1
    rows = ""
    for r in c["rows"]:
        pct = 100 * float(r["value"]) / vmax
        accent = " accent" if r.get("accent") else ""
        rows += (f'<div class="bar"><span>{_esc(r["label"])}</span>'
                 f'<span class="track"><span class="fill{accent}" '
                 f'style="width:{pct:.1f}%"></span></span>'
                 f'<span class="num">{_esc(r["display"])}</span></div>')
    out = ""
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    out += f'<div class="bar-row">{rows}</div>'
    if c.get("qualifier"):
        out += f'<p class="qualifier">{_esc(c["qualifier"])}</p>'
    return out


def c_chart(c):
    out = ""
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    out += f'<div class="chartbox"><img class="chart" src="{_data_uri(c["image"])}" alt=""></div>'
    if c.get("annotation"):
        out += f'<p class="qualifier">{_esc(c["annotation"])}</p>'
    return out


def c_geo_release(c):
    out = ""
    if c.get("kicker"):
        out += f'<div class="kicker">{_esc(c["kicker"])}</div>'
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    out += f'<div class="chartbox"><img class="chart" src="{_data_uri(c["image"])}" alt=""></div>'
    if c.get("qualifier"):
        out += f'<p class="qualifier">{_esc(c["qualifier"])}</p>'
    return out


def c_context(c):
    out = ""
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    for para in c.get("paragraphs", []):
        out += f'<p class="prose">{_esc(para)}</p>'
    return out


def c_method_source(c):
    items = "".join(f"<dt>{_esc(k)}</dt><dd>{_esc(v)}</dd>"
                    for k, v in c.get("items", []))
    out = f'<div class="kicker">{_esc(c.get("kicker", "Method and source"))}</div>'
    out += f'<dl class="meta">{items}</dl>'
    if c.get("note"):
        out += f'<p class="note">{_esc(c["note"])}</p>'
    return out


def c_closing(c):
    out = ""
    if c.get("text"):
        out += f'<h2>{c["text"]}</h2>'
    if c.get("cta"):
        out += f'<p class="lead">{_esc(c["cta"])}</p>'
    out += '<div class="rule"></div>'
    if c.get("note"):
        out += f'<p class="note">{_esc(c["note"])}</p>'
    return out


COMPONENTS = {
    "cover": c_cover, "lead_finding": c_lead_finding, "big_number": c_big_number,
    "comparison": c_comparison, "bars": c_bars, "chart": c_chart,
    "geo_release": c_geo_release, "context": c_context,
    "method_source": c_method_source, "closing": c_closing,
}


# --- Composition ---------------------------------------------------------------------

def page_html(page, *, size="portrait", mode="dark", byline="", byline_role="",
              align="left", justify="center", scale=1.0, spacing=1.0, lang="en"):
    w, h = SIZES[size]
    unit = round(min(w, h) / 1080 * 34 * scale, 2)
    pad = round(min(w, h) * 0.072 * spacing)
    gap = round(min(w, h) * 0.028 * spacing)
    content = ""
    for comp in page["components"]:
        fn = COMPONENTS.get(comp["type"])
        if fn is None:
            raise ValueError(f"unknown component {comp['type']!r}; "
                             f"have {sorted(COMPONENTS)}")
        content += fn(comp)
    wash = ("rgba(47,111,179,.30)" if mode == "dark" else "") if page.get("wash") else ""
    return Template(PAGE_HTML).render(
        lang=lang, mode=mode, tokens=P.css_variables(mode), w=w, h=h, unit=unit,
        pad=pad, gap=gap, align=page.get("align", align),
        justify=page.get("justify", justify), wash=wash,
        byline=page.get("byline", byline), byline_role=page.get("byline_role", byline_role),
        page_number=page.get("page_number", ""), content=content,
        footer_left=page.get("footer_left", ""), footer_right=page.get("footer_right", ""))


def _resolve_figure(page, out, mode):
    """A component that names a findings folder gets its chart drawn here, in this
    asset's mode, without its own title or source line. The page already carries both,
    and a light chart dropped onto a midnight card is the usual way these go wrong."""
    comps = page.get("components", [])
    if not any(c.get("findings") and not c.get("image") for c in comps):
        return page
    from ..contract import load_findings
    from ..charts import static
    resolved = []
    for c in comps:
        if not c.get("findings") or c.get("image"):
            resolved.append(c)
            continue
        folder = Path(c["findings"])
        path = folder if folder.name == "findings.json" else folder / "findings.json"
        chart = load_findings(path)["charts"][0]
        bare = dict(chart, title="", subtitle="", footer=[])
        png, _svg = static.render(bare, out / f"_chart_{chart['id']}_{mode}",
                                  width=6.4, dpi=150, mode=mode)
        resolved.append(dict(c, image=str(png)))
    return dict(page, components=resolved)


def _portable(pages, out):
    def clean(block):
        if not isinstance(block, dict):
            return block
        b = dict(block)
        for key in ("findings", "image"):
            if isinstance(b.get(key), str) and Path(b[key]).is_absolute():
                b[key] = Path(b[key]).name if key == "image" else Path(b[key]).name
        return b
    out_pages = []
    for page in pages:
        if isinstance(page, dict) and "components" in page:
            page = dict(page, components=[clean(c) for c in page["components"]])
        out_pages.append(clean(page))
    return out_pages


def render_pages(pages, out_dir, *, size="portrait", mode="dark", prefix="page", **kw):
    """One PNG per page, photographed at exact pixel size by a local browser."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ImportError("Playwright is needed to render visual assets; run "
                          "`pip install playwright` and `playwright install chromium`") from e
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pages = [_resolve_figure(p, out, mode) for p in pages]
    w, h = SIZES[size]
    written = []
    with sync_playwright() as pw:
        browser = _browser.launch(pw)
        for i, page in enumerate(pages, 1):
            ctx = browser.new_context(viewport={"width": w, "height": h},
                                      device_scale_factor=1, color_scheme="light")
            pg = ctx.new_page()
            pg.set_content(page_html(page, size=size, mode=mode, **kw),
                           wait_until="load")
            pg.wait_for_timeout(110)
            path = out / f"{prefix}_{i:02d}_{size}_{w}x{h}.png"
            pg.screenshot(path=str(path))
            written.append(path)
            ctx.close()
        browser.close()
    # The spec is the editable record of the asset, so paths go in as text.
    # The spec is the editable record of the asset. Resolved paths belong to the run,
    # not to the record, so they come back out before it is written.
    (out / f"{prefix}_spec.json").write_text(json.dumps(
        {"mode": mode, "size": size, "pages": _portable(pages, out)}, indent=2,
        ensure_ascii=False, default=str), encoding="utf-8")
    return written


def contact_sheet(paths, out_path, per_row=3, scale=0.26, background="#F4F6F8"):
    """One image of the set, so a whole carousel can be judged at a glance."""
    from PIL import Image
    imgs = [Image.open(p) for p in paths]
    if not imgs:
        return None
    tw = int(imgs[0].width * scale)
    th = int(imgs[0].height * scale)
    rows = -(-len(imgs) // per_row)
    gap = 18
    sheet = Image.new("RGB", (per_row * tw + (per_row + 1) * gap,
                              rows * th + (rows + 1) * gap), background)
    for i, im in enumerate(imgs):
        x = gap + (i % per_row) * (tw + gap)
        y = gap + (i // per_row) * (th + gap)
        sheet.paste(im.resize((tw, th)), (x, y))
    sheet.save(out_path)
    return Path(out_path)
