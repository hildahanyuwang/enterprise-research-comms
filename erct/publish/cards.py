"""Social cards, rendered from the same verified findings as the report.

Three sizes, all light, all carrying their source and survey year:

    1200 x 627   link card for LinkedIn and X
    1080 x 1080  square research card
    1080 x 1350  portrait card, and the pages of a carousel

The text is laid out in HTML and photographed by a local headless browser, which keeps
typography and the publication's tokens identical to the article. The chart inside the
card is the figure the analysis already produced, not a redrawn copy of it.
"""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path

from jinja2 import Template

from .. import palette as P
from ..charts import static
from ..contract import values_of

SIZES = {"link": (1200, 627), "square": (1080, 1080), "portrait": (1080, 1350)}

CARD_HTML = """<!DOCTYPE html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="color-scheme" content="light">
<style>
:root { color-scheme: light;
{{ tokens }}
}
* { box-sizing: border-box; margin: 0; }
html, body { background: var(--page); color: var(--ink);
  font-family: "Open Sans","Segoe UI",system-ui,Arial,sans-serif; }
.card { width: {{ w }}px; height: {{ h }}px; background: var(--page);
  display: flex; flex-direction: column; position: relative; overflow: hidden; }
.rule { height: {{ 10 if w > h else 12 }}px; background: var(--brand-deep); }
.body { flex: 1; overflow: hidden; padding: {{ pad }}px {{ pad }}px {{ pad * 0.7 }}px; display: flex;
  flex-direction: column; gap: {{ gap }}px; }
.kicker { font-size: {{ fs.kicker }}px; letter-spacing: .12em; text-transform: uppercase;
  color: var(--brand-mid); font-weight: 700; }
h1 { font-size: {{ fs.title }}px; line-height: 1.16; font-weight: 600;
  letter-spacing: -.015em; color: var(--ink); }
.stat { display: flex; align-items: baseline; gap: {{ gap }}px; }
.stat b { font-size: {{ fs.stat }}px; line-height: 1; font-weight: 700;
  color: var(--brand-deep); letter-spacing: -.02em; }
.stat span { font-size: {{ fs.statlabel }}px; color: var(--ink-2); line-height: 1.3;
  max-width: {{ w - pad * 2 - fs.stat * 2.4 }}px; }
.chart { flex: 1; min-height: 0; overflow: hidden; display: flex;
  align-items: center; }
.chart img { width: 100%; height: 100%; object-fit: contain; object-position: left center; }
.foot { border-top: 1px solid var(--rule); padding-top: {{ gap * 0.6 }}px;
  display: flex; justify-content: space-between; gap: {{ gap }}px;
  font-size: {{ fs.foot }}px; color: var(--ink-muted); line-height: 1.35; }
.foot div:last-child { text-align: right; white-space: nowrap; }
.cta { color: var(--brand-mid); font-weight: 600; }
</style></head><body>
<div class="card">
  <div class="rule"></div>
  <div class="body">
    {% if kicker %}<div class="kicker">{{ kicker }}</div>{% endif %}
    <h1>{{ title }}</h1>
    {% if stat %}<div class="stat"><b>{{ stat }}</b><span>{{ stat_label }}</span></div>{% endif %}
    {% if chart_data_uri %}<div class="chart"><img src="{{ chart_data_uri }}" alt=""></div>{% endif %}
    <div class="foot">
      <div>{{ source }}{% if survey_year %}<br>{{ survey_year }}{% endif %}</div>
      <div>{% if cta %}<span class="cta">{{ cta }}</span><br>{% endif %}{{ attribution }}</div>
    </div>
  </div>
</div></body></html>"""

TYPE_SCALE = {
    "link":     {"kicker": 17, "title": 44, "stat": 76, "statlabel": 19, "foot": 15},
    "square":   {"kicker": 18, "title": 52, "stat": 108, "statlabel": 22, "foot": 16},
    "portrait": {"kicker": 19, "title": 56, "stat": 120, "statlabel": 23, "foot": 17},
}

ATTRIBUTION = "Independently produced. Not a World Bank publication."


def _data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def card_html(size, *, title, kicker="", stat="", stat_label="", chart_png=None,
              source="", survey_year="", cta="", lang="en"):
    w, h = SIZES[size]
    pad = int(w * 0.055)
    return Template(CARD_HTML).render(
        lang=lang, tokens=P.css_variables(), w=w, h=h, pad=pad,
        gap=int(w * 0.018), fs=TYPE_SCALE[size],
        title=title, kicker=kicker, stat=stat, stat_label=stat_label,
        chart_data_uri=_data_uri(Path(chart_png)) if chart_png else "",
        source=source, survey_year=survey_year, cta=cta, attribution=ATTRIBUTION)


def render_cards(chart, out_dir, sizes=("link", "square", "portrait"), *,
                 title=None, kicker="", stat=None, stat_label="", cta="", lang="en",
                 with_chart=True):
    """One PNG per size. `stat` defaults to the chart's own largest value."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ImportError("Playwright is not installed, so cards cannot be "
                          "photographed; run `pip install playwright` and "
                          "`playwright install chromium`") from e

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vals = values_of(chart)
    if stat is None and vals:
        top = max(vals, key=vals.get)
        stat = f"{vals[top]:,.{chart['decimals']}f}" + ("%" if chart["unit"].strip() == "%" else "")
        stat_label = stat_label or f"{top}, the highest of the {len(vals)} shown"
    source = next((f for f in chart.get("footer", []) if f.startswith("Source:")), "")
    # A card carries its own headline, so the figure inside it is drawn bare: the
    # title, subtitle and footnotes would otherwise be said twice and overflow.
    png = None
    if with_chart:
        bare = dict(chart, title="", subtitle="", footer=[], labels="all")
        png, _ = static.render(bare, out_dir / "_chart", width=6.4, dpi=150)
    written = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for size in sizes:
            w, h = SIZES[size]
            page = browser.new_context(viewport={"width": w, "height": h},
                                       device_scale_factor=1,
                                       color_scheme="light").new_page()
            page.set_content(card_html(
                size, title=title or chart["title"], kicker=kicker, stat=stat,
                stat_label=stat_label,
                chart_png=png if (png and png.exists()) else None,
                source=source.replace("Source: ", ""),
                survey_year=chart.get("subtitle", ""), cta=cta, lang=lang),
                wait_until="load")
            page.wait_for_timeout(120)
            path = out_dir / f"card_{size}_{w}x{h}.png"
            page.screenshot(path=str(path))
            written.append(path)
            page.close()
        browser.close()
    (out_dir / "cards.json").write_text(json.dumps(
        {"chart": chart["id"], "sizes": [str(p.name) for p in written],
         "source": source, "attribution": ATTRIBUTION}, indent=2), encoding="utf-8")
    return written
