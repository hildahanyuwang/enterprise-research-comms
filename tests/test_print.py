"""Prove the printed output is readable, under either browser preference.

An earlier version of this project reported the print test as passed because a PDF file
had been written. The file had a near-black background with black text, because the page
was printed while the browser was in dark mode. A size on disk is not evidence.

This test renders the PDF twice, with the browser preferring light and then dark, and
checks every page: mostly light, with a plausible amount of dark ink on it, and
identical under both preferences.

    python tests/test_print.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from erct.publish.printing import to_pdf, verify   # noqa: E402

HTML = ROOT / "examples/out/report/index.html"
MAX_PAGES = 3


def main():
    if not HTML.exists():
        print(f"missing {HTML}; run examples/run_demo.py first")
        return 2

    failures, sizes = [], {}
    for preference in ("light", "dark"):
        pdf, pages = to_pdf(HTML, ROOT / f"examples/out/report/report_{preference}pref.pdf",
                            color_scheme=preference)
        report = verify(pdf, ROOT / f"examples/out/report/_pages_{preference}")
        sizes[preference] = pdf.stat().st_size
        print(f"browser preference {preference}: {pages} page(s)")
        for r in report:
            flag = "ok" if r["ok"] else "FAIL"
            print(f"   {r['page']}: mean luminance {r['mean_luminance']}, "
                  f"dark ink {r['dark_pixel_share']:.3f}  [{flag}]")
            if not r["ok"]:
                failures.append(f"{preference}/{r['page']} is not a light page")
        if pages > MAX_PAGES:
            failures.append(f"{preference}: {pages} pages for a short article; "
                            f"expected at most {MAX_PAGES}")

    if sizes["light"] != sizes["dark"]:
        failures.append("the PDF differs between a light and a dark browser preference; "
                        "the publication is inheriting the reader's theme")

    print()
    for f in failures:
        print("FAIL " + f)
    print("print test: " + ("PASS" if not failures else f"{len(failures)} failure(s)"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
