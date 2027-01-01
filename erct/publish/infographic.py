"""Editorial compositions: a designed page built from verified numbers.

A chart answers a question. A composition decides which question the reader meets
first, how much of the page that answer is worth, and what sits beside it. This module
is about the second thing. The blocks it offers are the ones that carry a finding
rather than decorate it:

    title        kicker, headline, standfirst, on its own band
    stat         one number at display size, with its label and its qualifier
    units        a dot matrix or waffle: every observation as a mark, counted
    bars         a small bar strip drawn in markup, labelled directly
    compare      two or three values side by side, directly labelled
    chart        a rendered figure from a findings file
    change       a from-to pair with the arrow carrying the direction
    text         a short paragraph, for the turn in the argument
    note         method, source, limits, set small
    rule         a divider, when the composition needs one

Layout is a twelve-column grid. A block says how many columns it takes and, where it
matters, how tall. That is enough to compose a page that is not the same page every
time, and little enough that a composition can be written by hand in a minute.

Nothing here computes. Every number arrives from a findings file or is written in the
spec by someone who read one, and a `findings` reference is resolved against the
figures the run already produced.
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path

from jinja2 import Template

from . import _browser
from .. import palette as P
from .visuals import SIZES as ASSET_SIZES
from .visuals import _data_uri, contact_sheet

SIZES = dict(ASSET_SIZES, poster=(1200, 1500), a4=(1240, 1754), wide=(1600, 900),
             story=(1080, 1920))

PAGE = """<!DOCTYPE html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="color-scheme" content="{{ 'dark' if mode == 'dark' else 'light' }}">
<style>
:root {
{{ tokens }}
  --u: {{ unit }}px;
  --pad: {{ pad }}px;
  --gap: {{ gap }}px;
  --accent: {{ accent }};
}
* { box-sizing: border-box; margin: 0; }
html, body { background: var(--page); }
body { font-family: "Open Sans","Segoe UI",system-ui,Arial,sans-serif; color: var(--ink);
  -webkit-font-smoothing: antialiased; }
.sheet { width: {{ w }}px; min-height: {{ h }}px; background: var(--page);
  padding: var(--pad); display: grid; grid-template-columns: repeat(12, 1fr);
  gap: var(--gap); align-content: start; position: relative; }
.sheet.flush { padding-top: 0; }

.b { grid-column: span 12; min-width: 0; }
{% for n in range(1, 13) %}.s{{ n }} { grid-column: span {{ n }}; }
{% endfor %}
.right { text-align: right; }
.center { text-align: center; }

.kicker { font-size: calc(var(--u) * .62); letter-spacing: .17em; text-transform: uppercase;
  font-weight: 700; color: var(--brand-mid); }
.title-band { padding: calc(var(--pad) * .9) var(--pad) calc(var(--pad) * .7);
  margin: 0 calc(var(--pad) * -1) 0; background: var(--band-bg); color: var(--band-ink); }
.title-band .kicker { color: var(--band-kicker); }
h1 { font-size: calc(var(--u) * 2.35); line-height: 1.07; letter-spacing: -.023em;
  font-weight: 700; margin-top: .3em; max-width: 26ch; }
h2 { font-size: calc(var(--u) * 1.22); line-height: 1.2; letter-spacing: -.012em;
  font-weight: 650; }
.standfirst { margin-top: .55em; font-size: calc(var(--u) * .95); line-height: 1.42;
  max-width: 54ch; color: var(--band-sub); }
p.text { font-size: calc(var(--u) * .82); line-height: 1.58; color: var(--ink-body);
  max-width: 62ch; }
.lead-in { font-size: calc(var(--u) * .95); line-height: 1.5; color: var(--ink-2); }

.stat { display: flex; flex-direction: column; justify-content: flex-start; }
.stat .v { font-size: calc(var(--u) * var(--statsize, 3.6)); line-height: .86;
  letter-spacing: -.045em; font-weight: 700; color: var(--accent);
  font-variant-numeric: tabular-nums; }
.stat .l { margin-top: .45em; font-size: calc(var(--u) * .78); line-height: 1.32;
  color: var(--ink-2); max-width: 22ch; font-weight: 600; }
.stat .q { margin-top: .4em; font-size: calc(var(--u) * .62); line-height: 1.4;
  color: var(--ink-muted); max-width: 30ch; }

.units { display: flex; flex-wrap: wrap; gap: calc(var(--u) * .16); }
.units i { display: block; width: calc(var(--u) * var(--dot, .42));
  height: calc(var(--u) * var(--dot, .42)); background: var(--muted-mark);
  border-radius: var(--dot-radius, 50%); }
