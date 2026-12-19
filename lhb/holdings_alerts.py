"""Portfolio-only intraday price alerts.

This module deliberately builds a separate alert stream from the dashboard's
market-wide intraday movers. It only asks the public price-event feed about
the stock codes in the user's local holdings, then adds stable priority
metadata so the frontend can distinguish high-priority portfolio events from
the existing market-wide reminder.
"""

from __future__ import annotations

from typing import Any

from . import config, intraday_market, portfolio

ALERT_KIND = "holding_intraday"
ALERT_TITLE = "持仓重点异动"
SOURCE = "东方财富盘口异动"
CRITERIA = (
    "仅监听当前持仓股票；封涨停板、封跌停板、火箭发射、高台跳水列为高优先级，"
    "打开涨跌停板、快速反弹、加速下跌列为重点关注；按优先级与最新异动时间排序。"
)
DISCLAIMER = (
    "盘口异动只描述已经发生的盘面事件，不代表后续走势，不构成投资建议。"
)

_RULES_BY_LABEL = {
    "火箭发射": {
        "priority": "high",
        "priority_rank": 2,
        "priority_label": "高优先级",
        "direction": "opportunity",
    },
    "快速反弹": {
        "priority": "medium",
        "priority_rank": 1,
        "priority_label": "重点关注",
        "direction": "opportunity",
    },
    "高台跳水": {
        "priority": "high",
        "priority_rank": 2,
        "priority_label": "高优先级",
        "direction": "risk",
    },
    "加速下跌": {
        "priority": "medium",
        "priority_rank": 1,
        "priority_label": "重点关注",
        "direction": "risk",
    },
    "封涨停板": {
        "priority": "high",
        "priority_rank": 2,
        "priority_label": "高优先级",
        "direction": "opportunity",
    },
    "打开涨停板": {
        "priority": "medium",
        "priority_rank": 1,
        "priority_label": "重点关注",
        "direction": "watch",
    },
    "封跌停板": {
        "priority": "high",
        "priority_rank": 2,
        "priority_label": "高优先级",
        "direction": "risk",
    },
    "打开跌停板": {
        "priority": "medium",
        "priority_rank": 1,
        "priority_label": "重点关注",
        "direction": "watch",
    },
}
_RULES_BY_TYPE = {
    "8201": _RULES_BY_LABEL["火箭发射"],
    "8202": _RULES_BY_LABEL["快速反弹"],
    "8203": _RULES_BY_LABEL["高台跳水"],
    "8204": _RULES_BY_LABEL["加速下跌"],
    "4": _RULES_BY_LABEL["封涨停板"],
    "16": _RULES_BY_LABEL["打开涨停板"],
    "8": _RULES_BY_LABEL["封跌停板"],
    "32": _RULES_BY_LABEL["打开跌停板"],
}
_DEFAULT_RULE = {
    "priority": "medium",
    "priority_rank": 1,
    "priority_label": "重点关注",
    "direction": "watch",
}


def _time_key(value: Any) -> int:
    raw = str(value or "").strip()
    try:
        hour_text, minute_text = raw.split(":", 1)
        return int(hour_text) * 3600 + int(minute_text) * 60
    except (TypeError, ValueError):
        return 0


