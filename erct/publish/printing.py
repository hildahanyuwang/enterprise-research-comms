"""Print a publication to PDF, and prove the result by looking at it.

A PDF that was written is not a PDF that is readable. The browser's own dark-mode
preference, a stored theme, or a `prefers-color-scheme` rule can all produce a file of
the right size with black text on a black page. Every function here forces the light
scheme, and `verify` rasterises the finished pages so the output can be inspected
rather than assumed.
"""

from __future__ import annotations

from pathlib import Path

from . import _browser


def to_pdf(html_path, pdf_path, color_scheme: str = "light"):
    """Render the print stylesheet to PDF. color_scheme is the browser preference to
    emulate: pass 'dark' to prove the publication stays light under a dark browser."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:  # pragma: no cover
        raise ImportError("Playwright is not installed; "
                          "run `pip install playwright && playwright install chromium`") from e

    html_path, pdf_path = Path(html_path), Path(pdf_path)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = _browser.launch(pw)
        context = browser.new_context(color_scheme=color_scheme,
                                      reduced_motion="reduce")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(html_path.resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(350)
        page.emulate_media(media="print", color_scheme="light")
        page.pdf(path=str(pdf_path), format="A4", print_background=True,
                 margin={"top": "14mm", "bottom": "13mm", "left": "15mm", "right": "15mm"})
        browser.close()
    pages = page_count(pdf_path)
    if errors:
        raise RuntimeError("the page raised JavaScript errors while printing: " + "; ".join(errors))
    return pdf_path, pages


def page_count(pdf_path) -> int:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf_path))
    n = len(doc)
    doc.close()
    return n


def rasterise(pdf_path, out_dir, scale: float = 1.4):
    """Every page as a PNG, so the result can actually be looked at."""
    import pypdfium2 as pdfium
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    paths = []
    for i in range(len(doc)):
        img = doc[i].render(scale=scale).to_pil()
        p = out_dir / f"page_{i + 1}.png"
        img.save(p)
        paths.append(p)
    doc.close()
    return paths


def verify(pdf_path, out_dir=None, min_ink: float = 0.002, max_ink: float = 0.42):
    """Check that each page is light with dark marks on it.

    Returns a report per page: the mean luminance of the page, the share of dark pixels,
    and whether the page looks like a printable publication. A dark page, a page whose
    text has vanished into its background, and a blank page all fail here.
    """
    from PIL import Image
    pages = rasterise(pdf_path, out_dir or Path(pdf_path).parent / "_pages")
    report = []
    for p in pages:
        img = Image.open(p).convert("L")
        hist = img.histogram()
        total = sum(hist)
        dark = sum(hist[:128]) / total
        mean = sum(i * c for i, c in enumerate(hist)) / total
        very_light = sum(hist[240:]) / total
        ok = mean > 200 and very_light > 0.55 and min_ink <= dark <= max_ink
        report.append({"page": p.name, "path": str(p), "mean_luminance": round(mean, 1),
                       "dark_pixel_share": round(dark, 4),
                       "light_pixel_share": round(very_light, 4), "ok": ok})
    return report