.units i.on { background: var(--mark, var(--brand-mid)); }
.units i.alt { background: var(--muted-mark); }
.unitwrap .cap { margin-top: .6em; font-size: calc(var(--u) * .64); line-height: 1.4;
  color: var(--ink-muted); }
.unitwrap .head { font-size: calc(var(--u) * .78); font-weight: 650; color: var(--ink-2);
  margin-bottom: .55em; }
.unitwrap .big { font-size: calc(var(--u) * 1.5); font-weight: 700; color: var(--accent);
  letter-spacing: -.03em; }

.barstrip { display: grid; gap: calc(var(--u) * .34); }
.barstrip .row { display: grid; grid-template-columns: var(--lab, 11em) 1fr auto;
  align-items: center; gap: .8em; font-size: calc(var(--u) * .68); color: var(--ink-2); }
.barstrip .track { height: calc(var(--u) * .66); background: var(--no-data);
  position: relative; }
.barstrip .fill { position: absolute; inset: 0 auto 0 0; background: var(--brand-mid); }
.barstrip .fill.accent { background: var(--accent); }
.barstrip .num { font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; }

.compare { display: flex; gap: calc(var(--gap) * 1.2); align-items: flex-end; }
.compare > div { flex: 1; min-width: 0; }
.compare .v { font-size: calc(var(--u) * 2.1); font-weight: 700; line-height: .95;
  letter-spacing: -.035em; color: var(--brand-mid); font-variant-numeric: tabular-nums; }
.compare .v.muted { color: var(--ink-muted); }
.compare .v.accent { color: var(--accent); }
.compare .k { margin-top: .4em; font-size: calc(var(--u) * .64); color: var(--ink-2);
  line-height: 1.3; }

.change { display: flex; align-items: center; gap: calc(var(--u) * .7); }
.change .side { font-size: calc(var(--u) * 1.65); font-weight: 700; line-height: 1;
  letter-spacing: -.03em; font-variant-numeric: tabular-nums; }
.change .from { color: var(--ink-muted); }
.change .to { color: var(--accent); }
.change .arrow { flex: 1; height: calc(var(--u) * .16); background: var(--rule-strong);
  position: relative; min-width: calc(var(--u) * 1.6); }
.change .arrow::after { content: ""; position: absolute; right: 0; top: 50%;
  transform: translateY(-50%); border-left: calc(var(--u) * .5) solid var(--rule-strong);
  border-top: calc(var(--u) * .3) solid transparent;
  border-bottom: calc(var(--u) * .3) solid transparent; }
.change .caps { display: flex; justify-content: space-between;
  font-size: calc(var(--u) * .6); color: var(--ink-muted); margin-top: .5em; }

figure.fig { margin: 0; }
figure.fig img { display: block; width: 100%; height: auto; }
figure.fig figcaption { margin-top: .55em; font-size: calc(var(--u) * .62);
  line-height: 1.42; color: var(--ink-muted); }
figure.fig .cap-head { color: var(--ink-2); font-weight: 650;
  font-size: calc(var(--u) * .7); display: block; margin-bottom: .2em; }

.note { font-size: calc(var(--u) * .58); line-height: 1.5; color: var(--ink-muted); }
.note b { color: var(--ink-2); font-weight: 650; }
.note p + p { margin-top: .35em; }
hr.rule { border: 0; border-top: 1px solid var(--rule); margin: calc(var(--u) * .3) 0; }
hr.rule.strong { border-top: 3px solid var(--brand-deep); }
.foot { grid-column: span 12; display: flex; justify-content: space-between;
  gap: var(--gap); align-items: baseline; border-top: 1px solid var(--rule);
  padding-top: calc(var(--u) * .5); font-size: calc(var(--u) * .58);
  color: var(--ink-muted); margin-top: auto; }
