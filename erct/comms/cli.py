"""One entry point for the workflow.

    python -m erct comms inspect  <folder>              what is in the material
    python -m erct comms propose  <file> --category C --value V      candidate findings
    python -m erct comms template [--out PRODUCTION_BRIEF.md]        a brief to fill in
    python -m erct comms check    <brief.md>            validate without producing
    python -m erct comms produce  <brief.md> [--out run] [--only article cards]
    python -m erct comms assemble <brief.md> [--run run] [--out publication]
    python -m erct comms run      <brief.md>            produce, then assemble

`run` is the usual one. The rest exist because the steps are useful separately: a
colleague who only wants to know whether a brief is valid should not have to render
anything to find out.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import assemble as assemble_mod
from . import ingest, propose
from .brief import BriefError, Plan, template


def _plan(path):
    try:
        return Plan(path)
    except BriefError as e:
        sys.exit(f"ERROR in the production brief: {e}")


def cmd_inspect(argv):
    p = argparse.ArgumentParser(prog="erct comms inspect")
    p.add_argument("folder")
    p.add_argument("--json", dest="json_out", help="also write the full report here")
    a = p.parse_args(argv)
    report = ingest.scan(a.folder, a.json_out)
    print(ingest.summarise(report))
    if a.json_out:
        print(f"full report: {a.json_out}")
    return 0


def cmd_propose(argv):
    p = argparse.ArgumentParser(prog="erct comms propose")
    p.add_argument("file")
    p.add_argument("--sheet")
    p.add_argument("--header-row", type=int, default=1, dest="header_row")
    p.add_argument("--filter", action="append", default=[])
    p.add_argument("--category", required=True)
    p.add_argument("--value", required=True,
                   help="one column, or two comma-separated for a before and after")
    p.add_argument("--series")
    p.add_argument("--unit", default="")
    p.add_argument("--decimals", type=int, default=1)
    p.add_argument("--benchmark")
    p.add_argument("--source", default="")
    p.add_argument("--access-date", default="", dest="access_date")
    p.add_argument("--json", dest="json_out", default="")
    a = p.parse_args(argv)
    try:
        report = propose.candidates(
            a.file, sheet=a.sheet, header_row=a.header_row, filters=a.filter,
            category=a.category, value=a.value, series=a.series, unit=a.unit,
            decimals=a.decimals, benchmark=a.benchmark, source=a.source,
            access_date=a.access_date)
    except (ValueError, KeyError) as e:
        sys.exit(f"ERROR: {e}")
    print(propose.summarise(report))
    if a.json_out:
        print(f"full report: {propose.write(report, a.json_out)}")
    return 0


def cmd_template(argv):
    p = argparse.ArgumentParser(prog="erct comms template")
    p.add_argument("--out", default="PRODUCTION_BRIEF.md")
    a = p.parse_args(argv)
    path = Path(a.out)
    if path.exists():
        sys.exit(f"ERROR: {path} already exists. Delete it or choose another --out.")
    path.write_text(template(), encoding="utf-8")
    print(f"wrote {path}")
    return 0


def cmd_check(argv):
    p = argparse.ArgumentParser(prog="erct comms check")
    p.add_argument("brief")
    a = p.parse_args(argv)
    plan = _plan(a.brief)
    print(plan.describe())
    print("\nThe brief is valid. Figures are not computed by this command, so a column "
          "name that does not exist in the data will still surface at `produce`.")
    return 0


def cmd_produce(argv):
    p = argparse.ArgumentParser(prog="erct comms produce")
    p.add_argument("brief")
    p.add_argument("--out", default="")
    p.add_argument("--only", nargs="+", help="produce only these product types")
    p.add_argument("--force", action="store_true",
                   help="build even though the text contradicts the data")
    a = p.parse_args(argv)
    plan = _plan(a.brief)
    out = Path(a.out) if a.out else plan.dir / "run"
    print(plan.describe())
    print()
    from . import produce
    manifest = produce.run(plan, out, force=a.force, only=a.only)
    print()
    _report(manifest)
    return 0 if manifest["ok"] else 1


def cmd_assemble(argv):
    p = argparse.ArgumentParser(prog="erct comms assemble")
    p.add_argument("brief")
    p.add_argument("--run", default="")
    p.add_argument("--out", default="")
    a = p.parse_args(argv)
    plan = _plan(a.brief)
    run = Path(a.run) if a.run else plan.dir / "run"
    if not run.exists():
        sys.exit(f"ERROR: no run folder at {run}. Run `produce` first.")
    out = Path(a.out) if a.out else plan.dir / "publication"
    manifest = assemble_mod.assemble(plan, run, out)
    print(f"{len(manifest['files'])} files, {manifest['bytes'] / 1_048_576:.1f} MB")
    print(f"open {manifest['page']}")
    return 0


def cmd_run(argv):
    p = argparse.ArgumentParser(prog="erct comms run")
    p.add_argument("brief")
    p.add_argument("--out", default="")
    p.add_argument("--only", nargs="+")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    plan = _plan(a.brief)
    run = Path(a.out) if a.out else plan.dir / "run"
    print(plan.describe())
    print()
    from . import produce
    manifest = produce.run(plan, run, force=a.force, only=a.only)
    print()
    _report(manifest)
    if not manifest["ok"]:
        return 1
    pub = assemble_mod.assemble(plan, run, plan.dir / "publication")
    print(f"\npublication: {len(pub['files'])} files, "
          f"{pub['bytes'] / 1_048_576:.1f} MB")
    print(f"open {pub['page']}")
    return 0


def _report(manifest):
    for step in manifest["steps"]:
        mark = "skip" if step.get("skipped") else "ok  " if step["ok"] else "FAIL"
        print(f"  {mark} {step['kind']:8} {step['name']:14} {step['seconds']:6.1f}s"
              + (f"  {step['message']}" if step["message"] else ""))
    print(f"  total {manifest['seconds']:.1f}s")
    if manifest["stopped"]:
        print(f"\nstopped: {manifest['stopped']}")


COMMANDS = {"inspect": cmd_inspect, "propose": cmd_propose, "template": cmd_template,
            "check": cmd_check, "produce": cmd_produce, "assemble": cmd_assemble,
            "run": cmd_run}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in COMMANDS:
        print(f"unknown command {cmd!r}\n")
        print(__doc__)
        return 2
    return COMMANDS[cmd](rest)
