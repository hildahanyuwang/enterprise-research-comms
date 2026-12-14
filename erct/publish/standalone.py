"""One file you can attach to an email.

A publication folder is the right shape to work in and the wrong shape to send. The
reader you are sending it to will open one attachment, from a disk, with no network,
possibly in a browser they did not choose, and anything that was a separate file beside
the HTML is a broken image or a dead link by the time it reaches them.

So this inlines every local file the page refers to and writes a second copy of the
page. The folder version stays as it is, because that is the one with the downloads.
"""

from __future__ import annotations

import base64
import mimetypes
import re
from pathlib import Path

# Anything larger than this is a file someone should receive as a file.
MAX_INLINE = 6 * 1024 * 1024
REF = re.compile(r'(src|href)\s*=\s*"([^"]+)"', re.I)
EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".csv", ".json", ".txt",
       ".woff2", ".woff"}


def _data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def inline(html: str, base_dir, *, strip_downloads=False):
    """Replace every local reference with the file itself. Returns (html, report)."""
    base = Path(base_dir)
    done, missing, skipped = {}, [], []

    def swap(m):
        attr, ref = m.group(1), m.group(2)
        if ref.startswith(("data:", "http:", "https:", "mailto:", "#", "//")):
            return m.group(0)
        target = (base / ref).resolve()
        if target.suffix.lower() not in EXT:
            return m.group(0)
        if not target.exists():
            missing.append(ref)
            return m.group(0)
        if target.stat().st_size > MAX_INLINE:
            skipped.append(f"{ref} ({target.stat().st_size / 1_048_576:.1f} MB)")
            return m.group(0)
        if ref not in done:
            done[ref] = _data_uri(target)
        return f'{attr}="{done[ref]}"'

    out = REF.sub(swap, html)
    if strip_downloads:
        # A download link whose file is now inside the page is still a download, but a
        # reader who saves it gets a file named after a data URI. Better to say so.
        out = out.replace("<a href=\"data:", "<a download href=\"data:")
    return out, {"inlined": sorted(done), "missing": sorted(set(missing)),
                 "too_large": skipped}


def write(src_html, out_path=None, *, strip_downloads=True):
    """Write the one-file copy of a page beside it. Returns (path, report)."""
    src = Path(src_html)
    html, report = inline(src.read_text(encoding="utf-8"), src.parent,
                          strip_downloads=strip_downloads)
    dest = Path(out_path) if out_path else src.with_name(f"{src.stem}_standalone.html")
    dest.write_text(html, encoding="utf-8")
    report["path"] = dest
    report["bytes"] = dest.stat().st_size
    return dest, report
