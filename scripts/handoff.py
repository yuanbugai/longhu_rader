#!/usr/bin/env python3
"""Maintain a concise, repository-backed live handoff for cross-device work."""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_RELATIVE = Path("docs/ai/HANDOFF.md")
META_START = "<!-- HANDOFF_META_START -->"
META_END = "<!-- HANDOFF_META_END -->"
REQUIRED_SECTIONS = (
    "当前目标",
    "当前状态",
    "用户意图与约束",
    "已完成",
    "关键决策",
    "工作区变更",
    "验证结果",
    "下一步",
    "风险与待确认",
)
PLACEHOLDERS = ("TODO", "<待填写>", "[待填写]", "待补充")
SENSITIVE_NAMES = {
    ".env",
    "access_token.txt",
    "credentials.json",
    "holdings.json",
    "id_rsa",
    "secrets.json",
}
SENSITIVE_SUFFIXES = {".key", ".p12", ".pem", ".pfx"}
TEMPLATE = f"""# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

{META_START}
{META_END}

## 当前目标

<待填写：当前正在完成的用户目标>

## 当前状态

<待填写：进行中、已阻塞或已完成>

## 用户意图与约束

<待填写：必须遵守的偏好、边界和验收条件>

## 已完成

<待填写：本轮已经完成的关键工作>

## 关键决策

<待填写：已选择方案及原因>

## 工作区变更

<待填写：变更文件、分支和未提交状态；可运行 snapshot 自动补元数据>

## 验证结果

<待填写：实际运行的命令与结果，不要写未执行的检查>

## 下一步

<待填写：下一位 Agent 应立即执行的具体动作>

## 风险与待确认

<待填写：未解决问题、外部依赖和不能推断的事项>
"""


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def find_root(start: Path) -> Path:
    result = git(start, "rev-parse", "--show-toplevel")
    if result.returncode == 0:
        return Path(result.stdout.strip()).resolve()
    return start.resolve()


def changed_paths(root: Path) -> list[str]:
    result = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "-z",
        ],
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        return []
    tokens = [item.decode("utf-8", "replace") for item in result.stdout.split(b"\0")]
    tokens = [item for item in tokens if item]
    paths: list[str] = []
    index = 0
    while index < len(tokens):
        entry = tokens[index]
        if len(entry) < 4:
            index += 1
            continue
        status = entry[:2]
        paths.append(entry[3:])
        if status[0] in {"R", "C"} or status[1] in {"R", "C"}:
            index += 1
            if index < len(tokens):
                paths.append(tokens[index])
        index += 1
    return sorted(set(paths))


def is_sensitive(path: str) -> bool:
    item = Path(path)
    lower_name = item.name.lower()
    lower_parts = {part.lower() for part in item.parts}
    if lower_name == "holdings.json":
        return item.as_posix().lower() != "data/holdings.json"
    if lower_name in SENSITIVE_NAMES:
        return True
    if item.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    return any(part == ".env" or part.startswith(".env.") for part in lower_parts)


def metadata(root: Path, paths: list[str]) -> str:
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or "unknown"
    head = git(root, "rev-parse", "--short=12", "HEAD").stdout.strip() or "unborn"
    stamp = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    listed = ", ".join(f"`{path.replace('`', '')}`" for path in paths[:20])
    if len(paths) > 20:
        listed += f" 等 {len(paths)} 个文件"
    return "\n".join(
        [
            META_START,
            f"- 更新时间: {stamp}",
            f"- 分支: `{branch}`",
            f"- 基线提交: `{head}`",
            f"- 快照包含变更: {listed or '无'}",
            META_END,
        ]
    )


def update_metadata(text: str, block: str) -> str:
    if META_START in text and META_END in text:
        before = text.split(META_START, 1)[0]
        after = text.split(META_END, 1)[1]
        return before + block + after
    return block + "\n\n" + text


