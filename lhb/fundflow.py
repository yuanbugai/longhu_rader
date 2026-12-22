"""个股资金流向：超大单 / 大单 / 中单 / 小单，按日汇总。

数据源：新浪财经资金流向。
- 历史交易日：``MoneyFlow.ssl_qsfx_lscjfb``，包含各档成交额与净额。
  各档流入/流出由 (成交额 ± 净额) / 2 拆分，净额 = 流入 - 流出。
- 当日盘中：``MoneyFlow.ssi_ssfx_flzjtj``，包含各档主动买入/卖出金额。
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import time as dt_time
from typing import Any

from . import quotes
from .config import now_cn


class FundFlowError(RuntimeError):
    """资金流向暂时不可用。"""


_CATEGORIES = (
    ("super_large", "超大单", "r0"),
    ("large", "大单", "r1"),
    ("medium", "中单", "r2"),
    ("small", "小单", "r3"),
)
_HISTORY_URL = (
    "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
    "MoneyFlow.ssl_qsfx_lscjfb"
)
_CURRENT_URL = (
    "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
    "MoneyFlow.ssi_ssfx_flzjtj"
)
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://finance.sina.com.cn/",
    "Accept": "*/*",
}
_CACHE_TTL = 30.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()
class FundFlowError(RuntimeError):
    """资金流向暂时不可用。"""


def classify_flow_price(day: dict[str, Any] | None, change_pct: Any) -> dict[str, str]:
    """Classify today's main-flow direction together with the stock move."""
    if not isinstance(day, dict) or day.get("error"):
        return {"key": "数据不足", "tone": "muted", "label": "资金流向暂不可用，暂不作方向判断"}
    try:
        change = float(change_pct)
    except (TypeError, ValueError):
        return {"key": "数据不足", "tone": "muted", "label": "资金或涨跌数据不足，暂不作方向判断"}
    try:
        net = float(day.get("main_net"))
    except (TypeError, ValueError):
        net = float(day.get("total_net")) if day.get("total_net") is not None else float("nan")
    if not (net == net and change == change):
        return {"key": "数据不足", "tone": "muted", "label": "资金或涨跌数据不足，暂不作方向判断"}
    if net > 0 and change > 0:
        return {"key": "看多", "tone": "up", "label": "资金流入且股价上涨 · 看多"}
    if net > 0 and change < 0:
        return {"key": "观察", "tone": "watch", "label": "资金流入但股价下跌 · 观察"}
    if net < 0 and change > 0:
        return {"key": "风险", "tone": "risk", "label": "资金流出但股价上涨 · 风险"}
    if net < 0 and change < 0:
        return {"key": "看空", "tone": "down", "label": "资金流出且股价下跌 · 看空"}
    return {"key": "中性", "tone": "flat", "label": "资金流或股价方向不明显 · 暂不作判断"}


_CURRENT_CACHE_TTL = 20.0
_current_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_current_cache_lock = threading.Lock()


def _num(value: Any) -> float:
    if value is None or value == "" or value == "-":
        return 0.0
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number else 0.0


def _fetch_json(url: str, *, params: dict[str, str] | None = None) -> Any:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(request, timeout=9) as response:
        raw = response.read()
    return json.loads(raw.decode("gb18030", errors="replace"))


def _symbol(code: str) -> str:
    return quotes.market_prefix(code) + code


def _category(key: str, label: str, inflow: float, outflow: float) -> dict[str, Any]:
    inflow = max(0.0, inflow)
    outflow = max(0.0, outflow)
    return {
        "key": key,
        "label": label,
        "inflow": inflow,
        "outflow": outflow,
        "net": inflow - outflow,
    }


def _build_day(
    *,
    date: str,
    close: float,
    change_pct: float,
    categories: dict[str, dict[str, Any]],
    session: str,
    intraday: bool,
    source: str,
) -> dict[str, Any]:
    values = [categories[key] for key, _, _ in _CATEGORIES]
    total_inflow = sum(item["inflow"] for item in values)
    total_outflow = sum(item["outflow"] for item in values)
    total_net = sum(item["net"] for item in values)
    main_net = categories["super_large"]["net"] + categories["large"]["net"]
    retail_net = categories["medium"]["net"] + categories["small"]["net"]
    return {
        "date": date,
        "session": session,
        "intraday": intraday,
        "source": source,
        "close": close,
        "change_pct": change_pct,
        "categories": categories,
        "total_inflow": total_inflow,
        "total_outflow": total_outflow,
        "total_net": total_net,
        "main_net": main_net,
        "retail_net": retail_net,
    }


def _day_from_history(item: dict[str, Any]) -> dict[str, Any]:
    categories: dict[str, dict[str, Any]] = {}
    for key, label, prefix in _CATEGORIES:
        total = _num(item.get(prefix))
        net = _num(item.get(prefix + "_net"))
        inflow = (total + net) / 2.0
        outflow = total - inflow
        categories[key] = _category(key, label, inflow, outflow)
    return _build_day(
        date=str(item.get("opendate") or ""),
        close=_num(item.get("trade")),
        change_pct=_num(item.get("changeratio")) * 100.0,
        categories=categories,
        session="收盘",
        intraday=False,
        source="sina_history",
    )


