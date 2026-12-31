"""Build the public page from an allowlist.

The toolkit's own `comms assemble` writes an index of everything a run produced. That
is the right behaviour for someone who just ran it and wants their files. It is the
wrong behaviour for a portfolio, where the question is not "what exists" but "what is
worth someone's attention", and where a product added next month should not appear in
public because it happened to build.

So the public page is generated from `docs/featured.json` and nothing else. A product
reaches the page by being named. One that is held back is named too, with the reason,
and the build checks it was still produced: a product withheld and a product broken
must not look the same from outside.

    python tools/build_site.py            # stage docs/ and write docs/index.html
    python tools/build_site.py --check    # verify the allowlist, write nothing
    python tools/build_site.py --verify   # is the committed page this build's page?
    python tools/build_site.py --no-thumbs

Thumbnails of the two HTML products are photographed with a local browser when one is
available. Without it the committed thumbnails are kept, and the build says so.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PUBLICATION = ROOT / "examples/prices/publication"
RUN_PRODUCTS = ROOT / "examples/prices/run/products"
SPEC = DOCS / "featured.json"

# Product folder names in the run, so `withheld` can be checked against reality.
PRODUCT_DIR = {"article_pdf": "article", "infographic_square": "infographic",
               "cards": "cards", "carousel": "carousel", "newsletter": "newsletter",
               "preview": "preview", "slides": "slides"}


def load_spec():
    if not SPEC.exists():
        sys.exit(f"ERROR: no allowlist at {SPEC}")
    return json.loads(SPEC.read_text(encoding="utf-8"))


# --- staging -------------------------------------------------------------------------

def stage(spec, problems):
    """Assemble the publication straight into docs/example, minus what is excluded.

    Assembling with an exclusion list rather than copying everything and then deleting
    means the catalogue page is generated against what is actually there. Deleting
    afterwards leaves an index pointing at files that are gone.
    """
    from erct.comms.assemble import assemble
    from erct.comms.brief import Plan

    brief = ROOT / "examples/prices/PRODUCTION_BRIEF.md"
    run = ROOT / "examples/prices/run"
    if not (run / "products").exists():
        problems.append(f"no run at {run}; `comms run` the example first")
        return 0
    dest = DOCS / "example"
    shutil.rmtree(dest, ignore_errors=True)
    manifest = assemble(Plan(brief), run, dest,
                        exclude=tuple(spec.get("exclude_from_catalogue", [])))

    # A fallback thumbnail for when no browser is available. It must not overwrite the
    # framed shot, which is better and which `shoot_thumbs` owns.
    frame = run / "products/story/prices-story_1280_scene04.png"
    thumb = DOCS / "thumbs/story.png"
    if frame.exists() and not thumb.exists():
        thumb.parent.mkdir(exist_ok=True)
        shutil.copy2(frame, thumb)
    (DOCS / ".nojekyll").touch()
    return len(manifest["files"])


def render_hero_variants(spec, problems):
    """A second rendering of the hero figure, composed for a narrow column.

    A chart made for a 1280px page and then scaled to 358px is not a small chart; it is
    an unreadable one. The findings file is the figure, so the figure can simply be
    drawn again at the width it will be read at. That is the whole argument for keeping
    numbers in a findings file rather than in an image.
    """
    fid = spec["case"]["hero"].get("findings")
    if not fid:
        return None
    findings = ROOT / f"examples/prices/run/figures/{fid}/findings.json"
    if not findings.exists():
        problems.append(f"hero variant: no findings at {findings}")
        return None
    from erct.charts import static
    from erct.contract import load_findings
    chart = load_findings(findings)["charts"][0]
    out = DOCS / "thumbs"
    out.mkdir(exist_ok=True)
    # Two renderings, one per column the figure is read in. The page gives the hero
    # about 30rem beside the headline and the full width of a phone below it, and a
    # figure drawn at 7.5in for either is type at a third of the size it was set in.
    made = []
    for name, width in (("hero_wide", 5.1), ("hero_narrow", 4.3)):
        png, _svg = static.render(chart, out / f"_{name}", width=width, dpi=220)
        target = out / f"{name}.png"
        shutil.copy2(png, target)
        shutil.rmtree(out / f"_{name}", ignore_errors=True)
        made.append(target)
    return made


def shoot_thumbs(spec, problems, studio_url=None):
    """Photograph the two HTML products, so a card shows the thing it opens."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        problems.append("Playwright is not installed; kept the committed thumbnails")
        return []
    # Framed on the content, not on the viewport. A screenshot of the whole window is
    # mostly the margin either side of a reading column, which makes a thumbnail that
    # shows almost nothing. Each entry names the element to frame and how much of it to
    # take, in its own coordinates.
    shots = [
        ("article", DOCS / "example/documents/article/standalone.html",
         {"scroll": 0, "frame": ".sheet", "take": 0.72, "pad": 0}),
        # The union of the step that is lit and the marks drawn beside it. Framing the
        # svg element instead catches the empty space the sticky graphic is centred
        # in, which is most of the picture; framing the marks catches the chart. The
        # scene is the one that shows all 174 economies, because a dot grid beside a
        # scrolling column is what this product is and a bar chart is not.
        ("story", DOCS / "example/documents/story/prices-story.html",
         {"scroll": 4023, "take": 1.0, "pad": 22,
          "frame": ".step.on, .stage svg text, .stage svg circle, .stage svg rect, "
                   ".stage svg path"}),
    ]
    out = DOCS / "thumbs"
    out.mkdir(exist_ok=True)
    written = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        written += shoot_studio(spec, browser, out, problems, studio_url)
        for name, page_path, frame in shots:
            if not page_path.exists():
                problems.append(f"cannot photograph {name}: {page_path} is missing")
                continue
            ctx = browser.new_context(viewport={"width": 1280, "height": 1000},
                                      device_scale_factor=2, color_scheme="light")
            page = ctx.new_page()
            page.goto(page_path.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(1200)
            if frame["scroll"]:
                page.evaluate(f"window.scrollTo(0, {frame['scroll']})")
                page.wait_for_timeout(1300)
            # Only what is on screen. A sticky graphic is taller than the window, so
            # its own rectangle starts above the top of it and the frame ends up
            # mostly margin.
            box = page.evaluate(
                "s => { const vh = window.innerHeight, vw = window.innerWidth;"
                " const rs = [...document.querySelectorAll(s)]"
                "   .map(e => e.getBoundingClientRect())"
                "   .filter(r => r.width > 1 && r.height > 1 && r.bottom > 0"
                "                && r.top < vh && r.right > 0 && r.left < vw);"
                " if (!rs.length) return null;"
                " const x = Math.max(0, Math.min(...rs.map(r => r.left)));"
                " const y = Math.max(0, Math.min(...rs.map(r => r.top)));"
                " return {x, y,"
                "   width: Math.min(vw, Math.max(...rs.map(r => r.right))) - x,"
                "   height: Math.min(vh, Math.max(...rs.map(r => r.bottom))) - y}; }",
                frame["frame"])
            if not box:
                problems.append(f"{name}: no element matching {frame['frame']!r}")
                ctx.close()
                continue
            pad = frame["pad"]
            vw, vh = 1280, 1000
            clip = {
                "x": max(0.0, box["x"] - pad),
                "y": max(0.0, box["y"] - pad),
                "width": min(box["width"] + pad * 2, vw - max(0.0, box["x"] - pad)),
                "height": min(box["height"] * frame["take"] + pad * 2,
                              vh - max(0.0, box["y"] - pad)),
            }
            page.screenshot(path=str(out / f"{name}.png"), clip=clip)
            written.append(out / f"{name}.png")
            ctx.close()
        browser.close()
    return written


def shoot_studio(spec, browser, out, problems, url=None):
    """Photograph the Studio.

    By default from the running site, because that is what the card opens: a picture
    taken from an unpushed local build shows something a visitor cannot see. Pass
    --studio-url to photograph a local build instead, which is the right thing to do
    in the window between changing the Studio and deploying it. Whichever is used,
    re-run this after a Studio deploy or the card drifts from the site again.
    """
    studio = spec.get("studio", {})
    url, thumb = url or studio.get("href"), studio.get("thumb")
    if not url or not thumb:
        return []
    ctx = browser.new_context(viewport={"width": 1180, "height": 800},
                              device_scale_factor=2, color_scheme="light")
    page = ctx.new_page()
    try:
        page.goto(url, wait_until="networkidle", timeout=25000)
        page.wait_for_timeout(1800)
        page.screenshot(path=str(DOCS / thumb), clip={"x": 0, "y": 0,
                                                      "width": 1180, "height": 690})
    except Exception as e:                                       # noqa: BLE001
        problems.append(f"could not photograph the studio at {url}: {e}")
        ctx.close()
        return []
    ctx.close()
    return [DOCS / thumb]


# --- checking ------------------------------------------------------------------------

def check(spec, problems):
    for item in spec["featured"]:
        for key in ("href", "thumb"):
            ref = item.get(key)
            if not ref or ref.startswith("http"):
                continue
            if not (DOCS / ref).exists():
                problems.append(f"featured {item['id']!r}: {key} {ref} does not exist")
    for key in ("hero",):
        ref = spec["case"][key]["src"]
        if not (DOCS / ref).exists():
            problems.append(f"case {key}: {ref} does not exist")
    cat = spec["catalogue"]["href"]
    if not (DOCS / cat).exists():
        problems.append(f"catalogue: {cat} does not exist")

    # A withheld product must still have been produced.
    for name, reason in spec.get("withheld", {}).items():
        folder = RUN_PRODUCTS / PRODUCT_DIR.get(name, name)
        if not folder.exists() or not any(folder.iterdir()):
            problems.append(
                f"withheld {name!r} was not produced by the last run. Withheld means "
                f"'made, not shown'. Fix the run or drop it from the allowlist.")
        if not str(reason).strip():
            problems.append(f"withheld {name!r} has no reason given")
    return problems


# --- the page ------------------------------------------------------------------------

def _e(x):
    return html.escape(str(x or ""))


def _dim(rel):
    """Real pixel size, so the browser reserves the right box and nothing is stretched."""
    try:
        from PIL import Image
        with Image.open(DOCS / rel) as im:
            return im.size
    except Exception:                                            # noqa: BLE001
        return None, None


def _all_images(spec):
    """Every image the page uses, so each can carry its real width and height."""
    hero = spec["case"]["hero"]
    paths = [hero["src"]] + [hero[k] for k in ("wide", "narrow") if hero.get(k)]
    if spec.get("studio", {}).get("thumb"):
        paths.append(spec["studio"]["thumb"])
    paths += [f["thumb"] for f in spec["featured"]]
    dims = {}
    for rel in paths:
        dims[rel] = _dim(rel)
    return dims


MANIFEST = ROOT / "examples/prices/run/manifest.json"


def run_facts():
    """What the brief asks for, read from the manifest rather than kept in prose.

    The page said ten products and the brief asks for nine. Counted from the plan,
    not from the steps that happened to run: a `--only article` run executes one
    product, and a failed run executes none, and neither is a fact about the brief.
    Wall-clock time is left off the page for the same reason it is left out of a
    reproducible build - it is different every time, and nothing rests on it.
    """
    if not MANIFEST.exists():
        return {}
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"figures": len(m.get("figures", [])),
            "products": len(m.get("products", []))}


