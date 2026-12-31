"""Collect what was produced into a folder someone can actually use.

A production run leaves files in the shape the tools wrote them: a figure folder per
figure, a product folder per product, intermediate frames, a source markdown the
publication builder needed. That is the right shape for the machine and the wrong shape
for a person opening it a week later, or for an editor who was sent a link and wants
the Word file.

So this step makes a second, flat tree: the documents where documents go, the images
where images go, the data beside them, and one page that shows what exists and opens
each thing. Nothing is recomputed. Files are copied, so the run folder stays intact as
the record of how they were made.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import unquote

from .. import palette as P

# What a reader asks for, in the order they ask for it.
SECTIONS = [
    ("article", "Research article", "The full piece, for the web and for print."),
    ("brief", "Research brief", "Two pages: the finding, the figure, the method."),
    ("story", "Interactive story",
     "One file. Open it from this folder with no network; it scrolls, and the graphic "
     "reorganises itself at each step."),
    ("infographic", "Infographic",
     "A designed composition, laid out again for each size rather than rescaled."),
    ("newsletter", "Newsletter", "An email edition, in HTML and plain text."),
    ("cards", "Social cards", "One image per feed size, each carrying the figure."),
    ("carousel", "Carousel", "A sequence that holds one idea per frame."),
    ("preview", "Social preview",
     "The cards, the carousel and the newsletter in feed-shaped frames. One file, for "
     "sending to someone who will open it from a disk."),
    ("video", "Animated figure", "The same figure, revealed. MP4 and GIF."),
    ("slides", "Slide deck", "A PPTX to edit before the meeting."),
    ("release", "Release portal", "Coverage, geography and the record behind it."),
]
DOC_EXT = {".pdf", ".docx", ".html", ".txt", ".md", ".pptx"}
IMG_EXT = {".png", ".jpg", ".webp"}
DATA_EXT = {".csv", ".json", ".svg"}
HIDDEN = ("_frames", "_bare_", "_chart_", "_source.md")


def _is_internal(path: Path) -> bool:
    return any(h in str(path) for h in HIDDEN)


def gather(run_dir, exclude=()) -> dict:
    """Every product file worth handing to someone, grouped by product.

    `exclude` holds substrings of the path relative to the products folder. It exists
    for a publication that is a selection rather than everything: a portfolio, or a
    folder sent to someone who should not be handed the working frames.
    """
    run = Path(run_dir)
    products = run / "products"
    found = {}
    if not products.exists():
        return found
    for folder in sorted(p for p in products.iterdir() if p.is_dir()):
        files = [f for f in sorted(folder.rglob("*"))
                 if f.is_file() and not _is_internal(f)
                 and not any(s in f.relative_to(products).as_posix() for s in exclude)]
        if files:
            found[folder.name] = files
    return found


def figures(run_dir) -> dict:
    run = Path(run_dir) / "figures"
    out = {}
    if not run.exists():
        return out
    for folder in sorted(p for p in run.iterdir() if p.is_dir()):
        png = folder / "chart.png"
        if png.exists():
            findings = json.loads((folder / "findings.json").read_text(encoding="utf-8"))
            chart = findings["charts"][0]
            out[folder.name] = {
                "png": png, "svg": folder / "chart.svg",
                "csv": folder / "calculations.csv",
                "findings": folder / "findings.json",
                "title": chart.get("title") or folder.name,
                "subtitle": chart.get("subtitle", ""),
                "footer": chart.get("footer", []),
                "type": chart.get("type", ""),
            }
    return out


LOCAL_REF = re.compile(r"""(?:href|src)\s*=\s*["']([^"':#][^"'>]*)["']""", re.I)


def _companions(src: Path, dest_dir: Path) -> list[Path]:
    """Copy whatever an HTML document links to beside it, from its own folder.

    The flat tree sends documents one way and images another, which is right for a
    reader browsing the folder and wrong for the document: an article offering
    "Download the chart (PNG)" linked to a file that had been routed to assets/, and
    the link 404ed on the published page while the page itself looked fine.
    """
    if src.suffix.lower() not in {".html", ".htm"}:
        return []
    text = src.read_text(encoding="utf-8", errors="ignore")
    out = []
    for ref in dict.fromkeys(LOCAL_REF.findall(text)):
        name = unquote(ref.split("#")[0].split("?")[0])
        if not name or "/" in name or "\\" in name:
            continue
        beside = src.parent / name
        if beside.exists() and beside.is_file():
            out.append(_copy(beside, dest_dir))
    return out