def _day_from_current(item: dict[str, Any], quote: dict[str, Any] | None) -> dict[str, Any]:
    categories: dict[str, dict[str, Any]] = {}
    for key, label, prefix in _CATEGORIES:
        inflow = _num(item.get(prefix + "_in"))
        outflow = _num(item.get(prefix + "_out"))
        categories[key] = _category(key, label, inflow, outflow)
    now = now_cn()
    quote_date = str((quote or {}).get("timestamp") or "")[:10] or now.date().isoformat()
    return _build_day(
        date=quote_date,
        close=_num((quote or {}).get("price") or item.get("trade")),
        change_pct=_num((quote or {}).get("change_pct") or _num(item.get("changeratio")) * 100.0),
        categories=categories,
        session="盘中" if now.time() < dt_time(15, 0) else "收盘",
        intraday=True,
        source="sina_intraday",
    )


def _fetch_history_rows(code: str, limit: int) -> list[dict[str, Any]]:
    payload = _fetch_json(
        _HISTORY_URL,
        params={
            "page": "1",
            "num": str(max(limit, 2)),
            "sort": "opendate",
            "asc": "0",
            "daima": _symbol(code),
        },
    )
    if not isinstance(payload, list):
        raise FundFlowError("新浪资金流向返回格式异常")
    return [item for item in payload if isinstance(item, dict) and item.get("opendate")]


def _fetch_current(code: str) -> dict[str, Any]:
    payload = _fetch_json(_CURRENT_URL, params={"daima": _symbol(code)})
    if not isinstance(payload, dict) or any(key.startswith("__ERROR") for key in payload):
        raise FundFlowError("新浪实时资金流向暂不可用")
    if "r0_in" not in payload:
        raise FundFlowError("新浪实时资金流向返回为空")
    return payload


def fetch_intraday_fund_flow(code: str, *, quote: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fetch only today's fund-flow buckets, reusing a quote when available."""
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise FundFlowError("股票代码格式不正确")
    now = time.monotonic()
    with _current_cache_lock:
        cached = _current_cache.get(code)
        if cached and now - cached[0] < _CURRENT_CACHE_TTL:
            return dict(cached[1])
    if quote is None:
        quote = quotes.fetch_quote(code)
    current = _fetch_current(code)
    day = _day_from_current(current, quote)
    with _current_cache_lock:
        _current_cache[code] = (time.monotonic(), day)
    return dict(day)


def _summarize(days: list[dict[str, Any]]) -> dict[str, Any]:
    def total(field: str, count: int) -> float:
        return sum(_num(day.get(field)) for day in days[-count:])

    return {
        "days": len(days),
        "start": days[0]["date"] if days else None,
        "end": days[-1]["date"] if days else None,
        "main_net_5d": total("main_net", 5),
        "main_net_10d": total("main_net", 10),
        "total_inflow_5d": total("total_inflow", 5),
        "total_outflow_5d": total("total_outflow", 5),
        "total_net_5d": total("total_net", 5),
    }


def fetch_fund_flow(code: str, *, days: int = 10) -> dict[str, Any]:
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise FundFlowError("股票代码格式不正确")
    days = max(2, min(int(days), 60))
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(code)
        if cached and now - cached[0] < _CACHE_TTL:
            return dict(cached[1])

    history = _fetch_history_rows(code, days + 2)
    history_days = [_day_from_history(item) for item in history]
    history_days.sort(key=lambda item: item["date"])
    latest_history_date = history_days[-1]["date"] if history_days else ""

    appended = False
    quote: dict[str, Any] | None = None
    try:
        quote = quotes.fetch_quote(code)
    except Exception:  # noqa: BLE001
        quote = None
    if quote:
        quote_date = str(quote.get("timestamp") or "")[:10]
        can_add_current = (
            quote_date
            and quote_date > latest_history_date
            and not quote.get("is_stale")
            and now_cn().time() >= dt_time(9, 30)
        )
        if can_add_current:
            try:
                current = _fetch_current(code)
                history_days.append(_day_from_current(current, quote))
                appended = True
            except Exception:  # noqa: BLE001
                appended = False

    history_days.sort(key=lambda item: item["date"])
    history_days = history_days[-days:]
    if not history_days:
        raise FundFlowError("暂时没有资金流向数据")
    payload = {
        "code": code,
        "source": "新浪财经资金流向",
        "unit": "元",
        "intraday_included": appended,
        "generated_at": now_cn().isoformat(timespec="seconds"),
        "days": history_days,
        "summary": _summarize(history_days),
    }
    with _cache_lock:
        _cache[code] = (time.monotonic(), payload)
    return dict(payload)
