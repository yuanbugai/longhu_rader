"""Intraday minute-data price movement summary and anomaly feed.

The source is Tencent's public minute-line endpoint plus the live quote. The
feed is descriptive: rapid moves are detected from rolling 5-minute returns,
and limit-up/limit-down touches come from the exchange limit prices reported in
the live quote. It is not a predictive signal.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
from typing import Any

from . import quotes

_CACHE_TTL = 10.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()
_RAPID_5M_PCT = 3.0
_RAPID_COOLDOWN_MINUTES = 10
_MAX_EVENTS = 8
_DISCLAIMER = (
    "盘中异动基于腾讯分时与实时行情，只描述已经发生的价格/涨跌停变化，"
    "不代表后续走势，不构成投资建议。"
)


class IntradayError(RuntimeError):
    """盘中分时数据暂时不可用。"""


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _symbol(code: str) -> str:
    return quotes.market_prefix(code) + code


def fetch_minute(code: str) -> dict[str, Any]:
    """Fetch today's minute bars from Tencent."""
    symbol = _symbol(code)
    url = f"https://web.ifzq.gtimg.cn/appstock/app/minute/query?code={symbol}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Referer": "https://gu.qq.com/",
            "Accept": "*/*",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        raise IntradayError(f"腾讯分时获取失败：{exc}") from exc
    if payload.get("code") not in (0, "0", None):
        raise IntradayError("腾讯分时返回状态异常")
    root = (payload.get("data") or {}).get(symbol) or {}
    block = root.get("data") or {}
    raw_date = str(block.get("date") or "")
    if len(raw_date) == 8 and raw_date.isdigit():
        day = f"{raw_date[0:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
    else:
        day = ""
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line in block.get("data") or []:
        parts = str(line).split()
        if len(parts) < 2:
            continue
        minute = parts[0].strip()
        if not re.fullmatch(r"\d{4}", minute) or minute in seen:
            continue
        price = _float(parts[1])
        if price is None or price <= 0:
            continue
        seen.add(minute)
        rows.append(
            {
                "minute": minute,
                "time": f"{minute[:2]}:{minute[2:]}",
                "price": price,
                "cum_volume": _float(parts[2]) if len(parts) > 2 else None,
                "cum_amount": _float(parts[3]) if len(parts) > 3 else None,
            }
        )
    if not rows:
        raise IntradayError("腾讯分时没有返回当日数据")
    rows.sort(key=lambda item: item["minute"])
    return {"date": day, "rows": rows}


def _return_pct(prices: list[float], back: int) -> float | None:
    if len(prices) <= back:
        return None
    base = prices[-1 - back]
    if base <= 0:
        return None
    return (prices[-1] / base - 1.0) * 100.0


