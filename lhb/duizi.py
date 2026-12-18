"""Folk "对子顶" (paired-digit price top) detection.

This is a colloquial A-share market saying, not a validated technical signal.
The detector looks at the day's high price for digit patterns (repeated tail
digits, repeated two-digit blocks, mirrored digits, or all-same "豹子号") and
separates a strong warning at a 20-session high from a lighter intraday notice.
"""

from __future__ import annotations

from typing import Any

from . import local_kline

_LOOKBACK_DAYS = 20
_PATTERN_LABELS = {
    "leopard": "豹子号对子",
    "tail_pair": "尾号对子",
    "repeat_pair": "重复对子",
    "mirror": "镜像对子",
}
_DISCLAIMER = "“对子顶/对子数”是民间盘口说法，没有可靠统计依据；仅作提示，不构成投资建议。"


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _digits(value: Any) -> str:
    price = _float(value)
    if price is None or price <= 0:
        return ""
    text = f"{price:.2f}".replace(".", "").lstrip("0")
    return text


def pattern_of(value: Any) -> str | None:
    digits = _digits(value)
    if len(digits) < 2:
        return None
    if len(digits) >= 3 and len(set(digits)) == 1:
        return "leopard"
    if digits[-2] == digits[-1]:
        return "tail_pair"
    if len(digits) >= 4 and digits[-4:-2] == digits[-2:]:
        return "repeat_pair"
    if len(digits) >= 4 and digits == digits[::-1]:
        return "mirror"
    return None


def _prior_high(code: str, quote_date: str) -> float | None:
    if not quote_date:
        return None
    try:
        kline = local_kline.load_bars(code, require_fresh=False, limit=80)
    except Exception:  # noqa: BLE001
        return None
    if not kline:
        return None
    highs: list[float] = []
    for bar in kline.get("bars") or []:
        date = str(bar.get("date") or "")
        high = _float(bar.get("high"))
        if not date or high is None or high <= 0 or date >= quote_date:
            continue
        highs.append(high)
    if not highs:
        return None
    return max(highs[-_LOOKBACK_DAYS:])


def analyze_quote(code: str, quote: dict[str, Any]) -> dict[str, Any] | None:
    """Return a warning when the quote's intraday high has a paired pattern."""
    high = _float(quote.get("high"))
    if high is None or high <= 0:
        return None
    pattern = pattern_of(high)
    if pattern is None:
        return None
    quote_date = str(quote.get("timestamp") or "")[:10]
    prior_high = _prior_high(str(code), quote_date)
    if prior_high is None:
        stage_high: bool | None = None
    else:
        stage_high = high >= prior_high
    pattern_label = _PATTERN_LABELS[pattern]
    price_text = f"{high:.2f}"
    if stage_high:
        label = "对子顶警告"
        severity = "warning"
        detail = (
            f"当日最高价 {price_text} 元出现{pattern_label}，且达到近"
            f"{_LOOKBACK_DAYS}个交易日高点（前高 {prior_high:.2f} 元）。"
        )
    elif stage_high is False:
        label = "对子数提示"
        severity = "notice"
        detail = (
            f"当日最高价 {price_text} 元出现{pattern_label}，但尚未突破近"
            f"{_LOOKBACK_DAYS}个交易日高点（前高 {prior_high:.2f} 元）。"
        )
    else:
        label = "对子数提示"
        severity = "notice"
        detail = f"当日最高价 {price_text} 元出现{pattern_label}。"
    return {
        "detected": True,
        "severity": severity,
        "label": label,
        "pattern": pattern,
        "pattern_label": pattern_label,
        "price": round(high, 2),
        "quote_date": quote_date,
        "stage_high": stage_high,
        "lookback_days": _LOOKBACK_DAYS,
        "prior_high": round(prior_high, 2) if prior_high is not None else None,
        "detail": detail,
        "disclaimer": _DISCLAIMER,
    }