def _count(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _tag_rule(tag: dict[str, Any]) -> dict[str, Any]:
    type_code = str(tag.get("type_code") or "")
    label = str(tag.get("label") or "")
    return _RULES_BY_TYPE.get(type_code) or _RULES_BY_LABEL.get(label) or _DEFAULT_RULE


def _enrich_tag(tag: dict[str, Any]) -> dict[str, Any]:
    rule = _tag_rule(tag)
    return {
        "type_code": str(tag.get("type_code") or ""),
        "label": str(tag.get("label") or "盘口异动"),
        "tone": str(tag.get("tone") or "warn"),
        "time": str(tag.get("time") or ""),
        "count": _count(tag.get("count")),
        "priority": rule["priority"],
        "priority_rank": rule["priority_rank"],
        "priority_label": rule["priority_label"],
        "direction": rule["direction"],
    }


def _enrich_item(item: dict[str, Any]) -> dict[str, Any]:
    tags = [_enrich_tag(tag) for tag in item.get("tags") or [] if isinstance(tag, dict)]
    tags.sort(
        key=lambda tag: (
            -tag["priority_rank"],
            -_time_key(tag["time"]),
            -tag["count"],
            tag["label"],
        )
    )
    primary = tags[0] if tags else {
        "type_code": "",
        "label": "盘口异动",
        "tone": "warn",
        "time": "",
        "count": 0,
        **_DEFAULT_RULE,
    }
    latest_label = str(item.get("latest_label") or primary["label"])
    latest_time = str(item.get("latest_time") or primary["time"])
    latest_type_code = str(item.get("latest_type_code") or "")
    if not latest_type_code:
        latest_type_code = next(
            (
                tag["type_code"]
                for tag in tags
                if tag["label"] == latest_label and tag["time"] == latest_time
            ),
            primary["type_code"],
        )
    high_priority_count = sum(tag["count"] for tag in tags if tag["priority"] == "high")
    return {
        "code": str(item.get("code") or ""),
        "name": str(item.get("name") or item.get("code") or ""),
        "latest_time": latest_time,
        "latest_label": latest_label,
        "latest_tone": str(item.get("latest_tone") or primary["tone"]),
        "latest_type_code": latest_type_code,
        "priority": primary["priority"],
        "priority_rank": primary["priority_rank"],
        "priority_label": primary["priority_label"],
        "direction": primary["direction"],
        "event_count": _count(item.get("event_count")),
        "high_priority_count": high_priority_count,
        "tags": tags,
    }


def _empty_payload() -> dict[str, Any]:
    return {
        "alert_kind": ALERT_KIND,
        "title": ALERT_TITLE,
        "scope": "holdings",
        "items": [],
        "total": 0,
        "universe": 0,
        "holding_codes": [],
        "event_count": 0,
        "high_priority_total": 0,
        "high_priority_event_count": 0,
        "event_types": intraday_market.event_type_labels(),
        "generated_at": config.now_cn().isoformat(timespec="seconds"),
        "latest_event_time": "",
        "source": SOURCE,
        "criteria": CRITERIA,
        "disclaimer": DISCLAIMER,
        "partial": False,
        "errors": [],
    }


def build_holding_alerts(*, max_items: int = 0) -> dict[str, Any]:
    """Build the holdings-only alert payload without touching quotes or funds."""
    holdings = portfolio.list_holdings()
    codes = sorted({str(item["code"]).zfill(6) for item in holdings})
    if not codes:
        return _empty_payload()

    payload = intraday_market.build_anomalies(codes)
    items = [_enrich_item(item) for item in payload.get("items") or []]
    items.sort(
        key=lambda item: (
            -item["priority_rank"],
            -_time_key(item["latest_time"]),
            -item["high_priority_count"],
            -item["event_count"],
            item["code"],
        )
    )
    total = len(items)
    if max_items and total > max_items:
        items = items[:max_items]
    for item in items:
        item.pop("priority_rank", None)
    high_priority_total = sum(1 for item in items if item["priority"] == "high")
    high_priority_event_count = sum(item["high_priority_count"] for item in items)
    errors = payload.get("errors") or []
    return {
        "alert_kind": ALERT_KIND,
        "title": ALERT_TITLE,
        "scope": "holdings",
        "items": items,
        "total": total,
        "universe": len(codes),
        "holding_codes": codes,
        "event_count": _count(payload.get("event_count")),
        "high_priority_total": high_priority_total,
        "high_priority_event_count": high_priority_event_count,
        "event_types": payload.get("event_types") or intraday_market.event_type_labels(),
        "generated_at": payload.get("generated_at")
        or config.now_cn().isoformat(timespec="seconds"),
        "latest_event_time": str(payload.get("latest_event_time") or ""),
        "source": str(payload.get("source") or SOURCE),
        "criteria": CRITERIA,
        "disclaimer": str(payload.get("disclaimer") or DISCLAIMER),
        "partial": bool(payload.get("partial") or errors),
        "errors": errors,
    }