.foot b { color: var(--ink-2); }
</style></head>
<body><div class="sheet {{ 'flush' if flush else '' }}">
{{ content }}
{% if byline or source %}
<div class="foot"><div>{% if byline %}<b>{{ byline }}</b>{% if byline_role %} · {{ byline_role }}{% endif %}{% endif %}</div>
<div class="right">{{ source }}</div></div>
{% endif %}
</div></body></html>"""


def _e(x):
    return html.escape(str(x)) if x not in (None, "") else ""


def _span(block, default=12):
    return f"s{int(block.get('span', default))}"


# --- Blocks ---------------------------------------------------------------------------

def b_title(b, ctx):
    out = f'<div class="b s12 title-band">'
    if b.get("kicker"):
        out += f'<div class="kicker">{_e(b["kicker"])}</div>'
    out += f'<h1>{b["headline"]}</h1>'
    if b.get("standfirst"):
        out += f'<p class="standfirst">{_e(b["standfirst"])}</p>'
    return out + "</div>"


def b_stat(b, ctx):
    size = b.get("size", 3.6)
    out = (f'<div class="b {_span(b, 4)} stat" style="--statsize:{size}">'
           f'<div class="v">{_e(b["value"])}</div>')
    if b.get("label"):
        out += f'<div class="l">{_e(b["label"])}</div>'
    if b.get("note"):
        out += f'<div class="q">{_e(b["note"])}</div>'
    return out + "</div>"


def b_units(b, ctx):
    """Every observation as one mark. A reader can count the marks, which is the point:
    `174 of 174` is an assertion, a grid with no empty square is a demonstration."""
    total = int(b["total"])
    on = int(b["value"])
    alt = int(b.get("second", 0) or 0)
    cols = int(b.get("columns") or max(10, round(math.sqrt(total * 1.6))))
    dot = b.get("dot", 0.42)
    shape = "0" if b.get("shape") == "square" else "50%"
    marks = []
    for i in range(total):
        cls = "on" if i < on else ("alt" if i < on + alt else "")
        marks.append(f'<i class="{cls}"></i>')
    width = f"calc({cols} * (var(--u) * {dot}) + {cols - 1} * (var(--u) * .16))"
    mark = {"accent": "var(--accent)", "brand": "var(--brand-mid)",
            "deep": "var(--brand-deep)"}.get(b.get("color", "brand"), b.get("color"))
    out = (f'<div class="b {_span(b, 6)} unitwrap" style="--mark:{mark}">')
    if b.get("head"):
        out += f'<div class="head">{_e(b["head"])}</div>'
    if b.get("big"):
        out += f'<div class="big">{_e(b["big"])}</div>'
    out += (f'<div class="units" style="--dot:{dot};--dot-radius:{shape};'
            f'width:{width}">{"".join(marks)}</div>')
    if b.get("caption"):
        out += f'<div class="cap">{_e(b["caption"])}</div>'
    return out + "</div>"


def b_bars(b, ctx):
    rows = _rows_for(b, ctx)
    top = max((abs(float(r["value"])) for r in rows), default=1) or 1
    label_em = b.get("label_width", "11em")
    # The other blocks print their `head`; this one dropped it, so a spec that named
    # its bar strip got an unlabelled chart under the block above it.
    out = f'<div class="b {_span(b, 12)}">'
    if b.get("head"):
        out += f'<h2>{_e(b["head"])}</h2>'
    out += "</div>"
    out += f'<div class="b {_span(b, 12)} barstrip" style="--lab:{label_em}">'
    for r in rows:
        v = float(r["value"])
        pct = abs(v) / top * 100
        accent = " accent" if r.get("accent") or r["label"] == b.get("highlight") else ""
        out += (f'<div class="row"><div>{_e(r["label"])}</div>'
                f'<div class="track"><div class="fill{accent}" '
                f'style="width:{pct:.1f}%"></div></div>'
                f'<div class="num">{_e(r.get("text") or _fmt(v, b))}</div></div>')
    return out + "</div>"


def b_compare(b, ctx):
    cells = ""
    for item in b["items"]:
        cls = " muted" if item.get("muted") else (" accent" if item.get("accent") else "")
        cells += (f'<div><div class="v{cls}">{_e(item["value"])}</div>'
                  f'<div class="k">{_e(item["label"])}</div></div>')
    out = f'<div class="b {_span(b, 12)}">'
    if b.get("head"):
        out += f'<h2>{_e(b["head"])}</h2>'
    out += f'<div class="compare" style="margin-top:.6em">{cells}</div>'
    if b.get("caption"):
        out += f'<div class="note" style="margin-top:.6em">{_e(b["caption"])}</div>'
    return out + "</div>"


def b_change(b, ctx):
    out = f'<div class="b {_span(b, 6)}">'
    if b.get("head"):
        out += f'<h2>{_e(b["head"])}</h2>'
    out += (f'<div class="change" style="margin-top:.6em">'
            f'<div class="side from">{_e(b["from"])}</div>'
            f'<div class="arrow"></div>'
            f'<div class="side to">{_e(b["to"])}</div></div>'
            f'<div class="caps"><span>{_e(b.get("from_label", ""))}</span>'
            f'<span>{_e(b.get("to_label", ""))}</span></div>')
    if b.get("caption"):
        out += f'<div class="note" style="margin-top:.5em">{_e(b["caption"])}</div>'
    return out + "</div>"


def b_chart(b, ctx):
    src = b.get("image") or ctx["figures"].get(b.get("findings"), {}).get("png")
    if not src:
        raise KeyError(f"chart block names {b.get('findings')!r}, which is not one of "
                       f"the figures: {', '.join(ctx['figures']) or 'none'}")
    out = f'<figure class="b {_span(b, 12)} fig"><img src="{_data_uri(src)}" alt="">'
    if b.get("caption") or b.get("head"):
        out += '<figcaption>'
        if b.get("head"):
            out += f'<span class="cap-head">{_e(b["head"])}</span>'
        out += f'{_e(b.get("caption", ""))}</figcaption>'
    return out + "</figure>"


def b_text(b, ctx):
    cls = "lead-in" if b.get("lead") else "text"
    out = f'<div class="b {_span(b, 12)}">'
    if b.get("head"):
        out += f'<h2 style="margin-bottom:.4em">{_e(b["head"])}</h2>'
    for para in ([b["text"]] if isinstance(b.get("text"), str) else b.get("text", [])):
        out += f'<p class="{cls}">{_e(para)}</p>'
    return out + "</div>"


def b_note(b, ctx):
    out = f'<div class="b {_span(b, 12)} note">'
    for item in ([b["text"]] if isinstance(b.get("text"), str) else b.get("text", [])):
        if isinstance(item, (list, tuple)):
            out += f"<p><b>{_e(item[0])}</b> {_e(item[1])}</p>"
        else:
            out += f"<p>{_e(item)}</p>"
    return out + "</div>"


def b_rule(b, ctx):
    strong = " strong" if b.get("strong") else ""
    return f'<hr class="b {_span(b, 12)} rule{strong}">'


def b_space(b, ctx):
    return (f'<div class="b {_span(b, 12)}" '
            f'style="height:calc(var(--u) * {b.get("height", 1)})"></div>')


BLOCKS = {"title": b_title, "stat": b_stat, "units": b_units, "bars": b_bars,
          "compare": b_compare, "change": b_change, "chart": b_chart, "text": b_text,
          "note": b_note, "rule": b_rule, "space": b_space}


# --- Helpers --------------------------------------------------------------------------

def _fmt(v, b):
    d = int(b.get("decimals", 0))
    s = f"{v:,.{d}f}"
    return f"{s}%" if str(b.get("unit", "")).strip() == "%" else s


def _rows_for(b, ctx):
    """Rows for a bar strip: written in the spec, or read from a figure's findings."""
    if b.get("rows"):
        return [{"label": r.get("label", r.get("category")), "value": r["value"],
                 "text": r.get("text"), "accent": r.get("accent")} for r in b["rows"]]
    fig = ctx["figures"].get(b.get("findings"))
    if not fig:
        raise KeyError(f"bars block names {b.get('findings')!r}, which is not one of "
                       f"the figures: {', '.join(ctx['figures']) or 'none'}")
    chart = fig["chart"]
    series = b.get("series") or chart["series"][0]
    rows = [{"label": r["category"], "value": r["values"].get(series)}
            for r in chart["rows"] if r["values"].get(series) is not None]
    if b.get("top"):
        rows = sorted(rows, key=lambda r: -abs(r["value"]))[:int(b["top"])]
    if b.get("order") == "as-is":
        pass
    return rows


