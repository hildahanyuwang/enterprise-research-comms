"""Command line: build a publication from a brief and one or more findings files.

    python -m erct.cli_report --brief brief.md \
        --findings out/loans/findings.json out/three/findings.json \
        --out out/report [--layout editorial|portal] [--lang en|es] [--pdf]

--pdf renders the print stylesheet through a local headless browser if Playwright is
installed, and reports clearly if it is not.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .publish import report


def main(argv=None):
    p = argparse.ArgumentParser(prog="erct-report")
    p.add_argument("--brief", required=True)
    p.add_argument("--findings", nargs="+", required=True)
    p.add_argument("--layout", choices=["editorial", "portal", "brief"])
    p.add_argument("--lang", choices=sorted(report.STRINGS))
    p.add_argument("--out", default="out/report")
    p.add_argument("--no-docx", action="store_true")
    p.add_argument("--pdf", action="store_true", help="also render a print PDF")
    p.add_argument("--force", action="store_true",
                   help="build the final files even though a claim is contradicted")
    args = p.parse_args(argv)

    try:
        result = report.build(args.brief, args.findings, args.out,
                              layout=args.layout, lang=args.lang,
                              docx=not args.no_docx, force=args.force)
    except (KeyError, ValueError) as e:
        sys.exit(f"ERROR: {e}")

    out = Path(result["out"])
    if result.get("contradicted"):
        print("The data contradicts these sentences:")
        for c in result["contradicted"]:
            print(f"  {c.claim_id}: {c.text[:120]}")
            for chk in c.checks:
                if chk.startswith("error"):
                    print(f"      {chk}")
    if result.get("blocked"):
        print()
        print(f"Preview written to {out / 'index.html'} with a banner. The Word "
              f"document was not written, and any older copy was removed.")
        print("Fix the sentence or the analysis and rebuild, or pass --force.")
        return 1
    if result.get("forced"):
        print("--force used: the final files were written with contradicted claims "
              "still in them.")
    if args.pdf:
        try:
            from .publish.printing import to_pdf
            pdf, pages = to_pdf(out / "index.html", out / "report.pdf")
            print(f"PDF: {pdf} ({pages} pages)")
        except ImportError as e:
            print(f"PDF skipped: {e}. Use the browser's own Print to PDF instead.")

    print("Figures: " + ", ".join(f"{k} (Figure {v})" for k, v in result["figures"].items()))
    print(f"Written to {out}:")
    for f in sorted(out.iterdir()):
        print(f"  {f.name}  ({f.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
