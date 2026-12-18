"""实时行情：腾讯行情为主，东方财富为备。"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, Iterable

from .config import CN_TZ, now_cn


class QuoteError(RuntimeError):
    """实时行情暂时不可用。"""


_CACHE_TTL = 3.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


def _to_float(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def market_prefix(code: str) -> str:
    if code.startswith("92"):
        return "bj"
    if code.startswith(("8", "4")):
        return "bj"
    if code.startswith(("5", "6", "9")):
        return "sh"
    return "sz"


def eastmoney_secid(code: str) -> str:
    return f"{'1' if market_prefix(code) == 'sh' else '0'}.{code}"


def _format_quote(
    *,
    code: str,
    name: str,
    price: float,
    prev_close: float | None,
    open_price: float | None,
    high: float | None,
    low: float | None,
    change: float | None,
    change_pct: float | None,
    timestamp: str,
    source: str,
    volume: float | None = None,
    amount: float | None = None,
    turnover: float | None = None,
    amplitude: float | None = None,
    limit_up: float | None = None,
    limit_down: float | None = None,
    volume_ratio: float | None = None,
    average_price: float | None = None,
) -> dict[str, Any]:
    if not price or price <= 0:
        raise QuoteError("实时价格无效")
    if change is None and prev_close:
        change = price - prev_close
    if change_pct is None and prev_close:
        change_pct = (price / prev_close - 1.0) * 100.0
    today = now_cn().date().isoformat()
    quote_date = timestamp[:10] if timestamp else ""
    return {
        "code": code,
        "name": name,
        "price": price,
        "change": change,
        "change_pct": change_pct,
        "open": open_price,
        "prev_close": prev_close,
        "high": high,
        "low": low,
        "timestamp": timestamp,
        "source": source,
        "is_stale": bool(quote_date and quote_date != today),
        "fetched_at": now_cn().isoformat(timespec="seconds"),
        "volume": volume,
        "amount": amount,
        "turnover": turnover,
        "amplitude": amplitude,
        "limit_up": limit_up,
        "limit_down": limit_down,
        "volume_ratio": volume_ratio,
        "average_price": average_price,
    }


def parse_tencent_quote(text: str, code: str) -> dict[str, Any]:
    if '"' not in text:
        raise QuoteError("腾讯行情返回格式异常")
    payload = text.split('"', 2)[1]
    fields = payload.split("~")
    if len(fields) < 35:
        raise QuoteError("腾讯行情字段不完整")
    price = _to_float(fields[3])
    if price is None:
        raise QuoteError("腾讯行情没有当前价")
    timestamp = ""
    raw_time = fields[30].strip()
    if re.fullmatch(r"\d{14}", raw_time):
        timestamp = f"{raw_time[0:4]}-{raw_time[4:6]}-{raw_time[6:8]} {raw_time[8:10]}:{raw_time[10:12]}:{raw_time[12:14]}"
    else:
        timestamp = now_cn().strftime("%Y-%m-%d %H:%M:%S")
    amount_wan = _to_float(fields[37]) if len(fields) > 37 else None
    return _format_quote(
        code=code,
        name=fields[1].strip() or code,
        price=price,
        prev_close=_to_float(fields[4]),
        open_price=_to_float(fields[5]),
        high=_to_float(fields[33]),
        low=_to_float(fields[34]),
        change=_to_float(fields[31]),
        change_pct=_to_float(fields[32]),
        timestamp=timestamp,
        source="tencent",
        volume=_to_float(fields[6]) if len(fields) > 6 else None,
        amount=amount_wan * 10000.0 if amount_wan is not None else None,
        turnover=_to_float(fields[38]) if len(fields) > 38 else None,
        amplitude=_to_float(fields[43]) if len(fields) > 43 else None,
        limit_up=_to_float(fields[47]) if len(fields) > 47 else None,
        limit_down=_to_float(fields[48]) if len(fields) > 48 else None,
        volume_ratio=_to_float(fields[49]) if len(fields) > 49 else None,
        average_price=_to_float(fields[51]) if len(fields) > 51 else None,
    )


def parse_eastmoney_quote(payload: dict[str, Any], code: str) -> dict[str, Any]:
    data = payload.get("data") or {}
    if not isinstance(data, dict) or not data:
        raise QuoteError("东方财富行情返回为空")
    price = _to_float(data.get("f43"))
    if price is None:
        raise QuoteError("东方财富行情没有当前价")
    raw_ts = _to_float(data.get("f86"))
    timestamp = ""
    if raw_ts:
        timestamp = datetime.fromtimestamp(raw_ts, CN_TZ).strftime("%Y-%m-%d %H:%M:%S")
    else:
        timestamp = now_cn().strftime("%Y-%m-%d %H:%M:%S")
    return _format_quote(
        code=str(data.get("f57") or code),
        name=str(data.get("f58") or code),
        price=price,
        prev_close=_to_float(data.get("f60")),
        open_price=_to_float(data.get("f46")),
        high=_to_float(data.get("f44")),
        low=_to_float(data.get("f45")),
        change=_to_float(data.get("f169")),
        change_pct=_to_float(data.get("f170")),
        timestamp=timestamp,
        source="eastmoney",
    )


def _get_bytes(url: str, *, referer: str, timeout: float = 6.0) -> bytes:
    headers = {**_HEADERS, "Referer": referer}
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def fetch_tencent(code: str) -> dict[str, Any]:
    symbol = market_prefix(code) + code
    raw = _get_bytes(f"https://qt.gtimg.cn/q={symbol}", referer="https://gu.qq.com/")
    text = raw.decode("gbk", errors="replace").strip()
    return parse_tencent_quote(text, code)


_TENCENT_LINE_RE = re.compile(r'^v_([a-z]{2})(\d{6})="(.*)";?$')


def parse_tencent_quotes(text: str) -> dict[str, dict[str, Any]]:
    """Parse a multi-symbol Tencent quote response keyed by stock code."""
    result: dict[str, dict[str, Any]] = {}
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line.startswith("v_"):
            continue
        match = _TENCENT_LINE_RE.match(line)
        if not match:
            continue
        code = match.group(2)
        try:
            result[code] = parse_tencent_quote(line, code)
        except QuoteError:
            continue
    return result


def fetch_quotes(codes: Iterable[str], batch_size: int = 50) -> dict[str, dict[str, Any]]:
    """Fetch a batch of Tencent quotes for signal scans.

    A missing code is normal for suspended stocks. If every request fails we
    raise QuoteError so callers do not mistake an upstream outage for "no
    signals".
    """
    clean_codes = sorted(
        {
            str(code).strip()
            for code in codes
            if re.fullmatch(r"\d{6}", str(code).strip())
        }
    )
    if not clean_codes:
        return {}
    result: dict[str, dict[str, Any]] = {}
    failures = 0
    batch_size = max(1, int(batch_size or 50))
    for start in range(0, len(clean_codes), batch_size):
        chunk = clean_codes[start : start + batch_size]
        symbols = [market_prefix(code) + code for code in chunk]
        try:
            raw = _get_bytes(
                "https://qt.gtimg.cn/q=" + ",".join(symbols),
                referer="https://gu.qq.com/",
                timeout=10.0,
            )
            text = raw.decode("gbk", errors="replace")
            result.update(parse_tencent_quotes(text))
        except Exception:  # noqa: BLE001
            failures += 1
    if not result and failures:
        raise QuoteError("批量实时行情暂时不可用")
    return result


def fetch_eastmoney(code: str) -> dict[str, Any]:
    params = {
        "secid": eastmoney_secid(code),
        "fields": "f43,f44,f45,f46,f57,f58,f60,f86,f169,f170",
        "fltt": "2",
        "invt": "2",
    }
    query = urllib.parse.urlencode(params)
    raw = _get_bytes(
        f"https://push2.eastmoney.com/api/qt/stock/get?{query}",
        referer="https://quote.eastmoney.com/",
    )
    payload = json.loads(raw.decode("utf-8", errors="replace"))
    return parse_eastmoney_quote(payload, code)


def fetch_quote(code: str) -> dict[str, Any]:
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise QuoteError("股票代码格式不正确")
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(code)
        if cached and now - cached[0] < _CACHE_TTL:
            return dict(cached[1])
    errors: list[str] = []
    for fetcher in (fetch_tencent, fetch_eastmoney):
        try:
            quote = fetcher(code)
            with _cache_lock:
                _cache[code] = (time.monotonic(), quote)
            return dict(quote)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{type(exc).__name__}: {exc}")
    raise QuoteError("实时行情暂时不可用（" + "；".join(errors[:2]) + "）")
