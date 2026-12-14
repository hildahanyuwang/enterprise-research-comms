"""The social assets as they will actually be seen.

A card looks finished in a folder and wrong in a feed. The crop is different, the copy
runs under it rather than beside it, the first two lines are all anyone reads, and a
square that was composed at 1080 is shown at 500 on a phone. The point of this page is
to find that out before posting rather than after.

It is one file. Every image is inlined, so it can be attached to an email and opened
from a disk by someone who will not clone anything.

Nothing is posted and nothing is sent. The frames are drawn here from the assets the
run produced, and the platform names are used only to say which proportions each frame
is imitating.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from jinja2 import Template

from .. import palette as P
from .visuals import _data_uri

PAGE = """<!DOCTYPE html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{{ title }} — social preview</title>
<style>
:root {
{{ tokens }}
  --frame: #e3e6ea;
}
* { box-sizing: border-box; margin: 0; }
body { background: #eef1f4; color: var(--ink-body);
  font: 15px/1.6 "Open Sans","Segoe UI",system-ui,Arial,sans-serif;
  -webkit-font-smoothing: antialiased; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 1.4rem; }
header { background: var(--brand-deep); color: #fff; padding: 2.6rem 0 2.2rem; }
header .kicker { font-size: .7rem; letter-spacing: .18em; text-transform: uppercase;
  font-weight: 700; color: rgba(255,255,255,.78); }
header h1 { font-size: clamp(1.5rem, 1.1rem + 1.4vw, 2.1rem); line-height: 1.12;
  font-weight: 700; letter-spacing: -.02em; margin: .45rem 0 .6rem; max-width: 28ch; }
header p { font-size: .95rem; color: rgba(255,255,255,.9); max-width: 60ch; }
main { padding: 2.2rem 0 3rem; }
h2 { font-size: 1.15rem; font-weight: 700; color: var(--ink); margin: 2.2rem 0 .2rem;
  border-bottom: 2px solid var(--brand-deep); padding-bottom: .4rem; }
h2:first-of-type { margin-top: 0; }
.hint { font-size: .82rem; color: var(--ink-muted); margin: .5rem 0 1.1rem;
  max-width: 70ch; }
.row { display: flex; flex-wrap: wrap; gap: 1.6rem; align-items: flex-start; }

.post { width: 520px; max-width: 100%; background: #fff; border: 1px solid var(--frame);
  border-radius: 8px; overflow: hidden; }
.post .top { display: flex; gap: .7rem; align-items: center; padding: .85rem 1rem .5rem; }
.post .ava { width: 44px; height: 44px; border-radius: 50%; background: var(--brand-deep);
  color: #fff; display: grid; place-items: center; font-weight: 700; font-size: .95rem;
  flex: none; }
.post .who b { display: block; font-size: .9rem; color: var(--ink); }
.post .who span { font-size: .76rem; color: var(--ink-muted); }
.post .copy { padding: .2rem 1rem .8rem; font-size: .9rem; line-height: 1.5;
  white-space: pre-wrap; }
.post .copy .fold { color: var(--ink-muted); }
.post img { display: block; width: 100%; height: auto; background: var(--plane); }
.post .bar { display: flex; gap: 1.2rem; padding: .6rem 1rem; border-top: 1px solid var(--frame);
  font-size: .78rem; color: var(--ink-muted); }
.post.square { width: 420px; }
.post.square .copy { order: 2; }

.phone { width: 390px; max-width: 100%; border: 10px solid #15181c; border-radius: 26px;
  overflow: hidden; background: #fff; }
.phone .inbox { background: var(--plane); padding: .7rem .9rem; border-bottom: 1px solid var(--frame); }
.phone .inbox b { display: block; font-size: .84rem; color: var(--ink); }
.phone .inbox span { font-size: .76rem; color: var(--ink-muted); }
.phone .body { height: 560px; overflow: auto; }
.phone .body iframe { width: 100%; height: 1400px; border: 0; }

.swipe { display: flex; gap: .8rem; overflow-x: auto; padding-bottom: .8rem; }
.swipe figure { margin: 0; flex: none; width: 260px; }
.swipe img { display: block; width: 100%; height: auto; border: 1px solid var(--frame);
  background: #fff; }
.swipe figcaption { font-size: .72rem; color: var(--ink-muted); margin-top: .35rem; }
.dots { display: flex; gap: .3rem; margin-top: .5rem; }
.dots i { width: 6px; height: 6px; border-radius: 50%; background: var(--rule-strong); }
.dots i.on { background: var(--brand-deep); }

.specs { font-size: .78rem; color: var(--ink-muted); margin-top: .5rem; }
.copyblock { background: #fff; border: 1px solid var(--frame); border-left: 3px solid var(--brand-mid);
  padding: .9rem 1.1rem; font-size: .86rem; line-height: 1.55; white-space: pre-wrap;
  max-width: 62ch; }
.copyblock b { color: var(--ink); }
footer { background: var(--brand-deep); color: rgba(255,255,255,.8); font-size: .78rem;
  padding: 1.5rem 0; margin-top: 2.5rem; }
@media print { body { background: #fff; } .phone .body { height: auto; } }
</style></head>
<body>
<header><div class="wrap">
  <div class="kicker">Social preview · nothing posted</div>
  <h1>{{ title }}</h1>
  <p>Each frame below imitates the proportions a platform uses, so the crop and the
     first two lines of copy can be judged before anything goes out. Composed locally
     from the assets this run produced.</p>
</div></header>
<main><div class="wrap">
{{ content }}
</div></main>
<footer><div class="wrap">{{ footer }}</div></footer>
</body></html>"""


def _e(x):
    return html.escape(str(x or ""))


def _fold(text, chars=180):
    """Feeds cut the copy. Show where."""
    text = (text or "").strip()
    if len(text) <= chars:
        return _e(text)
    head, tail = text[:chars], text[chars:]
    return _e(head) + '<span class="fold">' + _e(tail) + "</span>"


def _post(image, copy, *, who, role, when, note="", square=False):
    cls = "post square" if square else "post"
    initials = "".join(w[0] for w in who.split()[:2]).upper() or "·"
    img = f'<img src="{_data_uri(image)}" alt="">' if image else ""
    return (f'<div class="{cls}"><div class="top"><div class="ava">{_e(initials)}</div>'
            f'<div class="who"><b>{_e(who)}</b><span>{_e(role)} · {_e(when)}</span></div>'
            f'</div><div class="copy">{_fold(copy)}</div>{img}'
            f'<div class="bar"><span>Like</span><span>Comment</span><span>Repost</span>'
            f'<span>Send</span></div></div>'
            + (f'<p class="specs">{_e(note)}</p>' if note else ""))


def build(spec, out_dir, assets) -> dict:
    """`assets` is what the run produced, keyed by product."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    who = spec.get("byline", "Author")
    role = spec.get("byline_role", "")
    when = spec.get("date", "now")
    parts = []

    cards = assets.get("cards", {})
    if cards.get("link") or cards.get("square"):
        parts.append("<h2>Feed post</h2>")
        parts.append('<p class="hint">A link-shaped card runs 1200 by 627 and is cropped '
                     'on some clients; a square survives every crop. The copy is cut at '
                     'about 180 characters before a reader has to press "see more", and '
                     'the grey text is what sits past the fold.</p>')
        row = []
        if cards.get("link"):
            row.append(_post(cards["link"], spec.get("post", ""), who=who, role=role,
                             when=when, note="Link card · 1200 × 627"))
        if cards.get("square"):
            row.append(_post(cards["square"], spec.get("post", ""), who=who, role=role,
                             when=when, note="Square · 1080 × 1080", square=True))
        parts.append(f'<div class="row">{"".join(row)}</div>')

    frames = assets.get("carousel", [])
    if frames:
        parts.append("<h2>Carousel</h2>")
        parts.append('<p class="hint">Readers swipe until a frame stops being worth the '
                     'swipe. Frame one has to earn frame two.</p>')
        figs = "".join(
            f'<figure><img src="{_data_uri(f)}" alt="">'
            f'<figcaption>{i + 1} / {len(frames)}</figcaption></figure>'
            for i, f in enumerate(frames))
        dots = "".join(f'<i class="{"on" if i == 0 else ""}"></i>'
                       for i in range(len(frames)))
        parts.append(f'<div class="swipe">{figs}</div><div class="dots">{dots}</div>')

    info = assets.get("infographic", {})
    if info:
        parts.append("<h2>Infographic, by format</h2>")
        parts.append('<p class="hint">Each of these was laid out again for its canvas '
                     'rather than rescaled, so the headline and the block set differ.</p>')
        figs = "".join(
            f'<figure style="width:300px"><img src="{_data_uri(p)}" alt="">'
            f'<figcaption>{_e(name)}</figcaption></figure>'
            for name, p in info.items())
        parts.append(f'<div class="swipe">{figs}</div>')

    letter = assets.get("newsletter")
    if letter and Path(letter).exists():
        body = Path(letter).read_text(encoding="utf-8")
        srcdoc = html.escape(body, quote=True)
        parts.append("<h2>Newsletter, on a phone</h2>")
        parts.append('<p class="hint">The subject line and the first line of the '
                     'preheader are the whole of what most people see.</p>')
        parts.append(
            f'<div class="phone"><div class="inbox"><b>{_e(spec.get("subject", ""))}</b>'
            f'<span>{_e(spec.get("preheader", ""))}</span></div>'
            f'<div class="body"><iframe srcdoc="{srcdoc}" title="newsletter"></iframe>'
            f"</div></div>")

    if spec.get("post") or spec.get("alt_text"):
        parts.append("<h2>Copy to paste</h2>")
        if spec.get("post"):
            parts.append(f'<div class="copyblock"><b>Post</b>\n\n{_e(spec["post"])}</div>')
        if spec.get("alt_text"):
            parts.append('<p class="hint">Alternative text. A figure without it is a '
                         'figure some readers do not get.</p>')
            for key, text in spec["alt_text"].items():
                parts.append(f'<div class="copyblock"><b>{_e(key)}</b>\n\n{_e(text)}</div>')

    page = Template(PAGE).render(
        lang=spec.get("lang", "en"), tokens=P.css_variables("light"),
        title=spec.get("title", "Social preview"), content="\n".join(parts),
        footer=spec.get("footer", "Composed locally. Nothing was posted or sent."))
    path = out / f"{spec.get('id', 'social')}_preview.html"
    path.write_text(page, encoding="utf-8")
    return {"html": path, "bytes": path.stat().st_size}


def collect(products_dir) -> dict:
    """Find the assets a run produced, in the shape `build` wants."""
    root = Path(products_dir)
    out = {}
    cards = root / "cards"
    if cards.exists():
        found = {}
        for p in sorted(cards.glob("card_*.png")):
            for key in ("link", "square", "portrait"):
                if f"_{key}_" in p.name:
                    found[key] = p
        if found:
            out["cards"] = found
    car = root / "carousel"
    if car.exists():
        out["carousel"] = sorted(p for p in car.glob("page_*.png"))
    info = root / "infographic"
    if info.exists():
        shots = {}
        for p in sorted(info.glob("*_*x*.png")):
            label = p.stem.split("_")[-2] if "_" in p.stem else p.stem
            shots[f"{label} · {p.stem.split('_')[-1]}"] = p
        if shots:
            out["infographic"] = shots
    letter = root / "newsletter" / "newsletter.html"
    if letter.exists():
        out["newsletter"] = letter
    return out
