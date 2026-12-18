"""东方财富龙虎榜数据与腾讯日K行情采集。

交易所龙虎榜是公开信息。本模块只访问公开的行情/数据接口，不登录、不绕过验证。
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from typing import Any


class DataSourceError(RuntimeError):
    """行情/龙虎榜数据源访问失败。"""


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

DATACENTER_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
EM_KLINE_URL = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
TENCENT_KLINE_URL = "https://web.ifzq.gtimg.cn/appstock/app/kline/kline"

DAILY_REPORT = "RPT_DAILYBILLBOARD_DETAILSNEW"
SEAT_BUY_REPORT = "RPT_BILLBOARD_DAILYDETAILSBUY"
SEAT_SELL_REPORT = "RPT_BILLBOARD_DAILYDETAILSSELL"


def _fetch_json(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 25.0,
    retries: int = 3,
    label: str = "数据接口",
) -> dict[str, Any]:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params, safe=',.()')}"
    request_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json,text/plain,*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
        "Referer": "https://data.eastmoney.com/",
    }
    if headers:
        request_headers.update(headers)

    last_error: Exception | None = None
    for attempt in range(max(1, retries)):
        try:
            req = urllib.request.Request(url, headers=request_headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            text = raw.decode("utf-8", errors="replace").strip()
            if not text:
                raise DataSourceError(f"{label}返回空响应")
            payload = json.loads(text)
            if isinstance(payload, dict):
                return payload
            raise DataSourceError(f"{label}返回格式异常")
        except Exception as exc:  # noqa: BLE001 - 公共网络接口异常类型较多，统一重试
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(0.9 * (attempt + 1))
    raise DataSourceError(f"{label}访问失败：{last_error}") from last_error


def _is_empty_message(message: str) -> bool:
    return any(token in (message or "") for token in ("为空", "暂无", "无数据"))


def _fetch_report(
    report_name: str,
    filter_expr: str,
    *,
    sort_columns: str,
    sort_types: str,
    page_size: int = 500,
    label: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    page = 1
    while True:
        params = {
            "reportName": report_name,
            "columns": "ALL",
            "filter": filter_expr,
            "pageNumber": page,
            "pageSize": page_size,
            "sortColumns": sort_columns,
            "sortTypes": sort_types,
            "source": "WEB",
            "client": "WEB",
        }
        payload = _fetch_json(DATACENTER_URL, params, label=label, retries=3, timeout=25)
        if not payload.get("success"):
            message = str(payload.get("message") or "")
            if _is_empty_message(message):
                break
            raise DataSourceError(f"{label}失败：{message or '未知错误'}")
        result = payload.get("result") or {}
        page_rows = result.get("data") or []
        if not page_rows:
            break
        rows.extend(page_rows)
        try:
            total_pages = int(result.get("pages") or 1)
        except (TypeError, ValueError):
            total_pages = 1
        if page >= total_pages:
            break
        page += 1
        time.sleep(0.12)
    return rows


def _date_expr(start: date, end: date) -> str:
    return f"(TRADE_DATE>='{start.isoformat()}')(TRADE_DATE<='{end.isoformat()}')"


def fetch_daily_billboard(start: date, end: date) -> list[dict[str, Any]]:
    return _fetch_report(
        DAILY_REPORT,
        _date_expr(start, end),
        sort_columns="TRADE_DATE,SECURITY_CODE",
        sort_types="-1,1",
        label="龙虎榜个股列表",
    )


def fetch_seat_details(start: date, end: date) -> list[dict[str, Any]]:
    """返回买入前五与卖出前五席位明细，附带 _side 字段。"""

    result: list[dict[str, Any]] = []
    filter_expr = _date_expr(start, end)
    for report_name, side, label in (
        (SEAT_BUY_REPORT, "buy", "龙虎榜买入席位"),
        (SEAT_SELL_REPORT, "sell", "龙虎榜卖出席位"),
    ):
        rows = _fetch_report(
            report_name,
            filter_expr,
            sort_columns="TRADE_DATE,SECURITY_CODE,BUY",
            sort_types="1,1,-1",
            label=label,
        )
        for row in rows:
            row["_side"] = side
        result.extend(rows)
    return result


def is_a_share_code(code: str | None) -> bool:
    value = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", value):
        return False
    return value.startswith(("00", "30", "60", "68", "8", "4", "92"))


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None or value == "" or value == "-":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _secid(code: str, market: str | None, secucode: str | None) -> str:
    suffix = ""
    if secucode and "." in secucode:
        suffix = secucode.rsplit(".", 1)[-1].upper()
    market_upper = str(market or "").upper()
    if suffix == "SH" or market_upper == "SH":
        return f"1.{code}"
    if suffix in {"SZ", "BJ"} or market_upper in {"SZ", "BJ"}:
        return f"0.{code}"
    return f"1.{code}" if code.startswith(("6", "9")) else f"0.{code}"


def _tencent_symbol(code: str, market: str | None, secucode: str | None) -> str:
    suffix = ""
    if secucode and "." in secucode:
        suffix = secucode.rsplit(".", 1)[-1].lower()
    market_lower = str(market or "").lower()
    if suffix in {"sh", "sz", "bj"}:
        prefix = suffix
    elif market_lower in {"sh", "sz", "bj"}:
        prefix = market_lower
    else:
        prefix = "sh" if code.startswith(("6", "9")) else "sz"
    return f"{prefix}{code}"


def _parse_date_value(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    if "T" in text:
        text = text.split("T", 1)[0]
    if " " in text:
        text = text.split(" ", 1)[0]
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None


def fetch_kline_tencent(
    code: str, market: str | None, secucode: str | None, start: date, end: date
) -> list[dict[str, Any]]:
    symbol = _tencent_symbol(code, market, secucode)
    params = {
        "param": f"{symbol},day,{start.isoformat()},{end.isoformat()},640",
    }
    payload = _fetch_json(
        TENCENT_KLINE_URL,
        params,
        headers={"Referer": "https://gu.qq.com/"},
        retries=3,
        timeout=20,
        label="腾讯日K行情",
    )
    data = payload.get("data") or {}
    node = data.get(symbol) or {}
    raw_rows = node.get("day") or node.get("qfqday") or []
    rows: list[dict[str, Any]] = []
    for item in raw_rows:
        if not isinstance(item, (list, tuple)) or len(item) < 6:
            continue
        trade_date = _parse_date_value(item[0])
        if not trade_date or trade_date < start.isoformat() or trade_date > end.isoformat():
            continue
        # 腾讯 day 数据顺序：日期、开、收、高、低、成交量（手）
        open_px = _safe_float(item[1])
        close_px = _safe_float(item[2])
        high_px = _safe_float(item[3])
        low_px = _safe_float(item[4])
        if close_px <= 0:
            continue
        rows.append(
            {
                "trade_date": trade_date,
                "open": open_px,
                "close": close_px,
                "high": high_px,
                "low": low_px,
                "volume": _safe_float(item[5]),
                "source": "tencent",
            }
        )
    return rows


def fetch_kline_eastmoney(
    code: str, market: str | None, secucode: str | None, start: date, end: date
) -> list[dict[str, Any]]:
    params = {
        "secid": _secid(code, market, secucode),
        "klt": "101",
        "fqt": "0",
        "beg": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "lmt": "640",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
    }
    payload = _fetch_json(
        EM_KLINE_URL,
        params,
        headers={"Referer": "https://quote.eastmoney.com/"},
        retries=2,
        timeout=20,
        label="东方财富日K行情",
    )
    data = payload.get("data") or {}
    rows: list[dict[str, Any]] = []
    for line in data.get("klines") or []:
        parts = str(line).split(",")
        if len(parts) < 6:
            continue
        trade_date = _parse_date_value(parts[0])
        close_px = _safe_float(parts[2])
        if not trade_date or close_px <= 0:
            continue
        rows.append(
            {
                "trade_date": trade_date,
                "open": _safe_float(parts[1]),
                "close": close_px,
                "high": _safe_float(parts[3]),
                "low": _safe_float(parts[4]),
                "volume": _safe_float(parts[5]),
                "source": "eastmoney",
            }
        )
    return rows


def fetch_kline(
    code: str, market: str | None, secucode: str | None, start: date, end: date
) -> list[dict[str, Any]]:
    """优先腾讯日K，失败时切换东方财富日K。"""

    errors: list[str] = []
    for fetcher in (fetch_kline_tencent, fetch_kline_eastmoney):
        try:
            rows = fetcher(code, market, secucode, start, end)
            if rows:
                return rows
        except DataSourceError as exc:
            errors.append(str(exc))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{type(exc).__name__}: {exc}")
    if errors:
        raise DataSourceError("；".join(errors))
    return []
