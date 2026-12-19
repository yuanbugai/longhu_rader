#!/usr/bin/env python3
"""Install Codex turn-completion notifications for the current user."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / ".codex" / "notifications" / "notify-turn-complete.ps1"
NOTIFIER_NAME = "notify-turn-complete.ps1"

_TABLE_HEADER_RE = re.compile(
    r"^\s*\[(?:\[[^\]]+\]|[A-Za-z0-9_.-]+(?:\.[A-Za-z0-9_.-]+)*)\]\s*(?:#.*)?$"
)
_NOTIFY_RE = re.compile(r"^\s*notify\s*=")


def default_codex_home() -> Path:
    configured = os.environ.get("CODEX_HOME", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".codex"


def notifier_command(installed_script: Path) -> list[str]:
    return [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-WindowStyle",
        "Hidden",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(installed_script),
    ]


def render_notify_assignment(command: list[str]) -> str:
    values = ", ".join(json.dumps(part, ensure_ascii=False) for part in command)
    return f"notify = [{values}]"


def _bracket_depth(text: str) -> int:
    depth = 0
    quote: str | None = None
    escaped = False
    in_comment = False

    for char in text:
        if in_comment:
            if char == "\n":
                in_comment = False
            continue
        if quote:
            if quote == '"' and escaped:
                escaped = False
            elif quote == '"' and char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char == "#":
            in_comment = True
        elif char in ('"', "'"):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1

    return depth


def _assignment_end(lines: list[str], start: int) -> int:
    value = ""
    for index in range(start, len(lines)):
        value += lines[index] + "\n"
        rhs = value.split("=", 1)[1]
        if _bracket_depth(rhs) == 0:
            return index
    raise ValueError("unterminated top-level notify assignment")


def update_config_text(text: str, command: list[str]) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.splitlines()
    assignment = render_notify_assignment(command)

    first_table = next(
        (index for index, line in enumerate(lines) if _TABLE_HEADER_RE.match(line)),
        len(lines),
    )

    notify_start = next(
        (
            index
            for index in range(first_table)
            if _NOTIFY_RE.match(lines[index])
        ),
        None,
    )

    if notify_start is None:
        insert_at = first_table
        while insert_at > 0 and not lines[insert_at - 1].strip():
            insert_at -= 1
        lines.insert(insert_at, assignment)
    else:
        notify_end = _assignment_end(lines, notify_start)
        lines[notify_start : notify_end + 1] = [assignment]

    updated = "\n".join(lines) + "\n"
    _validate_toml(updated, command)
    if newline != "\n":
        updated = updated.replace("\n", newline)
    return updated


def _validate_toml(text: str, command: list[str]) -> None:
    try:
        import tomllib
    except ImportError:
        return

    try:
        parsed = tomllib.loads(text)
    except Exception as exc:
        raise ValueError(f"config.toml is not valid TOML: {exc}") from exc

    if parsed.get("notify") != command:
        raise ValueError("config.toml does not contain the expected top-level notify command")


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def install(
    codex_home: Path,
    source: Path = DEFAULT_SOURCE,
    dry_run: bool = False,
) -> tuple[Path, Path, bool]:
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"notifier source not found: {source}")

    codex_home = codex_home.expanduser().resolve()
    installed_script = codex_home / "notifications" / NOTIFIER_NAME
    config_path = codex_home / "config.toml"
    original_config = (
        config_path.read_text(encoding="utf-8-sig") if config_path.exists() else ""
    )
    command = notifier_command(installed_script)
    updated_config = update_config_text(original_config, command)
    changed = updated_config != original_config

    if dry_run:
        return installed_script, config_path, changed

    installed_script.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, installed_script)
    if changed or not config_path.exists():
        _atomic_write_text(config_path, updated_config)

    return installed_script, config_path, changed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Install Windows notifications for completed Codex turns."
    )
    parser.add_argument(
        "--codex-home",
        type=Path,
        help="Codex home directory (defaults to CODEX_HOME or ~/.codex).",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report paths without writing files.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    codex_home = args.codex_home or default_codex_home()

    try:
        installed_script, config_path, changed = install(
            codex_home=codex_home,
            source=args.source,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"Failed to install Codex notifier: {exc}")
        return 1

    action = "Would install" if args.dry_run else "Installed"
    print(f"{action} Codex turn-completion notifier.")
    print(f"Script: {installed_script}")
    print(f"Config: {config_path} ({'updated' if changed else 'already current'})")
    if args.dry_run:
        print("No files were changed.")
    else:
        print("Reload the VS Code window (or start a new Codex CLI process) to load the notify command.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