def _rapid_events(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prices = [row["price"] for row in rows]
    events: list[dict[str, Any]] = []
    up_active = False
    down_active = False
    last_up_index = -999
    last_down_index = -999
    for index in range(5, len(rows)):
        base = prices[index - 5]
        if base <= 0:
            continue
        ret = (prices[index] / base - 1.0) * 100.0
        is_up = ret >= _RAPID_5M_PCT
        is_down = ret <= -_RAPID_5M_PCT
        row = rows[index]
        if is_up and not up_active and index - last_up_index >= _RAPID_COOLDOWN_MINUTES:
            events.append(
                {
                    "minute": row["minute"],
                    "time": row["time"],
                    "type": "rapid_up",
                    "label": "快速拉升",
                    "detail": f"5分钟涨速 {ret:+.2f}%（{row['price']:.2f} 元）",
                    "tone": "up",
                }
            )
            last_up_index = index
        if is_down and not down_active and index - last_down_index >= _RAPID_COOLDOWN_MINUTES:
            events.append(
                {
                    "minute": row["minute"],
                    "time": row["time"],
                    "type": "rapid_down",
                    "label": "快速跳水",
                    "detail": f"5分钟跌速 {ret:+.2f}%（{row['price']:.2f} 元）",
                    "tone": "down",
                }
            )
            last_down_index = index
        up_active = is_up
        down_active = is_down
    return events


def _limit_events(
    rows: list[dict[str, Any]],
    quote: dict[str, Any] | None,
    minute_date: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not quote:
        return [], {
            "limit_up": None,
            "limit_down": None,
            "limit_state": None,
            "limit_state_label": "—",
            "touched_limit_up": False,
            "touched_limit_down": False,
        }
    limit_up = _float(quote.get("limit_up"))
    limit_down = _float(quote.get("limit_down"))
    quote_date = str(quote.get("timestamp") or "")[:10]
    if not limit_up or not limit_down or (minute_date and quote_date and minute_date != quote_date):
        return [], {
            "limit_up": limit_up if limit_up and limit_up > 0 else None,
            "limit_down": limit_down if limit_down and limit_down > 0 else None,
            "limit_state": None,
            "limit_state_label": "—",
            "touched_limit_up": False,
            "touched_limit_down": False,
        }
    events: list[dict[str, Any]] = []
    sealed_up = False
    sealed_down = False
    touched_up = False
    touched_down = False
    for row in rows:
        price = row["price"]
        at_up = price >= limit_up - 0.005
        at_down = price <= limit_down + 0.005
        if at_up:
            if not sealed_up:
                events.append(
                    {
                        "minute": row["minute"],
                        "time": row["time"],
                        "type": "limit_up_reseal" if touched_up else "limit_up",
                        "label": "回封涨停" if touched_up else "触及涨停",
                        "detail": f"涨停价 {limit_up:.2f} 元",
                        "tone": "up",
                    }
                )
                touched_up = True
            sealed_up = True
        elif sealed_up:
            events.append(
                {
                    "minute": row["minute"],
                    "time": row["time"],
                    "type": "limit_up_open",
                    "label": "涨停打开",
                    "detail": f"打开后价格 {price:.2f} 元",
                    "tone": "warn",
                }
            )
            sealed_up = False
        if at_down:
            if not sealed_down:
                events.append(
                    {
                        "minute": row["minute"],
                        "time": row["time"],
                        "type": "limit_down_reseal" if touched_down else "limit_down",
                        "label": "回封跌停" if touched_down else "触及跌停",
                        "detail": f"跌停价 {limit_down:.2f} 元",
                        "tone": "down",
                    }
                )
                touched_down = True
            sealed_down = True
        elif sealed_down:
            events.append(
                {
                    "minute": row["minute"],
                    "time": row["time"],
                    "type": "limit_down_open",
                    "label": "跌停打开",
                    "detail": f"打开后价格 {price:.2f} 元",
                    "tone": "warn",
                }
            )
            sealed_down = False

    price = _float(quote.get("price"))
    at_up_now = price is not None and price >= limit_up - 0.005
    at_down_now = price is not None and price <= limit_down + 0.005
    if at_up_now:
        limit_state, limit_state_label = "limit_up", "封涨停"
    elif touched_up:
        limit_state, limit_state_label = "limit_up_open", "涨停开板"
    elif at_down_now:
        limit_state, limit_state_label = "limit_down", "封跌停"
    elif touched_down:
        limit_state, limit_state_label = "limit_down_open", "跌停开板"
    else:
        limit_state, limit_state_label = "normal", "正常"
    return events, {
        "limit_up": limit_up,
        "limit_down": limit_down,
        "limit_state": limit_state,
        "limit_state_label": limit_state_label,
        "touched_limit_up": touched_up,
        "touched_limit_down": touched_down,
    }


def build_intraday(
    code: str,
    quote: dict[str, Any] | None,
    minute: dict[str, Any] | None,
    *,
    quote_error: str = "",
    minute_error: str = "",
) -> dict[str, Any]:
    rows = (minute or {}).get("rows") or []
    minute_date = str((minute or {}).get("date") or "")
    quote_date = str((quote or {}).get("timestamp") or "")[:10]
    prices = [row["price"] for row in rows]
    names = (quote or {}).get("name") or ""
    current_price = _float((quote or {}).get("price"))
    if current_price is None and prices:
        current_price = prices[-1]
    returns = {
        "ret_1min_pct": _return_pct(prices, 1),
        "ret_5min_pct": _return_pct(prices, 5),
        "ret_15min_pct": _return_pct(prices, 15),
    }
    series: list[dict[str, Any]] = []
    previous_volume = 0.0
    for row in rows:
        cum_volume = _float(row.get("cum_volume"))
        cum_amount = _float(row.get("cum_amount"))
        minute_volume = None
        if cum_volume is not None:
            if cum_volume >= previous_volume:
                minute_volume = cum_volume - previous_volume
            previous_volume = cum_volume
        average_price = None
        if cum_volume and cum_volume > 0 and cum_amount is not None:
            # Tencent's minute volume is in lots (1 lot = 100 shares) and the
            # amount is in yuan.
            average_price = cum_amount / (cum_volume * 100.0)
        series.append(
            {
                "time": row["time"],
                "price": row["price"],
                "avg": average_price,
                "volume": minute_volume,
            }
        )
    events: list[dict[str, Any]] = []
    limit_events: list[dict[str, Any]] = []
    limit_info = {
        "limit_up": None,
        "limit_down": None,
        "limit_state": None,
        "limit_state_label": "—",
        "touched_limit_up": False,
        "touched_limit_down": False,
    }
    if rows:
        events = _rapid_events(rows)
        limit_events, limit_info = _limit_events(rows, quote, minute_date)
        events.extend(limit_events)
        events.sort(key=lambda item: item["minute"], reverse=True)
        events = events[:_MAX_EVENTS]
    quote_high = _float((quote or {}).get("high")) or (max(prices) if prices else None)
    quote_low = _float((quote or {}).get("low")) or (min(prices) if prices else None)
    amplitude = _float((quote or {}).get("amplitude"))
    prev_close = _float((quote or {}).get("prev_close"))
    if amplitude is None and quote_high is not None and quote_low is not None and prev_close:
        amplitude = (quote_high - quote_low) / prev_close * 100.0
    as_of = ""
    if rows:
        as_of = f"{minute_date or quote_date} {rows[-1]['time']}".strip()
    elif quote_date:
        as_of = str((quote or {}).get("timestamp") or "")
    if rows and quote:
        source = "腾讯分时 + 实时行情"
    elif rows:
        source = "腾讯分时（实时行情暂不可用）"
    else:
        source = "实时行情（分时暂不可用）"
    return {
        "code": code,
        "name": names or code,
        "date": minute_date or quote_date,
        "as_of": as_of,
        "source": source,
        "available": bool(rows),
        "quote_error": quote_error or None,
        "minute_error": minute_error or None,
        "current": {
            "price": current_price,
            "change": _float((quote or {}).get("change")),
            "change_pct": _float((quote or {}).get("change_pct")),
            "open": _float((quote or {}).get("open")),
            "high": quote_high,
            "low": quote_low,
            "prev_close": prev_close,
            "amplitude_pct": amplitude,
            "turnover_pct": _float((quote or {}).get("turnover")),
            "volume_ratio": _float((quote or {}).get("volume_ratio")),
            "amount": _float((quote or {}).get("amount")),
            "volume": _float((quote or {}).get("volume")),
        },
        "intraday": {
            **returns,
            "minute_high": max(prices) if prices else None,
            "minute_low": min(prices) if prices else None,
            "minute_count": len(rows),
            "last_minute": rows[-1]["time"] if rows else None,
            "series": series,
            **limit_info,
            "thresholds": {
                "rapid_5m_pct": _RAPID_5M_PCT,
                "rapid_cooldown_minutes": _RAPID_COOLDOWN_MINUTES,
            },
        },
        "events": events,
        "disclaimer": _DISCLAIMER,
    }


def fetch_intraday(code: str, *, use_cache: bool = True) -> dict[str, Any]:
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise IntradayError("股票代码格式不正确")
    now = time.monotonic()
    if use_cache:
        with _cache_lock:
            cached = _cache.get(code)
            if cached and now - cached[0] < _CACHE_TTL:
                return dict(cached[1])
    quote_error = ""
    minute_error = ""
    quote: dict[str, Any] | None = None
    minute: dict[str, Any] | None = None
    try:
        quote = quotes.fetch_quote(code)
    except Exception as exc:  # noqa: BLE001
        quote_error = str(exc) or "实时行情暂时不可用"
    try:
        minute = fetch_minute(code)
    except Exception as exc:  # noqa: BLE001
        minute_error = str(exc) or "分时数据暂时不可用"
    if quote is None and minute is None:
        raise IntradayError("盘中分时与实时行情暂不可用")
    payload = build_intraday(
        code,
        quote,
        minute,
        quote_error=quote_error,
        minute_error=minute_error,
    )
    with _cache_lock:
        _cache[code] = (time.monotonic(), payload)
    return dict(payload)
