#!/usr/bin/env python3
"""Install or update this Skill in the user's Codex skills directory."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

SKILL_NAME = "cross-computer-dev"


def main() -> int:
    source = Path(__file__).resolve().parents[1]
    codex_home = Path(
        os.environ.get("CODEX_HOME") or (Path.home() / ".codex")
    ).expanduser()
    skills_dir = (codex_home / "skills").resolve()
    target = (skills_dir / SKILL_NAME).resolve()
    if target == source:
        print(f"Skill is already running from its installed location: {target}")
        return 0
    if target.exists() and not target.is_dir():
        print(f"Refusing to replace non-directory target: {target}", file=sys.stderr)
        return 1
    skills_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        target,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )
    print(f"Installed {SKILL_NAME} to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