def _copy(src: Path, dest_dir: Path, name=None) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / (name or src.name)
    if dest.exists() and dest.stat().st_size == src.stat().st_size:
        return dest
    shutil.copy2(src, dest)
    return dest


CSS = """
:root {{
  --page: {page}; --ink: {ink}; --ink-2: {ink2}; --muted: {muted};
  --rule: {rule}; --tint: {tint}; --brand: {brand}; --deep: {deep};
  --link: {link}; --accent: {accent};
}}
* {{ box-sizing: border-box; margin: 0; }}
body {{ background: var(--page); color: var(--ink);
  font: 16px/1.6 "Open Sans","Segoe UI",system-ui,Arial,sans-serif; }}
a {{ color: var(--link); }}
.band {{ background: linear-gradient(100deg, var(--brand) 0%, var(--deep) 100%);
  color: #fff; padding: 2.6rem 0 2.9rem; }}
.wrap {{ max-width: 1120px; margin: 0 auto; padding: 0 1.6rem; }}
.kicker {{ font-size: .72rem; letter-spacing: .18em; text-transform: uppercase;
  font-weight: 700; opacity: .85; }}
.band h1 {{ font-size: clamp(1.8rem, 1.1rem + 2.2vw, 2.7rem); line-height: 1.12;
  font-weight: 700; letter-spacing: -.02em; margin: .55rem 0 .7rem; max-width: 24ch; }}
.band p {{ max-width: 62ch; font-size: 1.05rem; line-height: 1.5; opacity: .93; }}
.band .meta {{ margin-top: 1.2rem; font-size: .83rem; opacity: .8; }}
main {{ padding: 2.6rem 0 4rem; }}
section {{ margin-bottom: 3rem; }}
h2 {{ font-size: 1.35rem; font-weight: 700; letter-spacing: -.01em;
  padding-bottom: .5rem; border-bottom: 2px solid var(--deep); }}
h2 + p.lede {{ margin-top: .7rem; color: var(--ink-2); max-width: 66ch; }}
.grid {{ display: grid; gap: 1.1rem; margin-top: 1.2rem;
  grid-template-columns: repeat(auto-fill, minmax(255px, 1fr)); }}
.card {{ border: 1px solid var(--rule); border-top: 3px solid var(--brand);
  background: #fff; padding: 1rem 1.1rem 1.1rem; }}
.card .type {{ font-size: .68rem; letter-spacing: .1em; text-transform: uppercase;
  font-weight: 700; color: var(--brand); }}
.card h3 {{ font-size: 1rem; font-weight: 700; margin: .35rem 0 .3rem;
  line-height: 1.3; }}
.card p {{ font-size: .83rem; color: var(--muted); }}
.card ul {{ list-style: none; margin: .6rem 0 0; padding: 0; }}
.card li {{ padding: .22rem 0; font-size: .87rem; border-top: 1px solid var(--rule); }}
.card li:first-child {{ border-top: 0; }}
.size {{ color: var(--muted); font-size: .76rem; }}
figure {{ margin: 1.4rem 0 0; }}
figure img {{ display: block; width: 100%; height: auto; border: 1px solid var(--rule); }}
figcaption {{ margin-top: .5rem; font-size: .83rem; color: var(--muted);
  line-height: 1.5; }}
figcaption b {{ color: var(--ink); font-weight: 700; }}
.figrow {{ display: grid; gap: 1.6rem; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); }}
/* `align-items: start` matters: a grid row stretches to its tallest item, and a
   tinted link that stretches shows a block of empty colour under every short image. */
.gallery {{ display: grid; gap: .9rem; align-items: start;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); }}
.gallery a {{ display: block; border: 1px solid var(--rule); background: var(--page); }}
.gallery img {{ display: block; width: 100%; height: auto; }}
.sourcebox {{ border-top: 2px solid var(--deep); padding-top: .9rem;
  font-size: .84rem; color: var(--ink-2); max-width: 78ch; }}
.sourcebox p {{ margin-bottom: .45rem; }}
footer {{ background: var(--deep); color: #dce7f3; padding: 1.8rem 0;
  font-size: .8rem; }}
footer a {{ color: #cfe0f2; }}
@media print {{
  .band {{ background: none; color: var(--ink); }}
  .gallery, .card {{ break-inside: avoid; }}
}}
"""


