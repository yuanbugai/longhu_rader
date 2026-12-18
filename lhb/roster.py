"""知名游资席位标签。标签为公开资料估算归并，可自行编辑 data/famous_seats.json。"""

from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import DATA_DIR, ROSTER_PATH, ROSTER_TEMPLATE_PATH

_COMPANY_SUFFIXES = (
    "股份有限公司",
    "有限责任公司",
    "有限公司",
)


def normalize_seat_name(name: str | None) -> str:
    text = str(name or "")
    text = re.sub(r"\s+", "", text)
    for suffix in _COMPANY_SUFFIXES:
        text = text.replace(suffix, "")
    text = text.replace("（", "(").replace("）", ")")
    return text


@dataclass(frozen=True)
class SeatPattern:
    alias: str
    style: str
    aka: tuple[str, ...]
    pattern: str
    display_name: str
    confidence: str
    basis: str
    note: str


@dataclass
class Roster:
    version: str = ""
    note: str = ""
    aliases: list[dict[str, Any]] = field(default_factory=list)
    patterns: list[SeatPattern] = field(default_factory=list)

    def match(self, dept_name: str | None) -> SeatPattern | None:
        normalized = normalize_seat_name(dept_name)
        if not normalized:
            return None
        for pattern in self.patterns:
            if pattern.pattern in normalized:
                return pattern
        return None

    def alias_info(self, alias: str) -> dict[str, Any] | None:
        for item in self.aliases:
            if item.get("alias") == alias:
                return item
        return None

    def public_payload(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "note": self.note,
            "aliases": self.aliases,
            "seat_count": len(self.patterns),
        }


def build_roster(data: dict[str, Any]) -> Roster:
    aliases = data.get("aliases") or []
    patterns: list[SeatPattern] = []
    for item in aliases:
        alias = str(item.get("alias") or "").strip()
        if not alias:
            continue
        style = str(item.get("style") or "").strip()
        raw_aka = item.get("aka") or []
        if isinstance(raw_aka, str):
            raw_aka = [raw_aka]
        aka = tuple(str(value).strip() for value in raw_aka if str(value).strip())
        for seat in item.get("seats") or []:
            name = str(seat.get("name") or "").strip()
            normalized = normalize_seat_name(name)
            if not normalized:
                continue
            patterns.append(
                SeatPattern(
                    alias=alias,
                    style=style,
                    aka=aka,
                    pattern=normalized,
                    display_name=name,
                    confidence=str(seat.get("confidence") or "").strip(),
                    basis=str(seat.get("basis") or "").strip(),
                    note=str(seat.get("note") or "").strip(),
                )
            )
    # 长模式优先，避免短关键词吞掉完整营业部名。
    patterns.sort(key=lambda p: len(p.pattern), reverse=True)
    return Roster(
        version=str(data.get("version") or ""),
        note=str(data.get("note") or ""),
        aliases=aliases,
        patterns=patterns,
    )


_cache_lock = threading.Lock()
_cache: dict[str, Any] = {"key": None, "roster": None}


def ensure_roster_file() -> None:
    if ROSTER_PATH.exists():
        return
    ROSTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    ROSTER_PATH.write_text(
        ROSTER_TEMPLATE_PATH.read_text(encoding="utf-8"), encoding="utf-8"
    )


def load_roster(force: bool = False) -> Roster:
    ensure_roster_file()
    path: Path = ROSTER_PATH
    try:
        key = (str(path), path.stat().st_mtime_ns)
    except OSError:
        key = (str(ROSTER_TEMPLATE_PATH), 0)
        path = ROSTER_TEMPLATE_PATH
    with _cache_lock:
        if not force and _cache["key"] == key and _cache["roster"] is not None:
            return _cache["roster"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = json.loads(ROSTER_TEMPLATE_PATH.read_text(encoding="utf-8"))
    roster = build_roster(data)
    with _cache_lock:
        _cache["key"] = key
        _cache["roster"] = roster
    return roster


def reset_roster_cache() -> None:
    with _cache_lock:
        _cache["key"] = None
        _cache["roster"] = None
