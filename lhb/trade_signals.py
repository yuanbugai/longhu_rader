"""Rules-based intraday buy/sell prompts for hot stocks.

The prompts are deliberately descriptive and rule-based. They combine live
intraday price structure (distance from the day's high and the intraday
average) with today's main-force fund flow. They are not investment advice.
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Iterable

from . import fundflow, quotes
from .config import now_cn, today_cn


class SignalError(RuntimeError):
    """Intraday signal data is temporarily unavailable."""


SELL_HIGH_GAIN_PCT = 4.0
SELL_PULLBACK_PCT = 2.5
SELL_GIVEBACK_RATIO = 0.45
SELL_MAIN_NET_RATIO_MAX = -0.5
BUY_GAIN_PCT = 4.0
BUY_PULLBACK_PCT = 1.2
MAX_SELL_CANDIDATES = 30
MAX_BUY_CANDIDATES = 20
MAX_SELL_ITEMS = 12
MAX_BUY_ITEMS = 12
FLOW_WORKERS = 8

SELL_CRITERIA = (
    "分歧严重：日内最高涨幅≥4%、自日高回落≥2.5%、回吐涨幅≥45%、"
    "跌破分时均价，且当日主力资金净流出（净额占成交额≤-0.5%）"
)
BUY_CRITERIA = (
    "一致强势：现价涨幅≥4%、距日高≤1.2%、不破分时均价，"
    "且当日主力资金净流入"
)
SOURCE = "腾讯证券实时行情 + 新浪财经资金流向"
PREVIOUS_SOURCE = "本机日K + 新浪财经历史资金流向"
PREVIOUS_NOTE = (
    "前一日按日K收盘口径近似：分时均价取（最高+最低+收盘）/3，"
    "主力净额占比按新浪财经当日成交额计算。"
)
PREVIOUS_SELL_CRITERIA = (
    "前一日收盘口径（近似）：最高涨幅≥4%、自日高回落≥2.5%、回吐涨幅≥45%、"
    "收盘低于均价近似值，且当日主力资金净流出（净额占成交额≤-0.5%）"
)
PREVIOUS_BUY_CRITERIA = (
    "前一日收盘口径（近似）：收盘涨幅≥4%、距日高≤1.2%、收盘不低于均价近似值，"
    "且当日主力资金净流入"
)
PREVIOUS_CACHE_TTL = 600.0
_previous_cache: dict[tuple, tuple[float, dict[str, Any]]] = {}
_previous_cache_lock = threading.Lock()
DISCLAIMER = (
    "以上为基于实时价格结构与主力资金流的规则化形态提示，"
    "仅用于盘面研究，不构成任何投资建议或买卖指令。"
)


def _opt_num(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _quote_metrics(quote: dict[str, Any]) -> dict[str, Any] | None:
    price = _opt_num(quote.get("price"))
    high = _opt_num(quote.get("high"))
    prev_close = _opt_num(quote.get("prev_close"))
    if not price or not high or not prev_close or price <= 0 or high <= 0 or prev_close <= 0:
        return None
    average = _opt_num(quote.get("average_price"))
    amount = _opt_num(quote.get("amount"))
    change_pct = _opt_num(quote.get("change_pct"))
    if change_pct is None:
        change_pct = (price / prev_close - 1.0) * 100.0
    high_gain_pct = (high / prev_close - 1.0) * 100.0
    pullback_pct = (high - price) / high * 100.0
    giveback_ratio = (high - price) / (high - prev_close) if high > prev_close else 0.0
    limit_up = _opt_num(quote.get("limit_up"))
    return {
        "price": price,
        "high": high,
        "prev_close": prev_close,
        "average_price": average,
        "amount": amount,
        "change_pct": change_pct,
        "high_gain_pct": high_gain_pct,
        "pullback_pct": pullback_pct,
        "giveback_ratio": max(0.0, giveback_ratio),
        "below_average_pct": ((average - price) / average * 100.0) if average and average > 0 else None,
        "volume_ratio": _opt_num(quote.get("volume_ratio")),
        "turnover": _opt_num(quote.get("turnover")),
        "limit_up": limit_up,
        "is_limit_up": bool(limit_up and price >= limit_up - 0.011),
        "timestamp": quote.get("timestamp") or "",
    }


def _is_sell_candidate(metrics: dict[str, Any]) -> bool:
    average = metrics.get("average_price")
    return (
        metrics["high_gain_pct"] >= SELL_HIGH_GAIN_PCT
        and metrics["pullback_pct"] >= SELL_PULLBACK_PCT
        and metrics["giveback_ratio"] >= SELL_GIVEBACK_RATIO
        and bool(average and average > 0 and metrics["price"] < average)
    )


def _is_buy_candidate(metrics: dict[str, Any]) -> bool:
    average = metrics.get("average_price")
    return (
        metrics["change_pct"] >= BUY_GAIN_PCT
        and metrics["pullback_pct"] <= BUY_PULLBACK_PCT
        and (not average or average <= 0 or metrics["price"] >= average)
    )


def evaluate_position(quote: dict[str, Any], main_net: float | None = None) -> dict[str, Any] | None:
    """Evaluate the same intraday structure/fund-flow rules for one holding.

    ``structure`` describes the price pattern alone; ``signal`` is populated
    only when main-force flow confirms it (outflow for sell, inflow for buy).
    """
    metrics = _quote_metrics(quote)
    if metrics is None:
        return None
    structure = None
    if _is_sell_candidate(metrics):
        structure = "sell"
    elif _is_buy_candidate(metrics):
        structure = "buy"
    signal = None
    main_net_ratio = None
    if main_net is not None:
        amount = metrics.get("amount")
        main_net_ratio = (main_net / amount * 100.0) if amount and amount > 0 else None
        if (
            structure == "sell"
            and main_net < 0
            and main_net_ratio is not None
            and main_net_ratio <= SELL_MAIN_NET_RATIO_MAX
        ):
            signal = "sell"
        elif structure == "buy" and main_net > 0:
            signal = "buy"
    return {
        "structure": structure,
        "signal": signal,
        "metrics": metrics,
        "main_net_ratio": main_net_ratio,
    }


def _candidate(
    code: str,
    name: str,
    quote: dict[str, Any],
    metrics: dict[str, Any],
    side: str,
) -> dict[str, Any]:
    candidate = {"code": code, "name": name, "quote": quote, "side": side}
    candidate.update(metrics)
    return candidate


def _empty_payload(generated_at: str, universe: int) -> dict[str, Any]:
    return {
        "generated_at": generated_at,
        "universe": universe,
        "quote_count": 0,
        "sell": {
            "count": 0,
            "candidate_count": 0,
            "items": [],
            "criteria": SELL_CRITERIA,
        },
        "buy": {
            "count": 0,
            "candidate_count": 0,
            "items": [],
            "criteria": BUY_CRITERIA,
        },
        "source": SOURCE,
        "partial": False,
        "flow_attempt_count": 0,
        "flow_failure_count": 0,
        "disclaimer": DISCLAIMER,
    }


def _decision_item(candidate: dict[str, Any], main_net: float) -> dict[str, Any]:
    amount = candidate.get("amount")
    main_net_ratio = (main_net / amount * 100.0) if amount and amount > 0 else None
    return {
        "code": candidate["code"],
        "name": candidate["name"],
        "price": round(candidate["price"], 3),
        "change_pct": round(candidate["change_pct"], 2),
        "high": round(candidate["high"], 3),
        "prev_close": round(candidate["prev_close"], 3),
        "average_price": round(candidate["average_price"], 3)
        if candidate.get("average_price") is not None
        else None,
        "high_gain_pct": round(candidate["high_gain_pct"], 2),
        "pullback_pct": round(candidate["pullback_pct"], 2),
        "giveback_ratio": round(candidate["giveback_ratio"], 4),
        "below_average_pct": round(candidate["below_average_pct"], 2)
        if candidate.get("below_average_pct") is not None
        else None,
        "volume_ratio": candidate.get("volume_ratio"),
        "turnover": candidate.get("turnover"),
        "amount": amount,
        "timestamp": candidate.get("timestamp") or "",
        "is_limit_up": bool(candidate.get("is_limit_up")),
        "main_net": round(main_net, 2),
        "main_net_ratio": round(main_net_ratio, 3) if main_net_ratio is not None else None,
    }


def build_signals(
    codes: Iterable[str],
    names: dict[str, str] | None = None,
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build current buy/sell signal windows for the supplied stock universe."""
    names = names or {}
    clean_codes = sorted(
        {str(code).strip() for code in codes if str(code).strip().isdigit() and len(str(code).strip()) == 6}
    )
    stamp = generated_at or now_cn().isoformat(timespec="seconds")
    if not clean_codes:
        return _empty_payload(stamp, 0)
    try:
        quote_map = quotes.fetch_quotes(clean_codes)
    except Exception as exc:  # noqa: BLE001
        raise SignalError("实时行情暂时不可用，盘中信号无法计算") from exc
    if not quote_map:
        raise SignalError("实时行情暂时不可用，盘中信号无法计算")

    sell_candidates: list[dict[str, Any]] = []
    buy_candidates: list[dict[str, Any]] = []
    for code in clean_codes:
        quote = quote_map.get(code)
        if not quote or quote.get("is_stale"):
            continue
        metrics = _quote_metrics(quote)
        if metrics is None:
            continue
        name = str(names.get(code) or quote.get("name") or code)
        if _is_sell_candidate(metrics):
            sell_candidates.append(_candidate(code, name, quote, metrics, "sell"))
        elif _is_buy_candidate(metrics):
            buy_candidates.append(_candidate(code, name, quote, metrics, "buy"))

    sell_candidate_count = len(sell_candidates)
    buy_candidate_count = len(buy_candidates)
    sell_candidates.sort(
        key=lambda item: (
            item["giveback_ratio"],
            item["pullback_pct"],
            item["high_gain_pct"],
        ),
        reverse=True,
    )
    buy_candidates.sort(
        key=lambda item: (
            item["change_pct"],
            -item["pullback_pct"],
            item["high_gain_pct"],
        ),
        reverse=True,
    )
    sell_candidates = sell_candidates[:MAX_SELL_CANDIDATES]
    buy_candidates = buy_candidates[:MAX_BUY_CANDIDATES]

    flow_attempt_count = len(sell_candidates) + len(buy_candidates)
    flow_failure_count = 0
    sell_items: list[dict[str, Any]] = []
    buy_items: list[dict[str, Any]] = []

    def load_flow(candidate: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
        try:
            day = fundflow.fetch_intraday_fund_flow(candidate["code"], quote=candidate["quote"])
            return candidate, day, None
        except Exception as exc:  # noqa: BLE001
            return candidate, None, str(exc) or "资金流向暂不可用"

    if flow_attempt_count:
        with ThreadPoolExecutor(max_workers=min(FLOW_WORKERS, flow_attempt_count)) as pool:
            results = list(pool.map(load_flow, sell_candidates + buy_candidates))
    else:
        results = []
    for candidate, day, error in results:
        if error or not day:
            flow_failure_count += 1
            continue
        main_net = _opt_num(day.get("main_net"))
        if main_net is None:
            flow_failure_count += 1
            continue
        amount = candidate.get("amount")
        main_net_ratio = (main_net / amount * 100.0) if amount and amount > 0 else 0.0
        if candidate.get("side") == "sell":
            if main_net < 0 and main_net_ratio <= SELL_MAIN_NET_RATIO_MAX:
                sell_items.append(_decision_item(candidate, main_net))
        elif candidate.get("side") == "buy":
            if main_net > 0:
                buy_items.append(_decision_item(candidate, main_net))

    sell_items.sort(key=lambda item: (item["main_net_ratio"] is None, item["main_net_ratio"] or 0.0))
    buy_items.sort(
        key=lambda item: (
            -item["change_pct"],
            -(item["main_net_ratio"] or 0.0),
            item["pullback_pct"],
        )
    )
    sell_items = sell_items[:MAX_SELL_ITEMS]
    buy_items = buy_items[:MAX_BUY_ITEMS]
    return {
        "generated_at": stamp,
        "universe": len(clean_codes),
        "quote_count": len(quote_map),
        "sell": {
            "count": len(sell_items),
            "candidate_count": sell_candidate_count,
            "items": sell_items,
            "criteria": SELL_CRITERIA,
        },
        "buy": {
            "count": len(buy_items),
            "candidate_count": buy_candidate_count,
            "items": buy_items,
            "criteria": BUY_CRITERIA,
        },
        "source": SOURCE,
        "partial": flow_failure_count > 0,
        "flow_attempt_count": flow_attempt_count,
        "flow_failure_count": flow_failure_count,
        "disclaimer": DISCLAIMER,
    }


def _previous_empty_payload(
    stamp: str, universe: int, date: str | None = None
) -> dict[str, Any]:
    return {
        "date": date,
        "generated_at": stamp,
        "universe": universe,
        "bar_count": 0,
        "sell": {
            "count": 0,
            "candidate_count": 0,
            "items": [],
            "criteria": PREVIOUS_SELL_CRITERIA,
        },
        "buy": {
            "count": 0,
            "candidate_count": 0,
            "items": [],
            "criteria": PREVIOUS_BUY_CRITERIA,
        },
        "source": PREVIOUS_SOURCE,
        "note": PREVIOUS_NOTE,
        "partial": False,
        "flow_attempt_count": 0,
        "flow_failure_count": 0,
        "disclaimer": DISCLAIMER,
    }


def _daily_metrics(bar: dict[str, Any], prev_close: float, prev_date: str) -> dict[str, Any] | None:
    close = _opt_num(bar.get("close"))
    high = _opt_num(bar.get("high"))
    low = _opt_num(bar.get("low"))
    if not close or close <= 0 or not high or high <= 0 or not prev_close or prev_close <= 0:
        return None
    if low is None or low <= 0:
        low = close
    average = (high + low + close) / 3.0
    return {
        "price": close,
        "high": high,
        "prev_close": prev_close,
        "average_price": average,
        "amount": None,
        "change_pct": (close / prev_close - 1.0) * 100.0,
        "high_gain_pct": (high / prev_close - 1.0) * 100.0,
        "pullback_pct": (high - close) / high * 100.0,
        "giveback_ratio": max(0.0, (high - close) / (high - prev_close)) if high > prev_close else 0.0,
        "below_average_pct": (average - close) / average * 100.0 if average > 0 else None,
        "volume_ratio": None,
        "turnover": None,
        "limit_up": None,
        "is_limit_up": False,
        "timestamp": f"{prev_date} 15:00",
    }


def build_previous_signals(
    codes: Iterable[str],
    names: dict[str, str] | None = None,
    *,
    bars_by_code: dict[str, list[dict[str, Any]]] | None = None,
    today: str | None = None,
    generated_at: str | None = None,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Build the previous trading day's buy/sell prompt windows for comparison.

    Intraday averages are unavailable after the close, so the previous-day view
    reconstructs the same rules from daily OHLC bars (average approximated by
    (high + low + close) / 3) and Sina daily main-force fund flow.
    """
    names = names or {}
    bars_by_code = bars_by_code or {}
    clean_codes = sorted(
        {str(code).strip() for code in codes if str(code).strip().isdigit() and len(str(code).strip()) == 6}
    )
    stamp = generated_at or now_cn().isoformat(timespec="seconds")
    if not clean_codes:
        return _previous_empty_payload(stamp, 0)
    today_text = str(today or today_cn().isoformat())[:10]

    dated_bars: dict[str, list[dict[str, Any]]] = {}
    all_dates: set[str] = set()
    for code in clean_codes:
        bars = []
        for bar in bars_by_code.get(code) or []:
            date_text = str(bar.get("date") or "")[:10]
            if not date_text or date_text > today_text:
                continue
            bars.append({**bar, "date": date_text})
            all_dates.add(date_text)
        bars.sort(key=lambda item: item["date"])
        dated_bars[code] = bars
    if len(all_dates) < 2:
        return _previous_empty_payload(stamp, len(clean_codes))
    ordered_dates = sorted(all_dates)
    prev_date = ordered_dates[-2]

    cache_key: tuple = (prev_date, tuple(clean_codes))
    if use_cache:
        now = time.monotonic()
        with _previous_cache_lock:
            cached = _previous_cache.get(cache_key)
            if cached and now - cached[0] < PREVIOUS_CACHE_TTL:
                return cached[1]

    sell_candidates: list[dict[str, Any]] = []
    buy_candidates: list[dict[str, Any]] = []
    bar_count = 0
    for code in clean_codes:
        bars = dated_bars.get(code) or []
        index = next(
            (i for i, bar in enumerate(bars) if bar["date"] == prev_date),
            None,
        )
        if index is None or index == 0:
            continue
        bar = bars[index]
        prev_close = _opt_num(bars[index - 1].get("close"))
        metrics = _daily_metrics(bar, prev_close or 0.0, prev_date)
        if metrics is None:
            continue
        bar_count += 1
        name = str(names.get(code) or code)
        if _is_sell_candidate(metrics):
            sell_candidates.append(_candidate(code, name, {}, metrics, "sell"))
        elif _is_buy_candidate(metrics):
            buy_candidates.append(_candidate(code, name, {}, metrics, "buy"))

    sell_candidate_count = len(sell_candidates)
    buy_candidate_count = len(buy_candidates)
    sell_candidates.sort(
        key=lambda item: (
            item["giveback_ratio"],
            item["pullback_pct"],
            item["high_gain_pct"],
        ),
        reverse=True,
    )
    buy_candidates.sort(
        key=lambda item: (
            item["change_pct"],
            -item["pullback_pct"],
            item["high_gain_pct"],
        ),
        reverse=True,
    )
    sell_candidates = sell_candidates[:MAX_SELL_CANDIDATES]
    buy_candidates = buy_candidates[:MAX_BUY_CANDIDATES]

    flow_attempt_count = len(sell_candidates) + len(buy_candidates)
    flow_failure_count = 0
    sell_items: list[dict[str, Any]] = []
    buy_items: list[dict[str, Any]] = []

    def load_flow(candidate: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
        try:
            payload = fundflow.fetch_fund_flow(candidate["code"], days=8)
            day = next(
                (
                    item
                    for item in reversed(payload.get("days") or [])
                    if str(item.get("date") or "")[:10] == prev_date
                ),
                None,
            )
            if day is None:
                return candidate, None, "前一日资金流向缺失"
            return candidate, day, None
        except Exception as exc:  # noqa: BLE001
            return candidate, None, str(exc) or "资金流向暂不可用"

    if flow_attempt_count:
        with ThreadPoolExecutor(max_workers=min(FLOW_WORKERS, flow_attempt_count)) as pool:
            results = list(pool.map(load_flow, sell_candidates + buy_candidates))
    else:
        results = []
    for candidate, day, error in results:
        if error or not day:
            flow_failure_count += 1
            continue
        main_net = _opt_num(day.get("main_net"))
        if main_net is None:
            flow_failure_count += 1
            continue
        amount = (_opt_num(day.get("total_inflow")) or 0.0) + (
            _opt_num(day.get("total_outflow")) or 0.0
        )
        if amount <= 0:
            amount = None
        main_net_ratio = (main_net / amount * 100.0) if amount else None
        if candidate.get("side") == "sell":
            if (
                main_net < 0
                and main_net_ratio is not None
                and main_net_ratio <= SELL_MAIN_NET_RATIO_MAX
            ):
                candidate["amount"] = amount
                sell_items.append(_decision_item(candidate, main_net))
        elif candidate.get("side") == "buy":
            if main_net > 0:
                candidate["amount"] = amount
                buy_items.append(_decision_item(candidate, main_net))

    sell_items.sort(key=lambda item: (item["main_net_ratio"] is None, item["main_net_ratio"] or 0.0))
    buy_items.sort(
        key=lambda item: (
            -item["change_pct"],
            -(item["main_net_ratio"] or 0.0),
            item["pullback_pct"],
        )
    )
    sell_items = sell_items[:MAX_SELL_ITEMS]
    buy_items = buy_items[:MAX_BUY_ITEMS]
    payload = {
        "date": prev_date,
        "generated_at": stamp,
        "universe": len(clean_codes),
        "bar_count": bar_count,
        "sell": {
            "count": len(sell_items),
            "candidate_count": sell_candidate_count,
            "items": sell_items,
            "criteria": PREVIOUS_SELL_CRITERIA,
        },
        "buy": {
            "count": len(buy_items),
            "candidate_count": buy_candidate_count,
            "items": buy_items,
            "criteria": PREVIOUS_BUY_CRITERIA,
        },
        "source": PREVIOUS_SOURCE,
        "note": PREVIOUS_NOTE,
        "partial": flow_failure_count > 0,
        "flow_attempt_count": flow_attempt_count,
        "flow_failure_count": flow_failure_count,
        "disclaimer": DISCLAIMER,
    }
    if use_cache:
        with _previous_cache_lock:
            _previous_cache[cache_key] = (time.monotonic(), payload)
    return payload


def with_today_performance(
    payload: dict[str, Any],
    quotes_map: dict[str, dict[str, Any]] | None = None,
    *,
    bars_by_code: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Return a copy of the previous-day payload enriched with today's move."""
    quotes_map = quotes_map or {}
    bars_by_code = bars_by_code or {}
    prev_date = str(payload.get("date") or "")[:10]
    result = dict(payload)
    for side in ("buy", "sell"):
        section = payload.get(side) or {}
        items: list[dict[str, Any]] = []
        for item in section.get("items") or []:
            enriched = dict(item)
            code = str(item.get("code") or "")
            quote = quotes_map.get(code) or {}
            price = _opt_num(quote.get("price"))
            change_pct = _opt_num(quote.get("change_pct"))
            if price and change_pct is None:
                prev_close = _opt_num(quote.get("prev_close"))
                if prev_close and prev_close > 0:
                    change_pct = (price / prev_close - 1.0) * 100.0
            if price is not None and price > 0:
                enriched["today_price"] = round(price, 3)
            if change_pct is not None:
                enriched["today_change_pct"] = round(change_pct, 2)
            if "today_change_pct" not in enriched or "today_price" not in enriched:
                bars = sorted(
                    (
                        {**bar, "date": str(bar.get("date") or "")[:10]}
                        for bar in bars_by_code.get(code) or []
                        if str(bar.get("date") or "")[:10]
                    ),
                    key=lambda bar: bar["date"],
                )
                prev_close = next(
                    (
                        _opt_num(bar.get("close"))
                        for bar in bars
                        if bar["date"] == prev_date
                    ),
                    None,
                )
                later = [bar for bar in bars if bar["date"] > prev_date]
                if prev_close and prev_close > 0 and later:
                    close = _opt_num(later[-1].get("close"))
                    if close and close > 0:
                        enriched.setdefault("today_price", round(close, 3))
                        enriched.setdefault(
                            "today_change_pct",
                            round((close / prev_close - 1.0) * 100.0, 2),
                        )
            items.append(enriched)
        result[side] = {**section, "items": items}
    return result


def reset_previous_cache() -> None:
    """Test helper: clear the previous-day comparison cache."""
    with _previous_cache_lock:
        _previous_cache.clear()