def _band_tokens(mode, band):
    if band == "none":
        return {"band-bg": "transparent", "band-ink": "var(--ink)",
                "band-sub": "var(--ink-2)", "band-kicker": "var(--brand-mid)"}
    if band == "tint":
        return {"band-bg": "var(--tint)", "band-ink": "var(--ink)",
                "band-sub": "var(--ink-2)", "band-kicker": "var(--brand-mid)"}
    deep = "var(--brand-deep)" if mode != "dark" else "var(--panel, #0B2E6B)"
    return {"band-bg": deep, "band-ink": "#ffffff", "band-sub": "rgba(255,255,255,.88)",
            "band-kicker": "rgba(255,255,255,.82)"}


def _metrics(spec, size):
    """Canvas and the three numbers every size in the sheet is derived from."""
    if size not in SIZES:
        raise ValueError(f"unknown size {size!r}; have {', '.join(sorted(SIZES))}")
    w, h = SIZES[size]
    base = min(w, h)
    return (w, h,
            round(base / 1080 * 34 * float(spec.get("scale", 1.0)), 2),
            round(base * 0.062 * float(spec.get("padding", 1.0))),
            round(base * 0.028 * float(spec.get("spacing", 1.0))))


def render_html(spec, figures, *, size="poster", mode="light"):
    w, h, unit, pad, gap = _metrics(spec, size)
    ctx = {"figures": figures}
    parts = []
    for i, block in enumerate(spec.get("blocks", [])):
        kind = block.get("kind")
        fn = BLOCKS.get(kind)
        if fn is None:
            raise ValueError(f"block {i + 1}: unknown kind {kind!r}; have "
                             f"{', '.join(sorted(BLOCKS))}")
        parts.append(fn(block, ctx))
    tokens = P.css_variables(mode)
    for k, v in _band_tokens(mode, spec.get("band", "deep")).items():
        tokens += f"  --{k}: {v};\n"
    accent = spec.get("accent") or ("var(--editorial)" if mode != "dark"
                                    else "var(--accent, #E76F51)")
    flush = bool(spec.get("blocks")) and spec["blocks"][0].get("kind") == "title"
    return Template(PAGE).render(
        lang=spec.get("lang", "en"), mode=mode, tokens=tokens, unit=unit, pad=pad,
        gap=gap, w=w, h=h, accent=accent, content="\n".join(parts),
        byline=spec.get("byline", ""), byline_role=spec.get("byline_role", ""),
        source=spec.get("source", ""), flush=flush)