def section_content(text: str, heading: str) -> str | None:
    marker = f"## {heading}"
    lines = text.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == marker)
    except StopIteration:
        return None
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    content = "\n".join(lines[start + 1 : end]).strip()
    return content


def validate(text: str) -> list[str]:
    errors: list[str] = []
    if META_START not in text or META_END not in text:
        errors.append("缺少 HANDOFF_META 标记")
    for heading in REQUIRED_SECTIONS:
        content = section_content(text, heading)
        if content is None:
            errors.append(f"缺少章节: ## {heading}")
            continue
        if not content or any(token in content for token in PLACEHOLDERS):
            errors.append(f"章节尚未填写: ## {heading}")
    return errors


def handoff_path(root: Path, value: str | None) -> Path:
    return (root / (value or str(DEFAULT_RELATIVE))).resolve()


def command_init(root: Path, path: Path) -> int:
    if path.exists():
        print(f"Handoff already exists: {path}", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE, encoding="utf-8")
    print(f"Created handoff template: {path}")
    return 0


def command_snapshot(root: Path, path: Path) -> int:
    if not path.is_file():
        print(f"Handoff does not exist: {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8-sig")
    block = metadata(root, changed_paths(root))
    path.write_text(update_metadata(text, block), encoding="utf-8")
    print(f"Updated handoff metadata: {path}")
    return 0


def command_check(path: Path) -> int:
    if not path.is_file():
        print(f"Handoff does not exist: {path}", file=sys.stderr)
        return 1
    errors = validate(path.read_text(encoding="utf-8-sig"))
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"Handoff check: FAILED ({len(errors)} errors)")
        return 1
    print("Handoff check: OK")
    return 0


def command_show(root: Path, path: Path) -> int:
    if not path.is_file():
        print(f"Handoff does not exist: {path}", file=sys.stderr)
        return 1
    print(path.read_text(encoding="utf-8-sig"))
    status = git(root, "status", "--short")
    if status.stdout.strip():
        print("\n--- git status --short ---")
        print(status.stdout.rstrip())
    return 0


def command_checkpoint(
    root: Path, path: Path, message: str, push: bool
) -> int:
    if command_snapshot(root, path) != 0 or command_check(path) != 0:
        return 1
    paths = changed_paths(root)
    sensitive = [item for item in paths if is_sensitive(item)]
    if sensitive:
        print(
            "Refusing checkpoint because sensitive-looking paths are changed: "
            + ", ".join(sensitive),
            file=sys.stderr,
        )
        return 1
    if not paths:
        print("No changes to checkpoint.")
        return 0
    add = git(root, "add", "-A")
    if add.returncode != 0:
        print(add.stderr.strip(), file=sys.stderr)
        return add.returncode
    commit = git(root, "commit", "-m", message)
    if commit.returncode != 0:
        print((commit.stdout + commit.stderr).strip(), file=sys.stderr)
        return commit.returncode
    print(commit.stdout.strip())
    if push:
        pushed = git(root, "push")
        if pushed.returncode != 0:
            print((pushed.stdout + pushed.stderr).strip(), file=sys.stderr)
            return pushed.returncode
        print("Pushed checkpoint.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--file", help="Path relative to the repository root.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init")
    subparsers.add_parser("snapshot")
    subparsers.add_parser("check")
    subparsers.add_parser("show")
    checkpoint = subparsers.add_parser("checkpoint")
    checkpoint.add_argument("-m", "--message", required=True)
    checkpoint.add_argument("--push", action="store_true")
    args = parser.parse_args()

    root = find_root(args.root)
    path = handoff_path(root, args.file)
    if args.command == "init":
        return command_init(root, path)
    if args.command == "snapshot":
        return command_snapshot(root, path)
    if args.command == "check":
        return command_check(path)
    if args.command == "show":
        return command_show(root, path)
    return command_checkpoint(root, path, args.message, args.push)


if __name__ == "__main__":
    sys.exit(main())
