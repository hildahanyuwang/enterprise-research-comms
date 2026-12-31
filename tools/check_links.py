"""Every link and image reference on the published pages, resolved on disk.

A broken internal link on a portfolio page is read as a broken project. The ones that
have actually happened here were a catalogue index pointing at files that had been
filtered out, and an asset under a leading-underscore path that GitHub Pages refuses to
serve, so both of those are checked by name below.

External links are listed, not fetched: a network check turns a build into something
that fails when someone else's site is down.

    python tools/check_links.py            # docs/, the published tree
    python tools/check_links.py --external # also print the outside links, still unfetched
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

REF = re.compile(
    r"""(?:href|src|srcset|data-src)\s*=\s*["']([^"'>]+)["']""", re.I)
CSS_URL = re.compile(r"""url\(\s*["']?([^"')]+)["']?\s*\)""", re.I)

SKIP_SCHEMES = {"http", "https", "mailto", "tel", "data", "javascript", "blob"}


def references(text):
    for m in REF.finditer(text):
        raw = m.group(1).strip()
        # A srcset is a comma-separated list of "url descriptor" pairs. A data URI
        # also contains a comma, and splitting one leaves a base64 blob that looks
        # like a relative path to a file nobody has.
        if raw.lower().startswith("data:"):
            yield raw[:32]
            continue
        for part in raw.split(","):
            url = part.strip().split(" ")[0].strip()
            if url:
                yield url
    for m in CSS_URL.finditer(text):
        yield m.group(1).strip()


def check(root: Path, show_external: bool):
    pages = sorted(p for p in root.rglob("*")
                   if p.suffix.lower() in {".html", ".htm", ".css"})
    broken, external, checked = [], set(), 0
    for page in pages:
        text = page.read_text(encoding="utf-8", errors="ignore")
        for url in references(text):
            scheme = urlparse(url).scheme.lower()
            if scheme in SKIP_SCHEMES:
                external.add(url)
                continue
            if url.startswith("#") or not url:
                continue
            path = unquote(url.split("#")[0].split("?")[0])
            if not path:
                continue
            target = (root / path.lstrip("/")) if path.startswith("/") \
                else (page.parent / path)
            checked += 1
            if not target.exists():
                broken.append((page.relative_to(root), url))
            # GitHub Pages runs Jekyll unless told not to, and Jekyll does not serve a
            # path whose name begins with an underscore. The file exists locally and
            # 404s in public, which is the worst kind of broken.
            elif any(part.startswith("_") for part in Path(path).parts) \
                    and not (root / ".nojekyll").exists():
                broken.append((page.relative_to(root),
                               f"{url} (underscore path, and no .nojekyll)"))

    print(f"{len(pages)} page(s), {checked} internal reference(s)")
    if show_external:
        for url in sorted(external):
            print(f"  external (not fetched): {url}")
    for page, url in broken:
        print(f"  BROKEN {page}: {url}")
    return 1 if broken else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=str(DOCS))
    ap.add_argument("--external", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    if not root.exists():
        sys.exit(f"ERROR: {root} does not exist")
    return check(root, a.external)


if __name__ == "__main__":
    raise SystemExit(main())