def render(spec, out_dir, figures, *, size=None, mode=None, prefix=None):
    """Write the composition as HTML and as a PNG at the exact pixel size.

    The HTML is kept deliberately: it is the editable original, it opens anywhere, and
    its type and spacing can be adjusted without going back to the data.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    size = size or spec.get("size", "poster")
    mode = mode or spec.get("mode", "light")
    name = prefix or spec.get("id") or "composition"
    w, h, unit, pad, gap = _metrics(spec, size)
    markup = render_html(spec, figures, size=size, mode=mode)
    html_path = out / f"{name}_{size}.html"
    html_path.write_text(markup, encoding="utf-8")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ImportError("Playwright is needed to photograph a composition; the HTML "
                          "was still written") from e
    png_path = out / f"{name}_{size}_{w}x{h}.png"
    fit = bool(spec.get("fit", True))
    with sync_playwright() as pw:
        browser = _browser.launch(pw)
        ctx = browser.new_context(viewport={"width": w, "height": h},
                                  device_scale_factor=int(spec.get("scale_factor", 2)),
                                  color_scheme="light")
        page = ctx.new_page()
        page.set_content(markup, wait_until="load")
        page.wait_for_timeout(140)
        # A composition at a declared size has to be that size. Rather than crop or let
        # it run long, the type and spacing step down until the content fits, which is
        # what a designer does with the same problem.
        scale = 1.0
        for _ in range(6 if fit else 0):
            over = page.evaluate(
                "h => document.querySelector('.sheet').scrollHeight / h", h)
            if over <= 1.004:
                break
            scale *= max(0.72, (1 / over) ** 0.62)
            page.evaluate(
                "s => { const r = document.querySelector('.sheet').style;"
                " r.setProperty('--u', (%f * s) + 'px');"
                " r.setProperty('--pad', (%d * s) + 'px');"
                " r.setProperty('--gap', (%d * s) + 'px'); }"
                % (unit, pad, gap), scale)
            page.wait_for_timeout(90)
        remaining = page.evaluate(
            "h => document.querySelector('.sheet').scrollHeight - h", h)
        if fit and remaining > 2:
            print(f"    {name} {size}: content still {remaining}px over at "
                  f"{scale:.2f} scale; the page will be taller than {h}px")
        page.locator(".sheet").screenshot(path=str(png_path))
        markup = page.content()
        ctx.close()
        browser.close()
    html_path.write_text(markup, encoding="utf-8")
    (out / f"{name}_spec.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return [png_path, html_path]


def render_set(spec, out_dir, figures):
    """One composition at several sizes, each re-laid out rather than rescaled."""
    out = Path(out_dir)
    written = []
    for variant in spec.get("sizes") or [spec.get("size", "poster")]:
        if isinstance(variant, str):
            variant = {"size": variant}
        merged = {**spec, **{k: v for k, v in variant.items() if k != "blocks"}}
        if variant.get("blocks"):
            merged["blocks"] = variant["blocks"]
        written += render(merged, out, figures, size=variant["size"],
                          mode=variant.get("mode", spec.get("mode", "light")),
                          prefix=spec.get("id", "composition"))
    pngs = [p for p in written if p.suffix == ".png"]
    if len(pngs) > 1:
        written.append(contact_sheet(pngs, out / "_contact.png",
                                     per_row=min(len(pngs), 4)))
    return written
