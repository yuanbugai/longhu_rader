"""Market-wide intraday price-event list from Eastmoney's public feed.

This powers the dashboard's "single-day intraday movers" list. Only price
events are queried (rapid rise/fall, abrupt sell-off and limit-up/down
changes); big-order/volume events are intentionally excluded. The feed is
filtered to the stock codes currently in the Longhu window so every row can be
opened in the app.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from . import config

_UT = "7eea3edcaed734bea9cbfc24409ed989"
_PAGE_SIZE = 5000
_CACHE_TTL = 12.0
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://quote.eastmoney.com/changes/",
    "Accept": "*/*",
}
_EVENT_TYPES = {
    "8201": {"label": "火箭发射", "tone": "up"},
    "8202": {"label": "快速反弹", "tone": "up"},
    "8203": {"label": "高台跳水", "tone": "down"},
    "8204": {"label": "加速下跌", "tone": "down"},
    "4": {"label": "封涨停板", "tone": "up"},
    "16": {"label": "打开涨停板", "tone": "warn"},
    "8": {"label": "封跌停板", "tone": "down"},
    "32": {"label": "打开跌停板", "tone": "warn"},
}
_CRITERIA = (
    "价格类盘口异动：火箭发射、快速反弹、高台跳水、加速下跌、"
    "封涨停板、打开涨停板、封跌停板、打开跌停板；覆盖当前窗口的热门股，"
    "按最新异动时间排序。"
)
_DISCLAIMER = (
    "盘口异动由东方财富公开接口提供，只描述已经发生的盘面事件，"
    "不代表后续走势，不构成投资建议。"
)
_cache: dict[str, Any] = {}
_cache_lock = threading.Lock()
_fetch_lock = threading.Lock()


def event_type_labels() -> list[str]:
    return [item["label"] for item in _EVENT_TYPES.values()]


def _parse_time(value: Any) -> tuple[str, int]:
    raw = str(value or "").strip()
    if raw.isdigit():
        raw = raw.zfill(6)
    if len(raw) < 4:
        return "", 0
    try:
        hour = int(raw[0:2])
        minute = int(raw[2:4])
        second = int(raw[4:6]) if len(raw) >= 6 else 0
    except ValueError:
        return "", 0
    return f"{hour:02d}:{minute:02d}", hour * 3600 + minute * 60 + second


def _fetch_type(type_code: str) -> list[dict[str, Any]]:
    """Fetch one Eastmoney event type, paging if the feed exceeds one page."""
    meta = _EVENT_TYPES[type_code]
    events: list[dict[str, Any]] = []
    for page in range(3):
        params = {
            "type": type_code,
            "pageindex": str(page),
            "pagesize": str(_PAGE_SIZE),
            "ut": _UT,
            "dpt": "wzchanges",
        }
        url = "https://push2ex.eastmoney.com/getAllStockChanges?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers=_HEADERS)
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
        if payload.get("rc") not in (0, "0", None):
            raise RuntimeError(f"Eastmoney rc={payload.get('rc')}")
        block = payload.get("data") or {}
        rows = block.get("allstock") or []
        total = int(block.get("tc") or 0)
        for row in rows:
            code = str(row.get("c") or "").strip()
            if not code.isdigit():
                continue
            code = code.zfill(6)
            time_text, time_seconds = _parse_time(row.get("tm"))
            if not time_text:
                continue
            events.append(
                {
                    "code": code,
                    "name": str(row.get("n") or code),
                    "type_code": type_code,
                    "label": meta["label"],
                    "tone": meta["tone"],
                    "time": time_text,
                    "time_seconds": time_seconds,
                    "tm": str(row.get("tm") or ""),
                }
            )
        if not rows or len(rows) < _PAGE_SIZE or (total and (page + 1) * _PAGE_SIZE >= total):
            break
    return events


def _load_events() -> dict[str, Any]:
    now = time.monotonic()
    with _cache_lock:
        cached = dict(_cache)
        if cached and time.monotonic() - cached.get("_loaded", 0.0) < _CACHE_TTL:
            return cached
    with _fetch_lock:
        with _cache_lock:
            cached = dict(_cache)
            if cached and time.monotonic() - cached.get("_loaded", 0.0) < _CACHE_TTL:
                return cached
        events: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {
                pool.submit(_fetch_type, type_code): type_code
                for type_code in _EVENT_TYPES
            }
            for future in as_completed(futures):
                type_code = futures[future]
                try:
                    events.extend(future.result())
                except Exception as exc:  # noqa: BLE001
                    errors.append({"type": type_code, "error": type(exc).__name__})
        payload = {
            "_loaded": time.monotonic(),
            "events": events,
            "errors": errors,
            "generated_at": config.now_cn().isoformat(timespec="seconds"),
        }
        with _cache_lock:
            _cache.clear()
            _cache.update(payload)
        return payload


def _is_st_name(name: Any) -> bool:
    compact = re.sub(r"\s+", "", str(name or "")).upper()
    return bool(re.match(r"^(?:\*?ST|S\*?ST|SST)", compact))


def _is_chinext_code(code: str) -> bool:
    return code.startswith(("300", "301"))


def _criteria_text(exclude_st: bool, exclude_chinext: bool) -> str:
    excluded = []
    if exclude_st:
        excluded.append("ST、*ST、S*ST/SST")
    if exclude_chinext:
        excluded.append("创业板（300/301 开头代码）")
    return f"{_CRITERIA}；排除" + "、".join(excluded) if excluded else _CRITERIA


def _empty_payload(universe: int = 0, *, criteria: str = _CRITERIA) -> dict[str, Any]:
    return {
        "items": [],
        "total": 0,
        "universe": universe,
        "event_count": 0,
        "event_types": event_type_labels(),
        "generated_at": config.now_cn().isoformat(timespec="seconds"),
        "latest_event_time": "",
        "source": "东方财富盘口异动",
        "criteria": criteria,
        "disclaimer": _DISCLAIMER,
        "partial": False,
        "errors": [],
    }


def build_anomalies(
    codes: set[str] | list[str],
    names: dict[str, str] | None = None,
    *,
    max_items: int = 0,
    exclude_st: bool = False,
    exclude_chinext: bool = False,
) -> dict[str, Any]:
    criteria = _criteria_text(exclude_st, exclude_chinext)
    names = {
        str(code).strip().zfill(6): str(name or "")
        for code, name in (names or {}).items()
        if str(code).strip()
    }
    code_set = {str(code).strip().zfill(6) for code in codes if str(code).strip()}
    if exclude_chinext:
        code_set = {code for code in code_set if not _is_chinext_code(code)}
    if not code_set:
        return _empty_payload(criteria=criteria)
    payload = _load_events()
    if exclude_st:
        event_names = {
            str(event.get("code") or "").strip().zfill(6): str(event.get("name") or "")
            for event in payload.get("events") or []
            if event.get("code")
        }
        code_set = {
            code
            for code in code_set
            if not (_is_st_name(names.get(code)) or _is_st_name(event_names.get(code)))
        }
    if not code_set:
        return _empty_payload(criteria=criteria)
    grouped: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str, str]] = set()
    for event in payload.get("events") or []:
        code = event["code"]
        if code not in code_set:
            continue
        dedupe_key = (code, event["type_code"], event["tm"])
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        bucket = grouped.setdefault(
            code,
            {"name": names.get(code) or event.get("name") or code, "events": []},
        )
        bucket["events"].append(event)

    items: list[dict[str, Any]] = []
    for code, bucket in grouped.items():
        events = bucket["events"]
        by_type: dict[str, dict[str, Any]] = {}
        for event in events:
            type_code = event["type_code"]
            rec = by_type.setdefault(
                type_code,
                {
                    "type_code": type_code,
                    "label": event["label"],
                    "tone": event["tone"],
                    "time": event["time"],
                    "time_seconds": event["time_seconds"],
                    "count": 0,
                },
            )
            rec["count"] += 1
            if event["time_seconds"] > rec["time_seconds"]:
                rec["time"] = event["time"]
                rec["time_seconds"] = event["time_seconds"]
        tags = sorted(
            by_type.values(),
            key=lambda rec: (-rec["time_seconds"], -rec["count"], rec["label"]),
        )
        latest = tags[0]
        latest_seconds = max(event["time_seconds"] for event in events)
        items.append(
            {
                "code": code,
                "name": bucket["name"],
                "latest_time": latest["time"],
                "latest_label": latest["label"],
                "latest_tone": latest["tone"],
                "latest_type_code": latest["type_code"],
                "event_count": len(events),
                "tags": [
                    {
                        "type_code": rec["type_code"],
                        "label": rec["label"],
                        "tone": rec["tone"],
                        "time": rec["time"],
                        "count": rec["count"],
                    }
                    for rec in tags
                ],
                "_latest_seconds": latest_seconds,
            }
        )
    items.sort(
        key=lambda item: (-item["_latest_seconds"], -item["event_count"], item["code"])
    )
    total = len(items)
    if max_items and total > max_items:
        items = items[:max_items]
    for item in items:
        item.pop("_latest_seconds", None)
    latest_event_time = max(
        (event["time"] for event in payload.get("events") or [] if event["code"] in code_set),
        default="",
    )
    errors = payload.get("errors") or []
    return {
        "items": items,
        "total": total,
        "universe": len(code_set),
        "event_count": len(seen),
        "event_types": event_type_labels(),
        "generated_at": payload.get("generated_at") or config.now_cn().isoformat(timespec="seconds"),
        "latest_event_time": latest_event_time,
        "source": "东方财富盘口异动",
        "criteria": criteria,
        "disclaimer": _DISCLAIMER,
        "partial": bool(errors),
        "errors": errors,
    }
