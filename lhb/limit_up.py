"""涨停打板池：基于东方财富公开涨停板行情接口。

提供与通达信移动端“打板”页类似的观察视角：
竞价、涨停板、冲刺涨停、连板池、炸板池、强势股池。
所有数据均来自公开接口，只做规则化整理，不构成投资建议。
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Any

from . import config, quotes

_UT = "7eea3edcaed734bea9cbfc24409ed989"
_POOL_URL = "https://push2ex.eastmoney.com/getTopic{kind}Pool"
_CLIST_URL = "https://push2.eastmoney.com/api/qt/clist/get"
_PAGE_SIZE = 500
_CLIST_PAGE_SIZE = 100
_MAX_CLIST_PAGES = 1
_CLIST_FIELDS = (
    "f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,"
    "f20,f21,f22,f24,f25,f26,f62,f184"
)
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://quote.eastmoney.com/ztb/",
    "Accept": "*/*",
}
_TAB_LABELS = {
    "auction": "竞价",
    "zt": "涨停板",
    "sprint": "冲刺涨停",
    "lianban": "连板池",
    "zb": "炸板池",
    "qs": "强势股池",
}
_TAB_ORDER = ("auction", "zt", "sprint", "lianban", "zb", "qs")
_CACHE_TTL_LIVE = 8.0
_CACHE_TTL_HISTORY = 300.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()
_fetch_lock = threading.Lock()

_NOTE = (
    "竞价页的“涨停委买额”暂以东方财富涨停池封单额近似；"
    "竞价涨幅按当日开盘价相对昨收计算，仅在有当日实时行情时可用。"
)
_DISCLAIMER = (
    "打板池数据来自东方财富公开涨停板行情接口，按公开字段做规则化整理；"
    "涨停、炸板与连板均可能快速变化，仅作盘面研究参考，不构成投资建议。"
)


class LimitUpError(RuntimeError):
    """涨停板数据暂时不可用。"""


def _fetch_json(url: str, params: dict[str, Any], *, label: str, timeout: float = 12.0) -> dict[str, Any]:
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(full_url, headers=_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except Exception as exc:  # noqa: BLE001 - 网络接口异常类型较多
        raise LimitUpError(f"{label}访问失败：{type(exc).__name__}") from exc
    try:
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError as exc:
        raise LimitUpError(f"{label}返回格式异常") from exc
    if not isinstance(payload, dict):
        raise LimitUpError(f"{label}返回格式异常")
    if payload.get("rc") not in (0, "0", None):
        raise LimitUpError(f"{label}返回异常 rc={payload.get('rc')}")
    return payload


def _fetch_pool(kind: str, date_compact: str) -> list[dict[str, Any]]:
    sort = "fbt:asc" if kind in {"ZT", "ZB"} else "zdp:desc"
    params = {
        "ut": _UT,
        "dpt": "wz.ztzt",
        "Pageindex": "0",
        "pagesize": str(_PAGE_SIZE),
        "sort": sort,
        "date": date_compact,
    }
    payload = _fetch_json(_POOL_URL.format(kind=kind), params, label=f"{kind}池")
    block = payload.get("data") or {}
    rows = block.get("pool") or []
    return [row for row in rows if isinstance(row, dict)]


def _fetch_clist_top() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for page in range(1, _MAX_CLIST_PAGES + 1):
        params = {
            "pn": str(page),
            "pz": str(_CLIST_PAGE_SIZE),
            "po": "1",
            "np": "1",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
            "fields": _CLIST_FIELDS,
        }
        payload = _fetch_json(_CLIST_URL, params, label="涨幅榜")
        block = payload.get("data") or {}
        page_rows = block.get("diff") or []
        if isinstance(page_rows, dict):
            page_rows = list(page_rows.values())
        page_rows = [row for row in page_rows if isinstance(row, dict)]
        rows.extend(page_rows)
        total = int(block.get("total") or 0)
        if not page_rows or (total and page * _CLIST_PAGE_SIZE >= total):
            break
    return rows


def _num(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _round(value: Any, digits: int = 2) -> float | None:
    number = _num(value)
    if number is None:
        return None
    return round(number, digits)


def _format_time(value: Any) -> str:
    if value is None or value == "" or value == "-":
        return ""
    raw = str(value).strip()
    try:
        numeric = int(float(raw))
    except (TypeError, ValueError):
        digits = "".join(ch for ch in raw if ch.isdigit())
        if not digits:
            return ""
        numeric = int(digits)
    if numeric <= 0:
        return ""
    text = f"{numeric:06d}"
    if len(text) > 6:
        return ""
    return f"{text[0:2]}:{text[2:4]}:{text[4:6]}"


def _normalize_date(value: str | None, today: datetime) -> str:
    if not value:
        return ""
    raw = str(value).strip()
    for fmt in ("%Y%m%d", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(raw, fmt)
        except ValueError:
            continue
        return parsed.strftime("%Y%m%d")
    raise LimitUpError("日期格式应为 YYYY-MM-DD 或 YYYYMMDD")


def _iso_date(date_compact: str) -> str:
    return f"{date_compact[0:4]}-{date_compact[4:6]}-{date_compact[6:8]}"


def _normalize_pool_row(row: dict[str, Any], kind: str) -> dict[str, Any]:
    code = str(row.get("c") or "").strip().zfill(6)
    price = _num(row.get("p"))
    limit_price = _num(row.get("ztp"))
    if price is not None:
        price = round(price / 1000.0, 3)
    if limit_price is not None:
        limit_price = round(limit_price / 1000.0, 3)
    board_count = int(_num(row.get("lbc")) or 0) if kind == "ZT" else 0
    stats = row.get("zttj") if isinstance(row.get("zttj"), dict) else {}
    stat_days = int(_num(stats.get("days")) or 0)
    stat_count = int(_num(stats.get("ct")) or 0)
    board_label = ""
    if board_count > 0:
        board_label = "首板" if board_count <= 1 else f"{board_count}连板"
    return {
        "code": code,
        "name": str(row.get("n") or code),
        "price": price,
        "change_pct": _round(row.get("zdp")),
        "limit_price": limit_price,
        "amount": _num(row.get("amount")),
        "float_mcap": _num(row.get("ltsz")),
        "total_mcap": _num(row.get("tshare")),
        "turnover": _round(row.get("hs")),
        "sector": str(row.get("hybk") or ""),
        "board_count": board_count,
        "board_label": board_label,
        "first_seal_time": _format_time(row.get("fbt")),
        "last_seal_time": _format_time(row.get("lbt")),
        "broken_count": int(_num(row.get("zbc")) or 0),
        "seal_fund": _num(row.get("fund")),
        "amplitude": _round(row.get("zf")),
        "volume_ratio": _round(row.get("lb")),
        "is_new_high": bool(row.get("nh")),
        "stat_days": stat_days,
        "stat_count": stat_count,
        "limit_stats": f"{stat_days}天{stat_count}板" if stat_days and stat_count else "",
    }


def _estimate_limit_price(code: str, prev_close: float | None, name: str) -> float | None:
    if not prev_close or prev_close <= 0:
        return None
    if code.startswith(("300", "301", "688")):
        ratio = 0.20
    elif code.startswith(("8", "4", "92")):
        ratio = 0.30
    elif "ST" in str(name or "").upper():
        ratio = 0.05
    else:
        ratio = 0.10
    return round(prev_close * (1.0 + ratio) + 1e-8, 2)


def _quote_is_for_date(quote: dict[str, Any], date_iso: str, is_today: bool) -> bool:
    timestamp = str(quote.get("timestamp") or "")
    if len(timestamp) >= 10:
        return timestamp[:10] == date_iso
    return bool(is_today and not quote.get("is_stale"))


def _sprint_from_clist(clist_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in clist_rows:
        code = str(row.get("f12") or "").strip()
        if not code.isdigit():
            continue
        code = code.zfill(6)
        if code in seen:
            continue
        seen.add(code)
        name = str(row.get("f14") or code)
        price = _num(row.get("f2"))
        pct = _num(row.get("f3"))
        prev_close = _num(row.get("f18"))
        if not price or price <= 0 or pct is None:
            continue
        limit_price = _estimate_limit_price(code, prev_close, name)
        if not limit_price or limit_price <= 0:
            continue
        if price >= limit_price - 0.005:
            continue
        distance_pct = (limit_price - price) / limit_price * 100.0
        if distance_pct <= 0 or distance_pct > 12.0 or pct < 5.0:
            continue
        items.append(
            {
                "code": code,
                "name": name,
                "price": price,
                "change_pct": round(pct, 2),
                "limit_price": limit_price,
                "distance_pct": round(distance_pct, 2),
                "change_speed": _round(row.get("f22")),
                "volume_ratio": _round(row.get("f10")),
                "turnover": _round(row.get("f8")),
                "main_net": _num(row.get("f62")),
                "main_net_ratio": _round(row.get("f184")),
                "amount": _num(row.get("f6")),
                "float_mcap": _num(row.get("f21")),
                "sector": str(row.get("f20") or ""),
            }
        )
    items.sort(key=lambda item: (item.get("distance_pct") if item.get("distance_pct") is not None else 999, -float(item.get("change_pct") or 0)))
    return items

def _sprint_from_qs(qs_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in qs_items:
        price = item.get("price")
        limit_price = item.get("limit_price")
        pct = item.get("change_pct")
        if not price or not limit_price or limit_price <= 0 or pct is None or pct < 5.0:
            continue
        if price >= limit_price - 0.005:
            continue
        distance_pct = (limit_price - price) / limit_price * 100.0
        if distance_pct <= 0 or distance_pct > 12.0 or pct < 5.0:
            continue
        items.append(
            {
                "code": item["code"],
                "name": item["name"],
                "price": price,
                "change_pct": pct,
                "limit_price": limit_price,
                "distance_pct": round(distance_pct, 2),
                "change_speed": None,
                "volume_ratio": item.get("volume_ratio"),
                "turnover": item.get("turnover"),
                "main_net": None,
                "main_net_ratio": None,
                "amount": item.get("amount"),
                "float_mcap": item.get("float_mcap"),
                "sector": item.get("sector") or "",
            }
        )
    items.sort(key=lambda item: (item.get("distance_pct") if item.get("distance_pct") is not None else 999, -float(item.get("change_pct") or 0)))
    return items


def _merge_auction(
    zt_items: list[dict[str, Any]],
    zb_items: list[dict[str, Any]],
    qs_items: list[dict[str, Any]],
    quote_map: dict[str, dict[str, Any]],
    *,
    date_iso: str,
    is_today: bool,
) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for status, rows in (("涨停", zt_items), ("炸板", zb_items), ("强势", qs_items)):
        for row in rows:
            code = row.get("code")
            if not code or code in merged:
                continue
            merged[code] = {
                "code": code,
                "name": row.get("name") or code,
                "status": status,
                "price": row.get("price"),
                "change_pct": row.get("change_pct"),
                "limit_price": row.get("limit_price"),
                "open_price": None,
                "prev_close": None,
                "auction_change_pct": None,
                "seal_fund": row.get("seal_fund") if status == "涨停" else None,
                "board_count": row.get("board_count") or 0,
                "board_label": row.get("board_label") or "",
                "broken_count": row.get("broken_count") or 0,
                "first_seal_time": row.get("first_seal_time") or "",
                "last_seal_time": row.get("last_seal_time") or "",
                "turnover": row.get("turnover"),
                "amount": row.get("amount"),
                "float_mcap": row.get("float_mcap"),
                "sector": row.get("sector") or "",
                "is_live": False,
            }
    for item in merged.values():
        quote = quote_map.get(item["code"])
        live = bool(quote and _quote_is_for_date(quote, date_iso, is_today))
        if live:
            open_price = _num(quote.get("open"))
            prev_close = _num(quote.get("prev_close"))
            price = _num(quote.get("price"))
            pct = _num(quote.get("change_pct"))
            item["is_live"] = True
            item["open_price"] = open_price
            item["prev_close"] = prev_close
            if price is not None and price > 0:
                item["price"] = price
            if pct is not None:
                item["change_pct"] = round(pct, 2)
            if open_price and prev_close and open_price > 0 and prev_close > 0:
                item["auction_change_pct"] = round((open_price / prev_close - 1.0) * 100.0, 2)
        if item["auction_change_pct"] is None:
            first_seal = str(item.get("first_seal_time") or "")
            if first_seal and first_seal <= "09:30:00" and item.get("change_pct") is not None:
                # 集合竞价直接封板时，竞价涨幅与涨停幅度一致。
                item["auction_change_pct"] = item["change_pct"]
    rows = list(merged.values())
    rows.sort(
        key=lambda item: (
            0 if item.get("seal_fund") is not None else 1,
            -(float(item.get("seal_fund") or 0.0)),
            -(float(item.get("auction_change_pct") if item.get("auction_change_pct") is not None else -999.0)),
        )
    )
    return rows


def _trading_date_candidates(today: datetime, days: int = 14) -> list[str]:
    result: list[str] = []
    for offset in range(days):
        day = today - timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        result.append(day.strftime("%Y%m%d"))
    return result


def _resolve_latest_date(today: datetime) -> tuple[str, list[dict[str, Any]]]:
    last_error: Exception | None = None
    for candidate in _trading_date_candidates(today):
        try:
            rows = _fetch_pool("ZT", candidate)
        except LimitUpError as exc:
            last_error = exc
            continue
        if rows:
            return candidate, rows
    if last_error is not None:
        raise last_error
    return today.strftime("%Y%m%d"), []


def _build_payload(
    date_compact: str,
    *,
    today_compact: str,
    zt_rows: list[dict[str, Any]],
    zb_rows: list[dict[str, Any]],
    qs_rows: list[dict[str, Any]],
    clist_rows: list[dict[str, Any]],
    quote_map: dict[str, dict[str, Any]],
    errors: list[dict[str, str]],
) -> dict[str, Any]:
    date_iso = _iso_date(date_compact)
    is_today = date_compact == today_compact
    zt_items = [_normalize_pool_row(row, "ZT") for row in zt_rows]
    zb_items = [_normalize_pool_row(row, "ZB") for row in zb_rows]
    qs_items = [_normalize_pool_row(row, "QS") for row in qs_rows]

    # 涨停板：按封单额降序，未提供封单的排在后面。
    zt_items.sort(key=lambda item: (0 if item.get("seal_fund") is not None else 1, -(float(item.get("seal_fund") or 0.0)), str(item.get("first_seal_time") or "99")))
    lianban_items = [item for item in zt_items if int(item.get("board_count") or 0) >= 2]
    lianban_items.sort(
        key=lambda item: (
            -int(item.get("board_count") or 0),
            -(float(item.get("seal_fund") or 0.0)),
            str(item.get("first_seal_time") or "99"),
        )
    )
    zb_items.sort(key=lambda item: (str(item.get("first_seal_time") or "99"), -float(item.get("change_pct") or 0.0)))
    qs_items.sort(key=lambda item: (-float(item.get("change_pct") or 0.0), -(float(item.get("volume_ratio") or 0.0))))

    sprint_items = _sprint_from_clist(clist_rows) if is_today and clist_rows else _sprint_from_qs(qs_items)
    auction_items = _merge_auction(
        zt_items, zb_items, qs_items, quote_map, date_iso=date_iso, is_today=is_today
    )

    tabs_data = {
        "auction": auction_items,
        "zt": zt_items,
        "sprint": sprint_items,
        "lianban": lianban_items,
        "zb": zb_items,
        "qs": qs_items,
    }
    tabs = {
        key: {
            "key": key,
            "label": _TAB_LABELS[key],
            "items": tabs_data[key],
            "count": len(tabs_data[key]),
        }
        for key in _TAB_ORDER
    }
    is_trading_day = bool(zt_items or zb_items or qs_items)
    return {
        "date": date_iso,
        "date_compact": date_compact,
        "today": _iso_date(today_compact),
        "is_today": is_today,
        "is_trading_day": is_trading_day,
        "selected_tab": "auction",
        "generated_at": config.now_cn().isoformat(timespec="seconds"),
        "source": "东方财富涨停板行情 + 腾讯实时行情",
        "note": _NOTE,
        "disclaimer": _DISCLAIMER,
        "partial": bool(errors),
        "errors": errors,
        "counts": {key: len(tabs_data[key]) for key in _TAB_ORDER},
        "tabs": tabs,
    }


def _load_board(date_compact: str, today_compact: str) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    pool_results: dict[str, list[dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {
            pool.submit(_fetch_pool, "ZT", date_compact): "ZT",
            pool.submit(_fetch_pool, "ZB", date_compact): "ZB",
            pool.submit(_fetch_pool, "QS", date_compact): "QS",
        }
        if date_compact == today_compact:
            tasks[pool.submit(_fetch_clist_top)] = "CLIST"
        clist_rows: list[dict[str, Any]] = []
        for future in as_completed(tasks):
            key = tasks[future]
            try:
                rows = future.result()
            except LimitUpError as exc:
                errors.append({"source": key, "error": str(exc)})
                continue
            if key == "CLIST":
                clist_rows.extend(rows)
            else:
                pool_results[key] = rows
        if not pool_results and errors:
            raise LimitUpError(errors[0]["error"])

    zt_rows = pool_results.get("ZT", [])
    zb_rows = pool_results.get("ZB", [])
    qs_rows = pool_results.get("QS", [])
    codes = sorted(
        {
            str(row.get("c") or "").strip().zfill(6)
            for row in zt_rows + zb_rows + qs_rows
            if row.get("c")
        }
    )
    quote_map: dict[str, dict[str, Any]] = {}
    if codes:
        try:
            quote_map = quotes.fetch_quotes(codes)
        except Exception as exc:  # noqa: BLE001
            errors.append({"source": "QUOTES", "error": type(exc).__name__})
    return _build_payload(
        date_compact,
        today_compact=today_compact,
        zt_rows=zt_rows,
        zb_rows=zb_rows,
        qs_rows=qs_rows,
        clist_rows=clist_rows,
        quote_map=quote_map,
        errors=errors,
    )


def build_limit_up_board(date: str | None = None, *, today: str | None = None) -> dict[str, Any]:
    """Build the limit-up board payload for a trading date (default latest)."""
    now = config.now_cn()
    today_compact = _normalize_date(today or now.strftime("%Y%m%d"), now)
    today_dt = datetime.strptime(today_compact, "%Y%m%d")
    requested = _normalize_date(date, now) if date else ""
    if not requested:
        cache_key = f"latest:{today_compact}"
        with _cache_lock:
            cached = _cache.get(cache_key)
            if cached and time.monotonic() - cached[0] < _CACHE_TTL_LIVE:
                return cached[1]
        with _fetch_lock:
            with _cache_lock:
                cached = _cache.get(cache_key)
                if cached and time.monotonic() - cached[0] < _CACHE_TTL_LIVE:
                    return cached[1]
            resolved, zt_rows = _resolve_latest_date(today_dt)
            clean = _iso_date(resolved)
            payload = _load_board_with_zt(resolved, today_compact, zt_rows)
            with _cache_lock:
                _cache[cache_key] = (time.monotonic(), payload)
                _cache[resolved] = (time.monotonic(), payload)
            return payload
    cache_ttl = _CACHE_TTL_LIVE if requested == today_compact else _CACHE_TTL_HISTORY
    with _cache_lock:
        cached = _cache.get(requested)
        if cached and time.monotonic() - cached[0] < cache_ttl:
            return cached[1]
    with _fetch_lock:
        with _cache_lock:
            cached = _cache.get(requested)
            if cached and time.monotonic() - cached[0] < cache_ttl:
                return cached[1]
        payload = _load_board(requested, today_compact)
        with _cache_lock:
            _cache[requested] = (time.monotonic(), payload)
            if len(_cache) > 16:
                oldest = min(_cache, key=lambda key: _cache[key][0])
                _cache.pop(oldest, None)
        return payload


def _load_board_with_zt(date_compact: str, today_compact: str, zt_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Load the remaining pools when the ZT pool was already fetched for date resolution."""
    errors: list[dict[str, str]] = []
    pool_results: dict[str, list[dict[str, Any]]] = {"ZT": zt_rows}
    clist_rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {
            pool.submit(_fetch_pool, "ZB", date_compact): "ZB",
            pool.submit(_fetch_pool, "QS", date_compact): "QS",
        }
        if date_compact == today_compact:
            tasks[pool.submit(_fetch_clist_top)] = "CLIST"
        for future in as_completed(tasks):
            key = tasks[future]
            try:
                rows = future.result()
            except LimitUpError as exc:
                errors.append({"source": key, "error": str(exc)})
                continue
            if key == "CLIST":
                clist_rows.extend(rows)
            else:
                pool_results[key] = rows
    codes = sorted(
        {
            str(row.get("c") or "").strip().zfill(6)
            for row in pool_results.get("ZT", [])
            + pool_results.get("ZB", [])
            + pool_results.get("QS", [])
            if row.get("c")
        }
    )
    quote_map: dict[str, dict[str, Any]] = {}
    if codes:
        try:
            quote_map = quotes.fetch_quotes(codes)
        except Exception as exc:  # noqa: BLE001
            errors.append({"source": "QUOTES", "error": type(exc).__name__})
    return _build_payload(
        date_compact,
        today_compact=today_compact,
        zt_rows=zt_rows,
        zb_rows=pool_results.get("ZB", []),
        qs_rows=pool_results.get("QS", []),
        clist_rows=clist_rows,
        quote_map=quote_map,
        errors=errors,
    )


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()
