"""东方财富交易所异常波动与严重异动监控数据。"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any

_URL = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
_REPORT = "RPT_WATCH_UNUSUAL_FLUCTUATE"
_COLUMNS = (
    "SECUCODE,IS_SYSDATE,SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,"
    "MARKET_CODE,CHANGE_RATE,MAX_DAYS,DEVUATION_VALUE,CHANGE_RATE_TARGET,"
    "IS_HAPPEN,UNUSUAL_TYPE"
)
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://vipmoney.eastmoney.com/collect/watchstock/unusual.html",
}


class StockUnusualError(RuntimeError):
    """股票异动追踪数据暂不可用。"""


def fetch_stock_unusual(code: str) -> dict[str, Any]:
    """Fetch exchange unusual-fluctuation records for one A-share stock."""
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise StockUnusualError("股票代码格式不正确")
    params = {
        "reportName": _REPORT,
        "columns": _COLUMNS,
        "quoteColumns": "",
        "filter": f'(SECURITY_CODE="{code}")',
        "pageNumber": "1",
        "pageSize": "30",
        "sortTypes": "-1",
        "sortColumns": "",
        "source": "SECURITIES",
        "client": "APP",
    }
    url = f"{_URL}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers=_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        raise StockUnusualError(f"东方财富异动数据访问失败：{type(exc).__name__}") from exc
    if payload.get("success") is False:
        if payload.get("code") == 9201 and payload.get("message") == "返回数据为空":
            return {
                "code": code,
                "name": code,
                "items": [],
                "source": "东方财富异动追踪中心（交易所异常波动数据）",
                "disclaimer": "数据按东方财富公开的交易所异常波动记录展示；严重异动预测为规则测算参考，不代表停牌或监管结论。",
            }
        raise StockUnusualError(str(payload.get("message") or "东方财富异动数据暂不可用"))
    result = payload.get("result")
    if not isinstance(result, dict):
        raise StockUnusualError(str(payload.get("message") or "东方财富异动数据暂不可用"))
    rows = result.get("data", [])
    items = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or str(row.get("SECURITY_CODE") or "") != code:
            continue
        items.append(
            {
                "date": str(row.get("TRADE_DATE") or "")[:10],
                "change_pct": row.get("CHANGE_RATE"),
                "window_days": row.get("MAX_DAYS"),
                "deviation_pct": row.get("DEVUATION_VALUE"),
                "trigger_change_pct": row.get("CHANGE_RATE_TARGET"),
                "triggered": str(row.get("IS_HAPPEN") or "0") == "1",
                "rule": str(row.get("UNUSUAL_TYPE") or ""),
                "is_today": str(row.get("IS_SYSDATE") or "0") == "1",
            }
        )
    items.sort(key=lambda item: item["date"], reverse=True)
    return {
        "code": code,
        "name": str(rows[0].get("SECURITY_NAME_ABBR") or code) if rows and isinstance(rows[0], dict) else code,
        "items": items,
        "source": "东方财富异动追踪中心（交易所异常波动数据）",
        "disclaimer": "数据按东方财富公开的交易所异常波动记录展示；严重异动预测为规则测算参考，不代表停牌或监管结论。",
    }
