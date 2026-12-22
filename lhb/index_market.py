"""大盘指数状态与异动监控，使用东方财富公开指数行情。"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any

from . import config

_INDICES = (
    ("000001", "上证指数", "1.000001"),
    ("399001", "深证成指", "0.399001"),
    ("399006", "创业板指", "0.399006"),
    ("000688", "科创50", "1.000688"),
)
_URL = "https://push2.eastmoney.com/api/qt/stock/get"
_FIELDS = "f43,f44,f45,f46,f47,f48,f57,f58,f60,f86"
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://quote.eastmoney.com/",
}
_CACHE_TTL = 12.0
_cache_lock = threading.Lock()
_cache: tuple[float, dict[str, Any]] | None = None


class IndexMarketError(RuntimeError):
    """大盘行情暂不可用。"""


def _num(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _fetch_index(code: str, name: str, secid: str) -> dict[str, Any]:
    params = {"secid": secid, "fields": _FIELDS, "ut": "7eea3edcaed734bea9cbfc24409ed989"}
    request = urllib.request.Request(f"{_URL}?{urllib.parse.urlencode(params)}", headers=_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=6) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        raise IndexMarketError(f"指数 {name} 行情访问失败：{type(exc).__name__}") from exc
    block = payload.get("data") or {}
    if not isinstance(block, dict) or not block:
        raise IndexMarketError(f"指数 {name} 暂无行情")
    price = _num(block.get("f43"))
    previous = _num(block.get("f60"))
    if price is None or previous is None or price <= 0 or previous <= 0:
        raise IndexMarketError(f"指数 {name} 行情字段不完整")
    # 东方财富指数行情价格用 0.01 元单位。
    price /= 100.0
    previous /= 100.0
    raw_timestamp = _num(block.get("f86"))
    timestamp = datetime.fromtimestamp(raw_timestamp, config.CN_TZ).isoformat(timespec="seconds") if raw_timestamp else config.now_cn().isoformat(timespec="seconds")
    return {
        "code": code,
        "code": code,
        "name": str(block.get("f58") or name),
        "price": round(price, 2),
        "prev_close": round(previous, 2),
        "change": round(price - previous, 2),
        "change_pct": round((price / previous - 1.0) * 100.0, 2),
        "timestamp": timestamp,
    }


def _status(items: list[dict[str, Any]]) -> tuple[str, str]:
    if not items:
        return "unknown", "指数行情暂不可用"
    average = sum(float(item["change_pct"]) for item in items) / len(items)
    if average >= 1.2:
        return "strong", "大盘强势上行"
    if average >= 0.35:
        return "up", "大盘偏强"
    if average <= -1.2:
        return "weak", "大盘明显走弱"
    if average <= -0.35:
        return "down", "大盘偏弱"
    return "flat", "大盘震荡"


def _anomalies(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for item in items:
        change = float(item["change_pct"])
        if change >= 2.5:
            result.append({"key": f"{item['code']}:surge", "code": item["code"], "name": item["name"], "tone": "up", "label": "指数大幅拉升", "change_pct": change})
        elif change <= -2.5:
            result.append({"key": f"{item['code']}:drop", "code": item["code"], "name": item["name"], "tone": "down", "label": "指数大幅下挫", "change_pct": change})
        elif change >= 1.5:
            result.append({"key": f"{item['code']}:surge", "code": item["code"], "name": item["name"], "tone": "up", "label": "指数快速走强", "change_pct": change})
        elif change <= -1.5:
            result.append({"key": f"{item['code']}:drop", "code": item["code"], "name": item["name"], "tone": "down", "label": "指数快速走弱", "change_pct": change})
    return result


def _build_payload(items: list[dict[str, Any]], errors: list[dict[str, str]] | None = None) -> dict[str, Any]:
    status_key, status_label = _status(items)
    return {
        "items": items,
        "status": {"key": status_key, "label": status_label},
        "average_change_pct": round(sum(float(item["change_pct"]) for item in items) / len(items), 2) if items else None,
        "anomalies": _anomalies(items),
        "generated_at": config.now_cn().isoformat(timespec="seconds"),
        "source": "东方财富指数行情",
        "partial": bool(errors),
        "errors": errors or [],
        "disclaimer": "指数异动仅为公开行情阈值提醒，不代表后续走势，不构成投资建议。",
    }


def get_market_status(*, force: bool = False) -> dict[str, Any]:
    global _cache
    now = time.monotonic()
    with _cache_lock:
        if not force and _cache and now - _cache[0] < _CACHE_TTL:
            return _cache[1]
    items: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=len(_INDICES)) as pool:
        futures = {pool.submit(_fetch_index, *entry): entry[0] for entry in _INDICES}
        for future in as_completed(futures):
            try:
                items.append(future.result())
            except IndexMarketError as exc:
                errors.append({"code": futures[future], "error": str(exc)})
    order = {entry[0]: index for index, entry in enumerate(_INDICES)}
    items.sort(key=lambda item: order.get(item["code"], 999))
    if not items:
        raise IndexMarketError("大盘指数行情暂时不可用")
    payload = _build_payload(items, errors)
    with _cache_lock:
        _cache = (time.monotonic(), payload)
    return payload
