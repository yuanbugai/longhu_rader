#!/usr/bin/env python3
"""Install or update this Skill for supported coding agents on this machine."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_NAME = "cross-computer-dev"


def home_for(environment_name: str, default_name: str) -> Path:
    return Path(
        os.environ.get(environment_name) or (Path.home() / default_name)
    ).expanduser()


def selected_targets(mode: str) -> list[tuple[str, Path]]:
    targets: list[tuple[str, Path]] = []
    codex_home = home_for("CODEX_HOME", ".codex")
    claude_home = home_for("CLAUDE_CONFIG_DIR", ".claude")
    if mode in {"auto", "all", "codex"}:
        targets.append(
            ("Codex", (codex_home / "skills" / SKILL_NAME).resolve())
        )
    if mode in {"all", "claude"} or (
        mode == "auto" and claude_home.exists()
    ):
        targets.append(
            ("Claude Code", (claude_home / "skills" / SKILL_NAME).resolve())
        )
    return targets


def install(source: Path, label: str, target: Path) -> bool:
    if target == source:
        print(f"{label}: already running from {target}")
        return True
    if target.exists() and not target.is_dir():
        print(f"Refusing to replace non-directory target: {target}", file=sys.stderr)
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        target,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )
    print(f"Installed {SKILL_NAME} for {label} to {target}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        choices=("auto", "all", "codex", "claude"),
        default="auto",
        help="Agent target; auto installs Codex and any detected Claude Code setup.",
    )
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    targets = selected_targets(args.target)
    if not targets:
        print("No supported Agent configuration detected.", file=sys.stderr)
        return 1
    ok = True
    for label, target in targets:
        ok = install(source, label, target) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