def render(spec):
    import _page
    return _page.render(spec, _all_images(spec), run_facts())


# Pixel sizes measured from a rendered artefact. A headless browser on Linux lays the
# poster out eight pixels shorter than the same browser on Windows, so these are the
# one part of the page that is not reproducible across machines, and comparing them
# would only ever report the operating system.
MEASURED = re.compile(r'(?:width|height)="\d+"|aspect-ratio:\d+/\d+')


def verify(spec):
    """Is the committed page the page this build makes, apart from measured sizes?"""
    committed = DOCS / "index.html"
    if not committed.exists():
        print("no docs/index.html to verify")
        return 1
    def strip(text):
        return MEASURED.sub("", text)
    now, before = render(spec), committed.read_text(encoding="utf-8")
    if strip(now) == strip(before):
        same = "identical" if now == before else "identical apart from measured sizes"
        print(f"docs/index.html is {same} to what this build produces")
        return 0
    import difflib
    print("docs/index.html differs from what this build produces:")
    for line in list(difflib.unified_diff(
            strip(before).splitlines(), strip(now).splitlines(),
            "committed", "rebuilt", lineterm=""))[:40]:
        print("  " + line[:200])
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify only, write nothing")
    ap.add_argument("--no-thumbs", action="store_true", dest="no_thumbs")
    ap.add_argument("--studio-url", dest="studio_url", metavar="URL",
                    help="photograph the Studio from here instead of the live site, "
                         "for the window between changing it and deploying it")
    ap.add_argument("--verify", action="store_true",
                    help="check the committed page against this build, writing "
                         "nothing")
    a = ap.parse_args()

    spec = load_spec()
    problems = []

    if not (a.check or a.verify):
        copied = stage(spec, problems)
        print(f"staged {copied} file(s) into docs/example")
        if not a.no_thumbs:
            for p in shoot_thumbs(spec, problems, a.studio_url):
                print(f"  thumbnail {p.relative_to(DOCS)}")
            for made in render_hero_variants(spec, problems) or []:
                print(f"  hero rendering {made.relative_to(DOCS)}")

    check(spec, problems)

    if problems:
        print("\nproblems:")
        for p in problems:
            print(f"  ! {p}")
        if any("does not exist" in p or "was not produced" in p for p in problems):
            return 1

    if a.verify:
        return verify(spec)

    if not a.check:
        page = render(spec)
        (DOCS / "index.html").write_text(page, encoding="utf-8")
        print(f"wrote docs/index.html ({len(page) / 1024:.0f} KB)")
        print(f"featured: {', '.join(f['id'] for f in spec['featured'])}")
        print(f"withheld: {', '.join(spec.get('withheld', {}))}")
    else:
        print("allowlist checks passed" if not problems else "allowlist has problems")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
