"""Rule-based review for whether a holding still deserves to be kept."""

from __future__ import annotations

from typing import Any

VERDICTS = {
    "hold": {
        "label": "继续持有",
        "tone": "positive",
        "advice": "趋势与资金仍偏强，可继续持有；若跌破分时均价或 20 日均线再考虑减仓。",
    },
    "watch": {
        "label": "持有观察",
        "tone": "neutral",
        "advice": "多空信号交织，暂以观察为主，等待资金与趋势进一步确认。",
    },
    "caution": {
        "label": "谨慎持有",
        "tone": "caution",
        "advice": "短线信号转弱，建议控制仓位，反弹时考虑减仓。",
    },
    "exit": {
        "label": "考虑退出",
        "tone": "risk",
        "advice": "多项信号偏空，不宜继续硬扛，反弹减仓或止损更稳妥。",
    },
}


def _num(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _fmt_money(value: float) -> str:
    amount = abs(value)
    if amount >= 1e8:
        text = f"{amount / 1e8:.2f}亿"
    elif amount >= 1e4:
        text = f"{amount / 1e4:.0f}万"
    else:
        text = f"{amount:.0f}元"
    return ("-" if value < 0 else "+") + text


def evaluate_holding(
    item: dict[str, Any],
    technical: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Combine intraday structure, main-fund flow and daily technicals.

    The score is a transparent rule-based heuristic for research reference,
    not an investment recommendation.
    """
    score = 50.0
    reasons: list[dict[str, str]] = []

    def add(delta: float, tone: str, text: str) -> None:
        nonlocal score
        score += delta
        reasons.append({"tone": tone, "text": text})

    signal = item.get("signal")
    structure = item.get("structure")
    if signal == "sell":
        add(-30, "risk", "盘中冲高回落且主力净流出，触发卖出提示")
    elif signal == "buy":
        add(16, "positive", "盘中强势冲高且主力净流入，触发买入提示")
    elif structure == "sell":
        add(-12, "caution", "盘中有冲高回落迹象，等待主力资金确认")
    elif structure == "buy":
        add(8, "positive", "盘中走势偏强，关注主力资金是否跟进")

    ratio = _num(item.get("main_net_ratio"))
    main_net = _num(item.get("main_net"))
    if ratio is not None:
        if ratio >= 3.0:
            add(8, "positive", f"主力净流入占成交额 {ratio:.1f}%")
        elif ratio > 0:
            add(4, "positive", f"主力资金净流入 {ratio:.1f}%")
        elif ratio <= -3.0:
            add(-10, "risk", f"主力净流出占成交额 {abs(ratio):.1f}%")
        else:
            add(-5, "caution", f"主力资金净流出 {abs(ratio):.1f}%")
    elif main_net is not None:
        if main_net > 0:
            add(4, "positive", f"主力资金净流入 {_fmt_money(main_net)}")
        elif main_net < 0:
            add(-5, "caution", f"主力资金净流出 {_fmt_money(main_net)}")

    change_pct = _num(item.get("change_pct"))
    if change_pct is not None:
        if item.get("is_limit_up"):
            add(8, "positive", "当前封住涨停板")
        elif change_pct >= 7.0 and signal != "sell":
            add(4, "positive", f"今日大涨 {change_pct:.1f}%")
        elif change_pct <= -5.0:
            add(-8, "risk", f"今日大跌 {change_pct:.1f}%")

    if technical:
        alignment = technical.get("ma_alignment")
        if alignment == "多头排列":
            add(14, "positive", "均线多头排列")
        elif alignment == "空头排列":
            add(-16, "risk", "均线空头排列")
        elif alignment == "均线交织":
            score -= 2.0

        macd_key = technical.get("macd_signal_key")
        if macd_key == "buy":
            add(10, "positive", f"MACD {technical.get('macd_signal') or '偏多'}")
        elif macd_key == "sell":
            add(-12, "risk", f"MACD {technical.get('macd_signal') or '偏空'}")

        ma20_position = technical.get("ma20_position")
        distance = _num(technical.get("ma20_distance_pct"))
        if ma20_position == "above":
            suffix = f"（{distance:+.1f}%）" if distance is not None else ""
            add(5, "positive", f"站上20日均线{suffix}")
        elif ma20_position == "below":
            suffix = f"（{distance:+.1f}%）" if distance is not None else ""
            add(-6, "risk", f"跌破20日均线{suffix}")

    score = max(0.0, min(100.0, score))
    if score >= 62:
        key = "hold"
    elif score >= 46:
        key = "watch"
    elif score >= 32:
        key = "caution"
    else:
        key = "exit"
    verdict = VERDICTS[key]
    summary = "；".join(reason["text"] for reason in reasons[:2])
    if not summary:
        summary = "暂无明确方向信号，暂以观察为主"
    return {
        "key": key,
        "label": verdict["label"],
        "tone": verdict["tone"],
        "score": round(score),
        "advice": verdict["advice"],
        "reasons": reasons[:6],
        "summary": summary,
        "technical_available": bool(technical),
    }
