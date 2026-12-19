#!/usr/bin/env python3
"""Audit repository-based AI context for portability and token discipline."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT_MAX_BYTES = 6_000
ENTRY_MAX_BYTES = 4_000
REQUIRED_DOCS = (
    "docs/ai/ARCHITECTURE.md",
    "docs/ai/FEATURE_INDEX.md",
    "docs/ai/VERIFY.md",
    "docs/ai/HANDOFF.md",
    "docs/ai/STATE.md",
)
ENTRYPOINTS = (
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".github/copilot-instructions.md",
)
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def find_root(start: Path) -> Path:
    result = subprocess.run(
        ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return Path(result.stdout.strip()).resolve()
    return start.resolve()


def iter_markdown_lines(path: Path):
    in_fence = False
    for number, line in enumerate(
        path.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield number, line


def check_links(root: Path, path: Path) -> list[str]:
    errors: list[str] = []
    for number, line in iter_markdown_lines(path):
        for match in LINK_RE.finditer(line):
            raw = match.group(1).strip()
            if raw.startswith("<") and ">" in raw:
                raw = raw[1 : raw.index(">")]
            if not raw or raw.startswith("#") or SCHEME_RE.match(raw):
                continue
            if any(marker in raw for marker in ("<", ">", "{", "}", "*")):
                continue
            target = unquote(raw.split("#", 1)[0])
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                errors.append(
                    f"{path.relative_to(root)}:{number}: broken link -> {raw}"
                )
    return errors


def audit(root: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    agents = root / "AGENTS.md"
    if not agents.is_file():
        errors.append("AGENTS.md is missing")
    else:
        size = agents.stat().st_size
        print(f"AGENTS.md: {size} bytes")
        if size > ROOT_MAX_BYTES:
            errors.append(
                f"AGENTS.md exceeds {ROOT_MAX_BYTES} bytes ({size} bytes)"
            )

    for relative in REQUIRED_DOCS:
        path = root / relative
        if not path.is_file():
            warnings.append(f"{relative} is missing")
        else:
            print(f"{relative}: {path.stat().st_size} bytes")

    for relative in ENTRYPOINTS:
        path = root / relative
        if not path.is_file():
            continue
        size = path.stat().st_size
        print(f"{relative}: {size} bytes")
        if size > ENTRY_MAX_BYTES:
            warnings.append(
                f"{relative} exceeds {ENTRY_MAX_BYTES} bytes ({size} bytes)"
            )

    markdown_paths: list[Path] = []
    candidates = [agents, root / "README.md"]
    candidates.extend((root / relative) for relative in ENTRYPOINTS)
    ai_dir = root / "docs" / "ai"
    if ai_dir.is_dir():
        candidates.extend(sorted(ai_dir.glob("*.md")))
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen and path.is_file():
            seen.add(resolved)
            markdown_paths.append(path)
    for path in markdown_paths:
        errors.extend(check_links(root, path))
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--strict", action="store_true", help="Treat warnings as failures."
    )
    args = parser.parse_args()
    root = find_root(args.root)
    print(f"Repository: {root}")
    errors, warnings = audit(root)
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    failed = bool(errors) or (args.strict and bool(warnings))
    print(
        "Context audit: "
        + ("FAILED" if failed else "OK")
        + f" ({len(errors)} errors, {len(warnings)} warnings)"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