def _css():
    return CSS.format(page=P.PAGE, ink=P.INK, ink2=P.INK_2, muted=P.INK_MUTED,
                      rule=P.RULE, tint=P.TINT, brand=P.BRAND_MID, deep=P.BRAND_DEEP,
                      link=P.LINK, accent=P.EDITORIAL)


def _e(x):
    return html.escape(str(x or ""))


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _dimensions(path: Path) -> str:
    """width and height attributes, so nothing reflows and nothing is stretched."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            return f' width="{im.width}" height="{im.height}"'
    except Exception:                                            # noqa: BLE001
        return ""


def _size(path: Path) -> str:
    n = path.stat().st_size
    return f"{n / 1_048_576:.1f} MB" if n >= 1_048_576 else f"{n / 1024:.0f} KB"


def publication_page(plan, run_dir, out_dir=None, exclude=()) -> Path:
    """The page that shows what was made and opens each piece."""
    run = Path(run_dir)
    out = Path(out_dir or run / "publication")
    # Built fresh each time. A product renamed or dropped between runs would otherwise
    # stay in the folder and be handed to someone as current.
    if (out / "manifest.json").exists():
        for name in ("documents", "assets", "figures"):
            shutil.rmtree(out / name, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    figs = figures(run)
    products = gather(run, exclude)

    parts = [f"<!DOCTYPE html>\n<html lang=\"{_e(plan.meta.get('language', 'en'))}\">",
             "<head><meta charset=\"utf-8\">",
             "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
             "<meta name=\"color-scheme\" content=\"light\">",
             f"<title>{_e(plan.title)}</title>",
             f"<style>{_css()}</style></head><body>"]

    parts.append('<div class="band"><div class="wrap">')
    if plan.meta.get("kicker"):
        parts.append(f'<p class="kicker">{_e(plan.meta["kicker"])}</p>')
    parts.append(f"<h1>{_e(plan.title)}</h1>")
    if plan.meta.get("standfirst"):
        parts.append(f"<p>{_e(plan.meta['standfirst'])}</p>")
    # `audience` is a production note. It tells whoever is writing who the piece is
    # for, and it has no business on the page the reader opens.
    meta_bits = [plan.meta.get("byline"), plan.meta.get("date")]
    parts.append('<p class="meta">'
                 + _e(" · ".join(b for b in meta_bits if b)) + "</p>")
    parts.append("</div></div><main><div class=\"wrap\">")

    # --- figures -----------------------------------------------------------------
    if figs:
        parts.append("<section><h2>Figures</h2>")
        parts.append('<p class="lede">Each figure was computed once. Every product on '
                     'this page draws the same numbers from the same file.</p>')
        parts.append('<div class="figrow">')
        for fid, f in figs.items():
            # Every figure writes `chart.png` in its own folder. Flattened into one
            # place they have to be renamed, or each one overwrites the last.
            img = _copy(f["png"], out / "figures", f"{fid}.png")
            links = []
            for key, label, ext in (("svg", "SVG", ".svg"),
                                    ("csv", "Data (CSV)", ".csv"),
                                    ("findings", "findings.json", ".findings.json")):
                if f[key].exists():
                    copied = _copy(f[key], out / "figures", f"{fid}{ext}")
                    links.append(f'<a href="{_rel(copied, out)}">{label}</a>')
            parts.append(
                f'<figure><img src="{_rel(img, out)}" alt="{_e(f["title"])}"'
                f'{_dimensions(img)}>'
                f'<figcaption><b>{_e(f["title"])}</b>'
                + (f'<br>{_e(f["subtitle"])}' if f["subtitle"] else "")
                + "".join(f"<br>{_e(line)}" for line in f["footer"])
                + ("<br>" + " · ".join(links) if links else "")
                + "</figcaption></figure>")
        parts.append("</div></section>")

    # --- documents and assets -----------------------------------------------------
    cards, galleries = [], []
    for key, heading, blurb in SECTIONS:
        files = products.get(key)
        if not files:
            continue
        docs = [f for f in files if f.suffix.lower() in DOC_EXT]
        imgs = [f for f in files if f.suffix.lower() in IMG_EXT]
        data = [f for f in files if f.suffix.lower() in DATA_EXT]
        media = [f for f in files if f.suffix.lower() in {".mp4", ".gif"}]
        items = []
        for f in docs + data + media:
            # Routed per file, not per product: a story is an HTML document whose
            # stills are images, and they belong in different places.
            copied = _copy(f, out / ("documents" if f.suffix.lower() in DOC_EXT
                                     else "assets") / key)
            _companions(f, copied.parent)
            items.append(f'<li><a href="{_rel(copied, out)}">{_e(f.name)}</a> '
                         f'<span class="size">{_size(f)}</span></li>')
        cards.append(
            f'<div class="card"><p class="type">{_e(key)}</p>'
            f"<h3>{_e(heading)}</h3><p>{_e(blurb)}</p>"
            + (f"<ul>{''.join(items)}</ul>" if items else "")
            + "</div>")
        if imgs:
            thumbs = []
            for f in imgs:
                copied = _copy(f, out / "assets" / key)
                thumbs.append(
                    f'<a href="{_rel(copied, out)}">'
                    f'<img src="{_rel(copied, out)}" alt="{_e(f.stem)}"'
                    f'{_dimensions(copied)} loading="lazy"></a>')
            galleries.append((heading, thumbs))

    if cards:
        parts.append("<section><h2>Products</h2>")
        parts.append('<p class="lede">Each file is the finished thing, not a preview '
                     'of one.</p>')
        parts.append(f'<div class="grid">{"".join(cards)}</div></section>')

    for heading, thumbs in galleries:
        parts.append(f"<section><h2>{_e(heading)}</h2>"
                     f'<div class="gallery">{"".join(thumbs)}</div></section>')

    # --- method and source ---------------------------------------------------------
    parts.append('<section><div class="sourcebox">')
    if plan.meta.get("source"):
        parts.append(f"<p><b>Source.</b> {_e(plan.meta['source'])}"
                     + (f" Accessed {_e(plan.meta['access_date'])}."
                        if plan.meta.get("access_date") else "") + "</p>")
    if plan.meta.get("methodology"):
        parts.append(f"<p><b>Method.</b> {_e(plan.meta['methodology'])}</p>")
    if plan.meta.get("limitations"):
        parts.append(f"<p><b>Limitations.</b> {_e(plan.meta['limitations'])}</p>")
    parts.append("<p>Figures were drawn from the published values by the author. "
                 "Every number on this page is traceable to the calculations file "
                 "beside its figure.</p>")
    parts.append("</div></section>")

    parts.append("</div></main>")
    byline = plan.meta.get("byline", "")
    parts.append('<footer><div class="wrap">'
                 + (f"Produced by {_e(byline)}. " if byline else "")
                 + "Built with the Enterprise Research Communications Toolkit. "
                   "Independently produced; not a publication of any institution named "
                   "as a data source.</div></footer>")
    parts.append("</body></html>")

    page = out / "index.html"
    page.write_text("\n".join(parts), encoding="utf-8")
    return page


def assemble(plan, run_dir, out_dir=None, exclude=()) -> dict:
    """Copy the products into a flat publication folder and index them."""
    run = Path(run_dir)
    out = Path(out_dir or run / "publication")
    page = publication_page(plan, run, out, exclude)
    files = sorted(p for p in out.rglob("*") if p.is_file())
    manifest = {
        "title": plan.title,
        # Relative, so the folder can be moved, zipped or published without carrying
        # one machine's directory layout with it.
        "page": _rel(page, out),
        "folder": out.name,
        "files": [{"path": _rel(p, out), "bytes": p.stat().st_size} for p in files],
        "bytes": sum(p.stat().st_size for p in files),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    readme = [f"# {plan.title}", "",
              "Open `index.html` for everything in this folder.", ""]
    for section in sorted({p.parent.relative_to(out).as_posix() for p in files
                           if p.parent != out}):
        readme.append(f"- `{section}/`")
    readme += ["", "Produced with the Enterprise Research Communications Toolkit.",
               "The run folder beside this one holds the calculations, the findings",
               "files and the manifest that records how each file was made.", ""]
    (out / "README.md").write_text("\n".join(readme), encoding="utf-8")
    return manifest
