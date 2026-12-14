"""One entry point for the whole workflow.

    python -m erct chart    ...   diagnose a workbook and chart one slice of it
    python -m erct report   ...   build the publication (HTML, Word, optional PDF)
    python -m erct cards    ...   social cards at the three standard sizes
    python -m erct animate  ...   an animated figure, MP4 and GIF
    python -m erct project  ...   a project manifest over several findings files
    python -m erct lint     ...   check the prose against the verified findings
    python -m erct release  ...   build a data release portal and its assets
    python -m erct comms    ...   the end-to-end workflow: inspect material, propose
                                  findings, produce from a brief, assemble a publication

`--style wb` anywhere in the command switches the identity colours to the World Bank
house palette. The categorical series stay as they are: that sequence is validated for
colour vision deficiency, and three institutional blues are not separable.

Every step after `chart` reads findings.json and never recomputes a value.
`comms run` is the single entry point; the commands above remain usable on their own.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cmd_cards(argv):
    from .contract import load_findings
    from .publish.cards import render_cards, SIZES
    p = argparse.ArgumentParser(prog="erct cards")
    p.add_argument("findings")
    p.add_argument("--chart-id", help="which chart in the file; default is the first")
    p.add_argument("--title", help="card headline; defaults to the chart title")
    p.add_argument("--kicker", default="")
    p.add_argument("--stat", help="the hero number; default is the chart's largest value")
    p.add_argument("--stat-label", default="", dest="stat_label")
    p.add_argument("--cta", default="")
    p.add_argument("--lang", default="en")
    p.add_argument("--sizes", nargs="+", choices=sorted(SIZES),
                   default=["link", "square", "portrait"])
    p.add_argument("--no-chart", action="store_true", help="text-only card")
    p.add_argument("--out", default="out/cards")
    a = p.parse_args(argv)
    data = load_findings(a.findings)
    charts = {c["id"]: c for c in data["charts"]}
    chart = charts[a.chart_id] if a.chart_id else data["charts"][0]
    paths = render_cards(chart, a.out, sizes=tuple(a.sizes), title=a.title,
                         kicker=a.kicker, stat=a.stat, stat_label=a.stat_label,
                         cta=a.cta, lang=a.lang, with_chart=not a.no_chart)
    for path in paths:
        print(f"  {path}  ({path.stat().st_size:,} bytes)")
    return 0


def cmd_animate(argv):
    from .contract import load_findings
    from .charts import animate as anim
    p = argparse.ArgumentParser(prog="erct animate")
    p.add_argument("findings")
    p.add_argument("--chart-id")
    p.add_argument("--motion", choices=["reveal", "rounds"], default="reveal")
    p.add_argument("--fps", type=int, default=12)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--hold", type=int, default=12)
    p.add_argument("--out", default="out/animation")
    a = p.parse_args(argv)
    data = load_findings(a.findings)
    charts = {c["id"]: c for c in data["charts"]}
    chart = charts[a.chart_id] if a.chart_id else data["charts"][0]
    if not anim.ffmpeg_path():
        print("note: FFmpeg is not on PATH. The GIF will still be written; the MP4 "
              "will not.")
    result = anim.animate(chart, a.out, motion=a.motion, fps=a.fps,
                          frames=a.frames, hold=a.hold)
    print(f"{result['frames']} frames")
    for f in result["produced"]:
        print(f"  {f}")
    for s in result["skipped"]:
        print(f"  skipped - {s}")
    return 0 if result["produced"] else 1


def cmd_project(argv):
    from .contract import build_project
    p = argparse.ArgumentParser(prog="erct project")
    p.add_argument("findings", nargs="+")
    p.add_argument("--title", default="Untitled project")
    p.add_argument("--out", default="project.json")
    a = p.parse_args(argv)
    try:
        project = build_project(a.findings, a.title, Path(a.out))
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    print(f"{len(project['charts'])} chart(s) in {a.out}")
    for c in project["charts"]:
        years = ", ".join(c["survey_years"]) or "not pinned by a filter"
        print(f"  {c['chart_id']:<12} {c['chart_type']:<16} {c['measure'][:28]:<28} "
              f"unit {c['unit'] or '-':<4} years: {years}")
    return 0


def cmd_lint(argv):
    from .editorial import linter
    p = argparse.ArgumentParser(prog="erct lint")
    p.add_argument("--brief", required=True)
    p.add_argument("--findings", nargs="+", required=True)
    p.add_argument("--show-verified", action="store_true")
    p.add_argument("--json", dest="as_json")
    a = p.parse_args(argv)
    issues = linter.check_brief(a.brief, a.findings)
    counts = linter.summarise(issues)
    for i in issues:
        if i.level != "info" or a.show_verified:
            print(i)
    print(f"\n{counts['error']} error(s), {counts['warn']} warning(s), "
          f"{counts['info']} verified claim(s)")
    if a.as_json:
        Path(a.as_json).write_text(json.dumps(
            [i.__dict__ for i in issues], indent=2, ensure_ascii=False), encoding="utf-8")
    return 1 if counts["error"] else 0


def cmd_release(argv):
    from . import release as rel
    p = argparse.ArgumentParser(prog="erct release")
    p.add_argument("record", help="a release record JSON file")
    p.add_argument("--out", default="out/release")
    p.add_argument("--no-assets", action="store_true",
                   help="skip the carousel and link card")
    a = p.parse_args(argv)
    try:
        rec = rel.load(a.record)
    except (ValueError, FileNotFoundError) as e:
        sys.exit(f"ERROR: {e}")
    result = rel.build_all(rec, a.out, with_assets=not a.no_assets)
    named = rel.named_regions(result["regions"])
    print(f"{rec['count']} economies, {len(named)} UN regions: "
          + ", ".join(f"{k} {v}" for k, v in sorted(named.items(), key=lambda kv: -kv[1])))
    geo = result["geography"]
    print(f"placed: {len(geo['polygons'])} as polygons, {len(geo['locators'])} as "
          f"locator points, {len(geo['unmatched'])} not placed")
    if result["regions"]["unresolved"]:
        print("not classified by the basemap: "
              + ", ".join(result["regions"]["unresolved"]))
    print(f"written to {result['out']}:")
    for f in result["files"]:
        print(f"  {f}")
    return 0


def _apply_style(argv):
    """`--style wb` anywhere in the command, or ERCT_STYLE in the environment.

    Pulled out before parsing because it belongs to every subcommand, and because the
    identity colours have to be in place before any renderer imports them.
    """
    import os
    from . import palette
    style = os.environ.get("ERCT_STYLE", "editorial")
    if "--style" in argv:
        i = argv.index("--style")
        if i + 1 < len(argv):
            style = argv[i + 1]
            del argv[i:i + 2]
    if style != "editorial":
        try:
            palette.use(style)
        except ValueError as e:
            sys.exit(f"ERROR: {e}")
    return argv


def main(argv=None):
    argv = _apply_style(list(sys.argv[1:] if argv is None else argv))
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "chart":
        from .cli_chart import main as run
        return run(rest)
    if cmd == "report":
        from .cli_report import main as run
        return run(rest)
    if cmd == "cards":
        return cmd_cards(rest)
    if cmd == "animate":
        return cmd_animate(rest)
    if cmd == "project":
        return cmd_project(rest)
    if cmd == "lint":
        return cmd_lint(rest)
    if cmd == "release":
        return cmd_release(rest)
    if cmd == "comms":
        from .comms.cli import main as run
        return run(rest)
    print(f"unknown command {cmd!r}\n{__doc__}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
