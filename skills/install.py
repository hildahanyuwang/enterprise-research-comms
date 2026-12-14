"""Install the skills in this repository for Claude Code.

    python skills/install.py            # copy into ~/.claude/skills/
    python skills/install.py --link     # symlink instead, for working on the skill
    python skills/install.py --project  # install into ./.claude/skills/ instead

A copy is the right default: the skill then keeps working if this repository moves. Use
--link while editing the skill, so changes take effect without reinstalling.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = [p for p in sorted(HERE.iterdir()) if p.is_dir() and (p / "SKILL.md").exists()]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--link", action="store_true", help="symlink rather than copy")
    p.add_argument("--project", action="store_true",
                   help="install into ./.claude/skills rather than the home directory")
    p.add_argument("--force", action="store_true", help="replace an existing install")
    a = p.parse_args()

    target_root = (Path.cwd() / ".claude" / "skills" if a.project
                   else Path.home() / ".claude" / "skills")
    target_root.mkdir(parents=True, exist_ok=True)

    if not SKILLS:
        sys.exit(f"no skills found in {HERE}")

    for src in SKILLS:
        dest = target_root / src.name
        if dest.exists() or dest.is_symlink():
            if not a.force:
                print(f"  skipped {dest} (already there; pass --force to replace)")
                continue
            shutil.rmtree(dest) if dest.is_dir() and not dest.is_symlink() else dest.unlink()
        if a.link:
            try:
                dest.symlink_to(src, target_is_directory=True)
            except OSError as e:
                sys.exit(f"could not symlink ({e}). On Windows this needs developer "
                         f"mode or an elevated shell. Run without --link to copy.")
            print(f"  linked  {dest} -> {src}")
        else:
            shutil.copytree(src, dest)
            print(f"  copied  {dest}")

    print(f"\n{len(SKILLS)} skill(s) in {target_root}")
    print("Start Claude Code in a folder holding research material and call "
          "/research-comms.")
    print("\nThe skill calls `python -m erct`. Make sure that works from the folder "
          "you start in:")
    print(f"  pip install -e {HERE.parent}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
