"""龙虎榜游资成本估算与页面统计。

核心估算函数 :func:`compute_position_metrics` 为纯函数，便于单元测试。
"""

from __future__ import annotations

import json
import math
import sqlite3
from bisect import bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Iterable

from . import config
from .config import (
    DATA_SOURCE_NAME,
    PRICE_SOURCE_NAME,
    SCHEDULE_SLOTS,
    iso_now,
    next_scheduled_run,
    now_cn,
    parse_date,
    window_bounds,
)
from .db import get_meta as db_get_meta
from .db import get_meta_many
from .roster import Roster, SeatPattern, load_roster
from .technical import TechnicalError, compute_technical

EPS = 1e-9


class AnalyticsError(RuntimeError):
    pass


class NotFoundError(AnalyticsError):
    pass


@dataclass
class WindowData:
    as_of: date | None = None
    window_start: date | None = None
    window_end: date | None = None
    roster: Roster = field(default_factory=Roster)
    stocks: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    positions: list[dict[str, Any]] = field(default_factory=list)
    positions_by_code: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    prices: dict[str, dict[str, float]] = field(default_factory=dict)
    latest_close: dict[str, float] = field(default_factory=dict)
    latest_price_date: dict[str, str] = field(default_factory=dict)
    latest_change: dict[str, float | None] = field(default_factory=dict)
    latest_rows: dict[str, dict[str, Any]] = field(default_factory=dict)


def _num(value: Any, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def resolve_as_of(
    conn: sqlite3.Connection, requested: str | date | None = None
) -> date | None:
    """解析查询截止日。若指定日期则取该日或之前最近一个有龙虎榜数据的交易日。"""

    if requested:
        requested_date = parse_date(requested)
        if requested_date is None:
            raise AnalyticsError("日期格式应为 YYYY-MM-DD")
        row = conn.execute(
            "SELECT MAX(trade_date) AS d FROM lhb_stock_daily WHERE trade_date <= ?",
            (requested_date.isoformat(),),
        ).fetchone()
    else:
        row = conn.execute("SELECT MAX(trade_date) AS d FROM lhb_stock_daily").fetchone()
    value = row["d"] if row else None
    return parse_date(value) if value else None


def get_window_stock_scope(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
    famous_only: bool = True,
) -> dict[str, Any]:
    """Return the stock universe in the current window.

    By default this matches the dashboard's "hot stocks" definition: stocks
    with at least one recognized famous-seat event in the window. Pass
    ``famous_only=False`` to include every Longhu stock in the window.
    """
    empty = {
        "as_of": None,
        "window_start": None,
        "window_end": None,
        "codes": [],
        "names": {},
    }
    if famous_only:
        data = load_window(conn, as_of=as_of, window_days=window_days)
        if data.as_of is None:
            return empty
        rows = build_stock_rows(data, famous_only=True)
        codes = [str(row.get("code")) for row in rows if row.get("code")]
        names = {
            str(row.get("code")): str(row.get("name") or row.get("code"))
            for row in rows
            if row.get("code")
        }
        return {
            "as_of": data.as_of.isoformat(),
            "window_start": data.window_start.isoformat() if data.window_start else None,
            "window_end": data.window_end.isoformat() if data.window_end else None,
            "codes": codes,
            "names": names,
        }
    as_of_date = resolve_as_of(conn, as_of)
    if as_of_date is None:
        return empty
    start_date, end_date = window_bounds(as_of_date, window_days)
    rows = conn.execute(
        """
        SELECT DISTINCT d.code AS code, COALESCE(s.name, d.code) AS name
        FROM lhb_stock_daily d
        LEFT JOIN stocks s ON s.code = d.code
        WHERE d.trade_date >= ? AND d.trade_date <= ?
        ORDER BY d.code
        """,
        (start_date.isoformat(), end_date.isoformat()),
    ).fetchall()
    codes = [str(row["code"]) for row in rows]
    names = {str(row["code"]): str(row["name"] or row["code"]) for row in rows}
    return {
        "as_of": as_of_date.isoformat(),
        "window_start": start_date.isoformat(),
        "window_end": end_date.isoformat(),
        "codes": codes,
        "names": names,
    }


def load_window(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
    roster: Roster | None = None,
) -> WindowData:
    """加载某个截止日、回看窗口内的龙虎榜、席位和行情，并计算全部知名游资持仓估算。"""

    roster = roster or load_roster()
    data = WindowData(roster=roster)
    as_of_date = resolve_as_of(conn, as_of)
    if as_of_date is None:
        return data
    start_date, end_date = window_bounds(as_of_date, window_days)
    data.as_of = as_of_date
    data.window_start = start_date
    data.window_end = end_date

    stock_rows = conn.execute(
        """
        SELECT * FROM lhb_stock_daily
        WHERE trade_date >= ? AND trade_date <= ?
        ORDER BY trade_date, code
        """,
        (start_date.isoformat(), end_date.isoformat()),
    ).fetchall()
    for row in stock_rows:
        item = dict(row)
        data.stocks.setdefault(item["code"], []).append(item)
        data.latest_rows[item["code"]] = item

    event_rows = conn.execute(
        """
        SELECT * FROM seat_events
        WHERE trade_date >= ? AND trade_date <= ?
        ORDER BY trade_date, code, dept_name
        """,
        (start_date.isoformat(), end_date.isoformat()),
    ).fetchall()
    for row in event_rows:
        item = dict(row)
        item["net_amt"] = _num(
            item.get("net_amt"), _num(item.get("buy_amt")) - _num(item.get("sell_amt"))
        )
        pattern = roster.match(item.get("dept_name"))
        item["alias"] = pattern.alias if pattern else None
        item["style"] = pattern.style if pattern else None
        item["aka"] = list(pattern.aka) if pattern else []
        item["seat_confidence"] = pattern.confidence if pattern else None
        item["seat_note"] = pattern.note if pattern else None
        item["seat_basis"] = pattern.basis if pattern else None
        data.events.append(item)

    codes = sorted(set(data.stocks) | {e["code"] for e in data.events})
    price_lower = (as_of_date - timedelta(days=140)).isoformat()
    if codes:
        placeholders = ",".join("?" for _ in codes)
        price_rows = conn.execute(
            f"""
            SELECT code, trade_date, close FROM prices
            WHERE code IN ({placeholders}) AND trade_date >= ? AND trade_date <= ?
            ORDER BY code, trade_date
            """,
            (*codes, price_lower, end_date.isoformat()),
        ).fetchall()
        for row in price_rows:
            close = _num(row["close"])
            if close > 0:
                data.prices.setdefault(row["code"], {})[row["trade_date"]] = close

    # 龙虎榜收盘价与日K互为校验；日K缺失时仍可绘制/估值。
    for code, rows in data.stocks.items():
        price_map = data.prices.setdefault(code, {})
        for row in rows:
            close = _num(row.get("close"))
            if close > 0 and row["trade_date"] not in price_map:
                price_map[row["trade_date"]] = close

    for code, price_map in data.prices.items():
        if not price_map:
            continue
        dated = sorted(price_map.items())
        latest_date, latest_close = dated[-1]
        data.latest_close[code] = latest_close
        data.latest_price_date[code] = latest_date
        if len(dated) >= 2 and dated[-2][1] > 0:
            data.latest_change[code] = (latest_close / dated[-2][1] - 1.0) * 100.0
        else:
            fallback = data.latest_rows.get(code)
            data.latest_change[code] = (
                _num(fallback.get("change_rate")) if fallback else None
            )

    # 全量席位按 (股票, 席位) 聚合后，只保留知名游资。
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in data.events:
        if event.get("alias"):
            grouped[(event["code"], event["seat_key"])].append(event)
    for (code, seat_key), events in grouped.items():
        events_sorted = sorted(events, key=lambda e: e["trade_date"])
        latest_close = data.latest_close.get(code)
        if latest_close is None:
            last_close = _num(events_sorted[-1].get("close"))
            latest_close = last_close if last_close > 0 else None
        metrics = compute_position_metrics(events_sorted, latest_close)
        latest_meta = events_sorted[-1]
        position = {
            "code": code,
            "name": latest_meta.get("name") or data.latest_rows.get(code, {}).get("name"),
            "alias": latest_meta["alias"],
            "style": latest_meta.get("style"),
            "aka": latest_meta.get("aka") or [],
            "seat_key": seat_key,
            "dept_name": latest_meta.get("dept_name"),
            "seat_confidence": latest_meta.get("seat_confidence"),
            "seat_note": latest_meta.get("seat_note"),
            "latest_close": latest_close,
            "price_date": data.latest_price_date.get(code),
            **metrics,
        }
        position["flags"] = _position_flags(position, as_of_date)
        data.positions.append(position)
        data.positions_by_code.setdefault(code, []).append(position)

    data.positions.sort(
        key=lambda p: (_num(p.get("buy_amt")) + _num(p.get("sell_amt"))), reverse=True
    )
    for code in data.positions_by_code:
        data.positions_by_code[code].sort(
            key=lambda p: (_num(p.get("buy_amt")) + _num(p.get("sell_amt"))),
            reverse=True,
        )
    return data


def compute_position_metrics(
    events: Iterable[dict[str, Any]], latest_close: float | None = None
) -> dict[str, Any]:
    """估算一个席位在一只股票上的成本。

    同时给出三种口径：

    * FIFO 剩余持仓成本：把每日买卖额按当日收盘价折算成股数，卖出先冲减此前持仓
      （A 股 T+1，当日买入不可当日卖出），剩余批次的加权平均价。
    * 净买入加权成本（对话口径）：sum(净买入额 * 收盘价) / sum(净买入额)。
      卖出作为负权重参与，净额合计 <= 0 时失效。
    * 买入加权成本：sum(买入额 * 收盘价) / sum(买入额)，忽略卖出。

    每日收盘价只是成交均价的代理，龙虎榜不披露成交均价与数量。
    """

    sorted_events = sorted(
        (dict(e) for e in events),
        key=lambda e: (str(e.get("trade_date") or ""), str(e.get("seat_key") or "")),
    )
    buy_total = 0.0
    sell_total = 0.0
    priced_buy_total = 0.0
    priced_net_total = 0.0
    priced_sell_total = 0.0
    buy_price_value = 0.0
    net_price_value = 0.0
    lots: deque[dict[str, Any]] = deque()
    uncovered_sell_amt = 0.0
    buy_days = 0
    sell_days = 0
    priced_events = 0

    for event in sorted_events:
        buy_amt = max(_num(event.get("buy_amt")), 0.0)
        sell_amt = max(_num(event.get("sell_amt")), 0.0)
        close = _num(event.get("close"))
        net_amt = _num(event.get("net_amt"), buy_amt - sell_amt)
        buy_total += buy_amt
        sell_total += sell_amt
        if buy_amt > EPS:
            buy_days += 1
        if sell_amt > EPS:
            sell_days += 1
        if close <= 0:
            continue
        priced_events += 1
        priced_buy_total += buy_amt
        priced_net_total += net_amt
        priced_sell_total += sell_amt
        buy_price_value += buy_amt * close
        net_price_value += net_amt * close

        # 先处理卖出（只能卖此前已有的持仓），再记录当日买入。
        if sell_amt > EPS:
            shares_to_sell = sell_amt / close
            while shares_to_sell > EPS and lots:
                lot = lots[0]
                taken = min(lot["qty"], shares_to_sell)
                lot["qty"] -= taken
                shares_to_sell -= taken
                if lot["qty"] <= 1e-7:
                    lots.popleft()
            if shares_to_sell > 1e-7:
                uncovered_sell_amt += shares_to_sell * close
        if buy_amt > EPS:
            lots.append({"qty": buy_amt / close, "price": close})

    remaining_qty = sum(lot["qty"] for lot in lots)
    remaining_cost = sum(lot["qty"] * lot["price"] for lot in lots)
    fifo_cost = remaining_cost / remaining_qty if remaining_qty > EPS else None
    buy_weighted_cost = (
        buy_price_value / priced_buy_total if priced_buy_total > EPS else None
    )
    net_weighted_cost = (
        net_price_value / priced_net_total if priced_net_total > EPS else None
    )
    latest = _num(latest_close) if latest_close is not None else 0.0
    market_value = remaining_qty * latest if latest > 0 and remaining_qty > EPS else None
    fifo_pnl_pct = (
        (latest / fifo_cost - 1.0) * 100.0
        if latest > 0 and fifo_cost and fifo_cost > EPS
        else None
    )
    if priced_events == 0:
        status = "no_price"
    elif buy_total <= EPS:
        status = "no_buy"
    elif remaining_qty > EPS:
        status = "holding"
    else:
        status = "closed"

    return {
        "fifo_cost": fifo_cost,
        "fifo_remaining_qty": remaining_qty,
        "fifo_remaining_cost": remaining_cost,
        "fifo_market_value": market_value,
        "fifo_pnl_pct": fifo_pnl_pct,
        "net_weighted_cost": net_weighted_cost,
        "buy_weighted_cost": buy_weighted_cost,
        "latest_close": latest if latest > 0 else None,
        "buy_amt": buy_total,
        "sell_amt": sell_total,
        "net_amt": buy_total - sell_total,
        "activity": buy_total + sell_total,
        "buy_days": buy_days,
        "sell_days": sell_days,
        "events_count": len(sorted_events),
        "priced_events": priced_events,
        "uncovered_sell_amt": uncovered_sell_amt,
        "status": status,
        "status_label": {
            "holding": "有估算剩余持仓",
            "closed": "区间内已清空",
            "no_buy": "区间内无买入",
            "no_price": "缺少收盘价",
        }[status],
        "first_event_date": sorted_events[0]["trade_date"] if sorted_events else None,
        "last_event_date": sorted_events[-1]["trade_date"] if sorted_events else None,
    }


def _position_flags(position: dict[str, Any], as_of: date) -> list[dict[str, str]]:
    flags: list[dict[str, str]] = []
    if _num(position.get("uncovered_sell_amt")) > 0.5:
        flags.append(
            {
                "code": "uncovered_sell",
                "text": "区间内卖出超过可见买入，可能含区间前老仓",
            }
        )
    if (
        position.get("status") == "holding"
        and position.get("net_weighted_cost") is None
    ):
        flags.append({"code": "net_invalid", "text": "净额加权口径失效（净买入合计≤0）"})
    if position.get("status") == "holding" and _num(position.get("buy_days")) <= 1:
        flags.append({"code": "single_buy", "text": "仅有 1 个买入日，样本单薄"})
    fifo = position.get("fifo_cost")
    net_cost = position.get("net_weighted_cost")
    if fifo and net_cost and fifo > 0 and net_cost > 0:
        if abs(net_cost / fifo - 1.0) > 0.15:
            flags.append({"code": "method_gap", "text": "两种口径差异超过 15%"})
    last_date = parse_date(position.get("last_event_date"))
    if last_date and position.get("status") == "holding":
        stale_days = (as_of - last_date).days
        if stale_days >= 7:
            flags.append(
                {"code": "stale", "text": f"最后一次上榜距今 {stale_days} 天"}
            )
    return flags


def _position_light(position: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "code",
        "name",
        "alias",
        "style",
        "aka",
        "seat_key",
        "dept_name",
        "seat_confidence",
        "seat_note",
        "latest_close",
        "price_date",
        "fifo_cost",
        "fifo_remaining_qty",
        "fifo_remaining_cost",
        "fifo_market_value",
        "fifo_pnl_pct",
        "net_weighted_cost",
        "buy_weighted_cost",
        "buy_amt",
        "sell_amt",
        "net_amt",
        "activity",
        "buy_days",
        "sell_days",
        "events_count",
        "uncovered_sell_amt",
        "status",
        "status_label",
        "first_event_date",
        "last_event_date",
        "flags",
    )
    return {key: position.get(key) for key in keys}


def _forward_stats(
    events: Iterable[dict[str, Any]],
    prices: dict[str, dict[str, float]],
) -> dict[str, Any]:
    """计算净买入事件后的 T+1 / T+5 收盘胜率与平均收益（仅窗口内可见行情）。"""

    t1_returns: list[float] = []
    t5_returns: list[float] = []
    for event in events:
        if _num(event.get("net_amt")) <= 0:
            continue
        code = event["code"]
        entry_date = event["trade_date"]
        entry_close = _num(event.get("close"))
        series = prices.get(code) or {}
        if entry_close <= 0 or not series:
            continue
        dates = sorted(series)
        idx = bisect_right(dates, entry_date)
        if idx < len(dates):
            next_close = series[dates[idx]]
            if next_close > 0:
                t1_returns.append((next_close / entry_close - 1.0) * 100.0)
        idx5 = idx + 4
        if idx5 < len(dates):
            fifth_close = series[dates[idx5]]
            if fifth_close > 0:
                t5_returns.append((fifth_close / entry_close - 1.0) * 100.0)

    def pack(values: list[float]) -> dict[str, Any]:
        if not values:
            return {"n": 0, "win_rate": None, "avg_return": None}
        wins = sum(1 for value in values if value > 0)
        return {
            "n": len(values),
            "win_rate": round(wins / len(values) * 100.0, 1),
            "avg_return": round(sum(values) / len(values), 2),
        }

    return {"t1": pack(t1_returns), "t5": pack(t5_returns)}


def _alias_stock_day_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """把同一游资多个席位在同一股票、同一天的交易合并，避免胜率重复计数。"""

    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        key = (event["code"], event["trade_date"])
        item = merged.get(key)
        if item is None:
            item = {
                "code": event["code"],
                "trade_date": event["trade_date"],
                "name": event.get("name"),
                "buy_amt": 0.0,
                "sell_amt": 0.0,
                "net_amt": 0.0,
                "close": event.get("close"),
            }
            merged[key] = item
        item["buy_amt"] += _num(event.get("buy_amt"))
        item["sell_amt"] += _num(event.get("sell_amt"))
        item["net_amt"] += _num(event.get("net_amt"))
        if not item.get("close"):
            item["close"] = event.get("close")
    return list(merged.values())


def build_stock_rows(data: WindowData, *, famous_only: bool = True) -> list[dict[str, Any]]:
    if data.as_of is None:
        return []
    codes = sorted(
        set(data.stocks) | {e["code"] for e in data.events if (not famous_only or e.get("alias"))}
    )
    events_by_code: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in data.events:
        events_by_code[event["code"]].append(event)

    rows: list[dict[str, Any]] = []
    for code in codes:
        famous_events = [e for e in events_by_code.get(code, []) if e.get("alias")]
        if famous_only and not famous_events:
            continue
        stock_rows = data.stocks.get(code, [])
        latest_row = stock_rows[-1] if stock_rows else {}
        latest_close = data.latest_close.get(code)
        if latest_close is None:
            latest_close = _num(latest_row.get("close")) or None
        change_rate = data.latest_change.get(code)
        if change_rate is None and latest_row:
            change_rate = _num(latest_row.get("change_rate"))

        alias_aggs: dict[str, dict[str, Any]] = {}
        for event in famous_events:
            alias = event["alias"]
            agg = alias_aggs.setdefault(
                alias,
                {
                    "alias": alias,
                    "style": event.get("style"),
                    "aka": event.get("aka") or [],
                    "seats": set(),
                    "buy_amt": 0.0,
                    "sell_amt": 0.0,
                    "net_amt": 0.0,
                    "events_count": 0,
                    "last_date": None,
                },
            )
            agg["seats"].add(event["seat_key"])
            agg["buy_amt"] += _num(event.get("buy_amt"))
            agg["sell_amt"] += _num(event.get("sell_amt"))
            agg["net_amt"] += _num(event.get("net_amt"))
            agg["events_count"] += 1
            if not agg["last_date"] or event["trade_date"] > agg["last_date"]:
                agg["last_date"] = event["trade_date"]
        famous_aliases = []
        for agg in alias_aggs.values():
            agg = dict(agg)
            agg["seat_count"] = len(agg.pop("seats"))
            famous_aliases.append(agg)
        famous_aliases.sort(key=lambda a: a["buy_amt"] + a["sell_amt"], reverse=True)

        positions = [_position_light(p) for p in data.positions_by_code.get(code, [])]
        positions.sort(key=lambda p: _num(p.get("activity")), reverse=True)
        lead_position = positions[0] if positions else None
        latest_famous_date = max(
            (e["trade_date"] for e in famous_events), default=None
        )
        unique_aliases = len(famous_aliases)
        unique_seat_entities = len({e["seat_key"] for e in famous_events})
        famous_buy = sum(_num(e.get("buy_amt")) for e in famous_events)
        famous_sell = sum(_num(e.get("sell_amt")) for e in famous_events)
        famous_net = sum(_num(e.get("net_amt")) for e in famous_events)
        famous_turnover = famous_buy + famous_sell
        lhb_buy = sum(_num(r.get("buy_amt")) for r in stock_rows)
        lhb_sell = sum(_num(r.get("sell_amt")) for r in stock_rows)
        lhb_net = sum(_num(r.get("net_amt")) for r in stock_rows)
        lhb_turnover = lhb_buy + lhb_sell
        days_since = (
            max(0, (data.as_of - parse_date(latest_famous_date)).days)
            if latest_famous_date
            else 999
        )
        seat_component = min(unique_aliases / 3.0, 1.0) if unique_aliases else 0.0
        famous_turnover_component = min(
            math.log10(1.0 + max(famous_turnover, 0.0) / 1e7) / 2.0, 1.0
        )
        lhb_turnover_component = min(
            math.log10(1.0 + max(lhb_turnover, 0.0) / 1e8) / 1.8, 1.0
        )
        recency_component = max(0.0, 1.0 - days_since / 10.0)
        hot_score = round(
            100.0
            * (
                0.40 * seat_component
                + 0.30 * famous_turnover_component
                + 0.15 * lhb_turnover_component
                + 0.15 * recency_component
            ),
            1,
        )
        if famous_only:
            hot_score = max(hot_score, 1.0)

        rows.append(
            {
                "code": code,
                "name": latest_row.get("name") or (famous_events[-1].get("name") if famous_events else code),
                "market": latest_row.get("market"),
                "secucode": latest_row.get("secucode"),
                "price": latest_close,
                "change_rate": change_rate,
                "price_date": data.latest_price_date.get(code),
                "hot_score": hot_score,
                "hot_breakdown": {
                    "unique_aliases": unique_aliases,
                    "unique_seats": unique_seat_entities,
                    "famous_turnover": famous_turnover,
                    "lhb_turnover": lhb_turnover,
                    "days_since_last": None if days_since == 999 else days_since,
                    "seat_component": round(seat_component, 3),
                    "famous_turnover_component": round(famous_turnover_component, 3),
                    "lhb_turnover_component": round(lhb_turnover_component, 3),
                    "recency_component": round(recency_component, 3),
                },
                "lhb_days": len(stock_rows),
                "lhb_buy_amt": lhb_buy,
                "lhb_sell_amt": lhb_sell,
                "lhb_net_amt": lhb_net,
                "lhb_turnover": lhb_turnover,
                "last_lhb_date": stock_rows[-1]["trade_date"] if stock_rows else None,
                "last_reason": stock_rows[-1].get("reason") if stock_rows else None,
                "famous_aliases": famous_aliases,
                "famous_buy_amt": famous_buy,
                "famous_sell_amt": famous_sell,
                "famous_net_amt": famous_net,
                "famous_turnover": famous_turnover,
                "famous_events_count": len(famous_events),
                "famous_position_count": len(positions),
                "famous_positions": positions[:4],
                "lead_position": lead_position,
            }
        )

    rows.sort(
        key=lambda r: (
            _num(r.get("hot_score")),
            _num(r.get("famous_net_amt")),
            _num(r.get("famous_turnover")),
        ),
        reverse=True,
    )
    return rows


def filter_stocks(
    rows: list[dict[str, Any]],
    *,
    q: str = "",
    sort: str = "hot",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    query = (q or "").strip().lower()
    if query:
        filtered = []
        for row in rows:
            haystacks = [
                str(row.get("code") or ""),
                str(row.get("name") or ""),
                *(str(a.get("alias") or "") for a in row.get("famous_aliases") or []),
                *(
                    str(aka)
                    for a in row.get("famous_aliases") or []
                    for aka in (a.get("aka") or [])
                ),
            ]
            if any(query in text.lower() for text in haystacks):
                filtered.append(row)
        rows = filtered
    if sort == "net_buy":
        rows = sorted(rows, key=lambda r: _num(r.get("famous_net_amt")), reverse=True)
    elif sort == "turnover":
        rows = sorted(rows, key=lambda r: _num(r.get("famous_turnover")), reverse=True)
    elif sort == "change":
        rows = sorted(rows, key=lambda r: _num(r.get("change_rate")), reverse=True)
    elif sort == "latest":
        rows = sorted(
            rows,
            key=lambda r: (str(r.get("last_lhb_date") or ""), _num(r.get("hot_score"))),
            reverse=True,
        )
    else:
        rows = sorted(
            rows,
            key=lambda r: (_num(r.get("hot_score")), _num(r.get("famous_net_amt"))),
            reverse=True,
        )
    if limit is not None:
        return rows[: max(0, limit)]
    return rows


def build_seat_rows(data: WindowData) -> list[dict[str, Any]]:
    if data.as_of is None:
        return []
    events_by_alias: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in data.events:
        if event.get("alias"):
            events_by_alias[event["alias"]].append(event)
    rows: list[dict[str, Any]] = []
    for alias, events in events_by_alias.items():
        events_sorted = sorted(events, key=lambda e: e["trade_date"])
        info = data.roster.alias_info(alias) or {}
        seats: dict[str, dict[str, Any]] = {}
        for event in events_sorted:
            seat = seats.setdefault(
                event["seat_key"],
                {
                    "seat_key": event["seat_key"],
                    "dept_name": event.get("dept_name"),
                    "confidence": event.get("seat_confidence"),
                    "note": event.get("seat_note"),
                    "buy_amt": 0.0,
                    "sell_amt": 0.0,
                    "net_amt": 0.0,
                    "events_count": 0,
                    "last_date": None,
                },
            )
            seat["buy_amt"] += _num(event.get("buy_amt"))
            seat["sell_amt"] += _num(event.get("sell_amt"))
            seat["net_amt"] += _num(event.get("net_amt"))
            seat["events_count"] += 1
            if not seat["last_date"] or event["trade_date"] > seat["last_date"]:
                seat["last_date"] = event["trade_date"]
        seat_list = sorted(
            seats.values(), key=lambda s: s["buy_amt"] + s["sell_amt"], reverse=True
        )
        stock_codes = {e["code"] for e in events_sorted}
        positions = [p for p in data.positions if p.get("alias") == alias]
        activity = sum(_num(e.get("buy_amt")) + _num(e.get("sell_amt")) for e in events_sorted)
        buy_amt = sum(_num(e.get("buy_amt")) for e in events_sorted)
        sell_amt = sum(_num(e.get("sell_amt")) for e in events_sorted)
        net_amt = sum(_num(e.get("net_amt")) for e in events_sorted)
        forward = _forward_stats(_alias_stock_day_events(events_sorted), data.prices)
        flags = []
        if len(events_sorted) < 3:
            flags.append("样本少于 3 次")
        if forward["t1"]["n"] == 0 and forward["t5"]["n"] == 0:
            flags.append("窗口内尚无完整的次日行情")
        rows.append(
            {
                "alias": alias,
                "style": info.get("style") or events_sorted[-1].get("style"),
                "aka": info.get("aka") or [],
                "seats": seat_list,
                "seat_count": len(seat_list),
                "events_count": len(events_sorted),
                "stock_count": len(stock_codes),
                "buy_amt": buy_amt,
                "sell_amt": sell_amt,
                "net_amt": net_amt,
                "activity": activity,
                "last_date": events_sorted[-1]["trade_date"],
                "first_date": events_sorted[0]["trade_date"],
                "position_count": len(positions),
                "holding_count": sum(1 for p in positions if p.get("status") == "holding"),
                "forward": forward,
                "flags": flags,
            }
        )
    rows.sort(key=lambda r: r["activity"], reverse=True)
    return rows


def _latest_sync(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM sync_log ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    item = dict(row)
    try:
        item["stats"] = json.loads(item.get("stats") or "{}")
    except (TypeError, ValueError):
        item["stats"] = {}
    return item


def _base_meta(conn: sqlite3.Connection) -> dict[str, Any]:
    tracking_start = db_get_meta(conn, "tracking_start") or config.DEFAULT_TRACKING_START
    lookback_days = int(db_get_meta(conn, "lookback_days") or config.DEFAULT_LOOKBACK_DAYS)
    latest_row = conn.execute(
        "SELECT MAX(trade_date) AS d FROM lhb_stock_daily"
    ).fetchone()
    coverage = get_meta_many(conn, ["coverage_start", "coverage_end", "last_success_at"])
    snapshot_count = conn.execute("SELECT COUNT(*) AS c FROM cost_snapshots").fetchone()["c"]
    snapshot_days = conn.execute(
        "SELECT COUNT(DISTINCT snapshot_date) AS c FROM cost_snapshots"
    ).fetchone()["c"]
    return {
        "tracking_start": tracking_start,
        "lookback_days": lookback_days,
        "latest_data_date": latest_row["d"] if latest_row else None,
        "coverage_start": coverage["coverage_start"],
        "coverage_end": coverage["coverage_end"],
        "last_success_at": coverage["last_success_at"],
        "snapshot_count": snapshot_count,
        "snapshot_days": snapshot_days,
    }


def _next_effective_run(latest_date: str | None) -> str:
    """下一次真正有意义的盘后更新时段。

    如果当天数据已经完整落库，内置调度会在后续时段直接跳过，因此页面展示
    下一个工作日 17:35，而不是今天稍后的重试时段。
    """

    now = now_cn()
    base = now
    if latest_date and latest_date >= now.date().isoformat():
        base = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return config.next_scheduled_run(base).isoformat(timespec="seconds")


def _today_moves(data: WindowData) -> list[dict[str, Any]]:
    if data.as_of is None:
        return []
    moves: dict[str, dict[str, Any]] = {}
    for event in data.events:
        if event["trade_date"] != data.as_of.isoformat() or not event.get("alias"):
            continue
        move = moves.setdefault(
            event["alias"],
            {
                "alias": event["alias"],
                "style": event.get("style"),
                "buy_amt": 0.0,
                "sell_amt": 0.0,
                "net_amt": 0.0,
                "stocks": [],
            },
        )
        move["buy_amt"] += _num(event.get("buy_amt"))
        move["sell_amt"] += _num(event.get("sell_amt"))
        move["net_amt"] += _num(event.get("net_amt"))
        existing = next((s for s in move["stocks"] if s["code"] == event["code"]), None)
        if existing is None:
            existing = {
                "code": event["code"],
                "name": event.get("name"),
                "buy_amt": 0.0,
                "sell_amt": 0.0,
                "net_amt": 0.0,
            }
            move["stocks"].append(existing)
        existing["buy_amt"] += _num(event.get("buy_amt"))
        existing["sell_amt"] += _num(event.get("sell_amt"))
        existing["net_amt"] += _num(event.get("net_amt"))
    result = list(moves.values())
    for move in result:
        move["stocks"].sort(key=lambda s: abs(s["net_amt"]), reverse=True)
    result.sort(key=lambda m: abs(m["net_amt"]), reverse=True)
    return result


def get_overview(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
) -> dict[str, Any]:
    roster = load_roster()
    data = load_window(conn, as_of=as_of, window_days=window_days, roster=roster)
    if data.as_of is None:
        return {
            "empty": True,
            "as_of": None,
            "window_days": window_days,
            "base_meta": _base_meta(conn),
            "latest_sync": _latest_sync(conn),
            "next_run": _next_effective_run(None),
            "sources": {
                "lhb": DATA_SOURCE_NAME,
                "prices": PRICE_SOURCE_NAME,
            },
        }
    stock_rows = build_stock_rows(data, famous_only=True)
    suggestions = _technical_suggestions(data, stock_rows)
    seat_rows = build_seat_rows(data)
    today_events = [e for e in data.events if e["trade_date"] == data.as_of.isoformat()]
    today_famous = [e for e in today_events if e.get("alias")]
    today_stocks = {e["code"] for e in today_events}
    total_lhb_stocks = len(data.stocks)
    holding_count = sum(1 for p in data.positions if p.get("status") == "holding")
    today_famous_net = sum(_num(e.get("net_amt")) for e in today_famous)
    today_lhb_net = sum(_num(r.get("net_amt")) for r in today_events)
    base = _base_meta(conn)
    return {
        "empty": False,
        "as_of": data.as_of.isoformat(),
        "window_start": data.window_start.isoformat(),
        "window_end": data.window_end.isoformat(),
        "window_days": window_days,
        "summary": {
            "lhb_stocks": total_lhb_stocks,
            "hot_stocks": len(stock_rows),
            "active_aliases": len(seat_rows),
            "active_seats": len({e["seat_key"] for e in data.events if e.get("alias")}),
            "famous_positions": len(data.positions),
            "holding_positions": holding_count,
            "today_lhb_stocks": len(today_stocks),
            "today_famous_events": len(today_famous),
            "today_famous_net_amt": today_famous_net,
            "today_lhb_net_amt": today_lhb_net,
        },
        "base_meta": base,
        "stock_rows": stock_rows,
        "technical_suggestions": suggestions,
        "seat_rows": seat_rows,
        "today_moves": _today_moves(data),
        "latest_sync": _latest_sync(conn),
        "next_run": _next_effective_run(data.as_of.isoformat()),
        "sources": {"lhb": DATA_SOURCE_NAME, "prices": PRICE_SOURCE_NAME},
    }


def _technical_suggestions(
    data: WindowData,
    stock_rows: list[dict[str, Any]],
    *,
    limit: int = 60,
) -> dict[str, Any]:
    """从热门股中筛选技术面偏多的股票，供首页「建议偏多持有」列表使用。"""
    items: list[dict[str, Any]] = []
    current_date = data.as_of.isoformat() if data.as_of else ""
    for row in stock_rows:
        code = str(row.get("code") or "")
        price_map = data.prices.get(code) or {}
        if not code or not price_map:
            continue
        ordered = sorted(price_map.items())[-160:]
        if not ordered or ordered[-1][0] != current_date:
            continue
        bars = [{"date": day, "close": close} for day, close in ordered]
        try:
            result = compute_technical(
                bars,
                current_price=bars[-1]["close"],
                code=code,
                name=str(row.get("name") or code),
                source="本机日K",
            )
        except TechnicalError:
            continue
        macd = result.get("macd") or {}
        if macd.get("bias") != "偏多" or macd.get("signal_key") not in ("buy", "hold"):
            continue
        if result.get("ma_alignment") == "空头排列":
            continue
        items.append(
            {
                "code": code,
                "name": row.get("name"),
                "price": row.get("price"),
                "change_rate": row.get("change_rate"),
                "hot_score": row.get("hot_score"),
                "macd_signal": macd.get("signal"),
                "macd_signal_key": macd.get("signal_key"),
                "macd_bias": macd.get("bias"),
                "ma_alignment": result.get("ma_alignment"),
                "macd_hist": macd.get("hist"),
                "macd_zero_axis": macd.get("zero_axis"),
            }
        )
    items.sort(key=lambda item: _num(item.get("hot_score")), reverse=True)
    return {
        "as_of": current_date or None,
        "items": items[:limit],
        "total": len(items),
        "criteria": (
            "近30日热门股；MACD(12,26,9) 为买入信号或偏多持有，"
            "且均线排列非空头；按热度排序"
        ),
        "basis": "本机日K数据日收盘价",
        "disclaimer": "技术指标规则化筛选，存在滞后性，不构成投资建议。",
    }


def get_stocks(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
    q: str = "",
    sort: str = "hot",
    limit: int | None = None,
    famous_only: bool = True,
) -> dict[str, Any]:
    roster = load_roster()
    data = load_window(conn, as_of=as_of, window_days=window_days, roster=roster)
    if data.as_of is None:
        return {"empty": True, "as_of": None, "rows": [], "total": 0}
    rows_all = build_stock_rows(data, famous_only=famous_only)
    if not famous_only:
        for row in rows_all:
            row["hot_score"] = 0.0
        rows_all.sort(key=lambda r: _num(r.get("lhb_turnover")), reverse=True)
    filtered = filter_stocks(rows_all, q=q, sort=sort, limit=limit)
    return {
        "empty": False,
        "as_of": data.as_of.isoformat(),
        "window_start": data.window_start.isoformat(),
        "window_end": data.window_end.isoformat(),
        "window_days": window_days,
        "total": len(rows_all),
        "matched": len(filtered),
        "rows": filtered,
        "famous_only": famous_only,
    }


def _build_cost_curve(
    events: list[dict[str, Any]],
    price_series: dict[str, float],
    as_of: date,
    window_start: date,
) -> list[dict[str, Any]]:
    if not events:
        return []
    event_dates = {e["trade_date"] for e in events}
    all_dates = sorted(
        d
        for d in set(price_series) | event_dates
        if window_start.isoformat() <= d <= as_of.isoformat()
    )
    if not all_dates:
        return []
    sorted_events = sorted(events, key=lambda e: e["trade_date"])
    idx = 0
    active: list[dict[str, Any]] = []
    curve: list[dict[str, Any]] = []
    for day in all_dates:
        while idx < len(sorted_events) and sorted_events[idx]["trade_date"] <= day:
            active.append(sorted_events[idx])
            idx += 1
        close = price_series.get(day)
        if not active:
            curve.append(
                {
                    "date": day,
                    "close": close,
                    "fifo_cost": None,
                    "net_weighted_cost": None,
                    "buy_weighted_cost": None,
                }
            )
            continue
        metrics = compute_position_metrics(active, close)
        curve.append(
            {
                "date": day,
                "close": close,
                "fifo_cost": metrics["fifo_cost"],
                "net_weighted_cost": metrics["net_weighted_cost"],
                "buy_weighted_cost": metrics["buy_weighted_cost"],
                "latest_close": metrics["latest_close"],
            }
        )
    return curve


def get_stock_lhb_daily(
    conn: sqlite3.Connection,
    code: str,
    *,
    limit: int = 120,
    include_seats: bool = True,
) -> list[dict[str, Any]]:
    """Return per-trading-day 龙虎榜席位买入/卖出合计 for one stock.

    Used by the detail page K-line chart to mark which candles had seats
    buying or selling. Cheap direct query; no window load.
    """
    rows = conn.execute(
        """
        SELECT trade_date,
               SUM(COALESCE(buy_amt, 0)) AS buy_amt,
               SUM(COALESCE(sell_amt, 0)) AS sell_amt,
               SUM(COALESCE(net_amt, 0)) AS net_amt,
               SUM(COALESCE(deal_amt, 0)) AS deal_amt
        FROM lhb_stock_daily
        WHERE code = ?
        GROUP BY trade_date
        ORDER BY trade_date DESC
        LIMIT ?
        """,
        (str(code), max(1, int(limit))),
    ).fetchall()
    seat_rows: dict[str, list[dict[str, Any]]] = {}
    if include_seats and rows:
        dates = [str(row["trade_date"]) for row in rows]
        placeholders = ",".join("?" for _ in dates)
        records = conn.execute(
            f"""
            SELECT trade_date, seat_key, dept_name, buy_amt, sell_amt, net_amt
            FROM seat_events
            WHERE code = ? AND trade_date IN ({placeholders})
            ORDER BY trade_date DESC, (COALESCE(buy_amt, 0) + COALESCE(sell_amt, 0)) DESC
            """,
            (str(code), *dates),
        ).fetchall()
        roster = load_roster()
        for record in records:
            seat_key = str(record["seat_key"] or "")
            pattern = roster.match(str(record["dept_name"] or ""))
            alias = pattern.alias if pattern else ""
            seat_rows.setdefault(str(record["trade_date"]), []).append(
                {
                    "seat_key": seat_key,
                    "dept_name": str(record["dept_name"] or ""),
                    "alias": alias,
                    "buy_amt": round(_num(record["buy_amt"]), 2),
                    "sell_amt": round(_num(record["sell_amt"]), 2),
                    "net_amt": round(_num(record["net_amt"]), 2),
                }
            )
    result: list[dict[str, Any]] = []
    for row in reversed(rows):
        buy_amt = _num(row["buy_amt"])
        sell_amt = _num(row["sell_amt"])
        net_amt = _num(row["net_amt"])
        result.append(
            {
                "date": str(row["trade_date"]),
                "buy_amt": round(buy_amt, 2),
                "sell_amt": round(sell_amt, 2),
                "net_amt": round(net_amt, 2),
                "deal_amt": round(_num(row["deal_amt"]), 2),
                "seats": seat_rows.get(str(row["trade_date"]), []),
            }
        )
    return result


def get_stock_detail(
    conn: sqlite3.Connection,
    code: str,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
) -> dict[str, Any]:
    roster = load_roster()
    data = load_window(conn, as_of=as_of, window_days=window_days, roster=roster)
    if data.as_of is None:
        raise NotFoundError("暂无龙虎榜数据")
    rows = build_stock_rows(data, famous_only=False)
    base = next((r for r in rows if r["code"] == code), None)
    if base is None:
        raise NotFoundError("该股票不在当前回看窗口的龙虎榜中")

    price_series = data.prices.get(code, {})
    price_start = data.as_of - timedelta(days=105)
    price_history = [
        {"date": d, "close": close}
        for d, close in sorted(price_series.items())
        if price_start.isoformat() <= d <= data.as_of.isoformat()
    ]

    position_details: list[dict[str, Any]] = []
    for position in data.positions_by_code.get(code, []):
        p = _position_light(position)
        p_events = [
            e
            for e in data.events
            if e["code"] == code and e["seat_key"] == position["seat_key"]
        ]
        p_events.sort(key=lambda e: e["trade_date"])
        p["curve"] = _build_cost_curve(
            p_events, price_series, data.as_of, data.window_start
        )
        p["events"] = [
            {
                "trade_date": e["trade_date"],
                "buy_amt": _num(e.get("buy_amt")),
                "sell_amt": _num(e.get("sell_amt")),
                "net_amt": _num(e.get("net_amt")),
                "close": _num(e.get("close")),
                "change_rate": _num(e.get("change_rate")),
                "reason": e.get("reason"),
            }
            for e in reversed(p_events)
        ]
        position_details.append(p)
    position_details.sort(key=lambda p: _num(p.get("activity")), reverse=True)

    lhb_records = [
        {
            "trade_date": row["trade_date"],
            "close": _num(row.get("close")),
            "change_rate": _num(row.get("change_rate")),
            "turnover_rate": _num(row.get("turnover_rate")),
            "buy_amt": _num(row.get("buy_amt")),
            "sell_amt": _num(row.get("sell_amt")),
            "net_amt": _num(row.get("net_amt")),
            "reason": row.get("reason"),
        }
        for row in reversed(data.stocks.get(code, []))
    ]

    seats: dict[str, dict[str, Any]] = {}
    for event in data.events:
        if event["code"] != code:
            continue
        seat = seats.setdefault(
            event["seat_key"],
            {
                "seat_key": event["seat_key"],
                "dept_name": event.get("dept_name"),
                "alias": event.get("alias"),
                "style": event.get("style"),
                "buy_amt": 0.0,
                "sell_amt": 0.0,
                "net_amt": 0.0,
                "events_count": 0,
                "last_date": None,
            },
        )
        seat["buy_amt"] += _num(event.get("buy_amt"))
        seat["sell_amt"] += _num(event.get("sell_amt"))
        seat["net_amt"] += _num(event.get("net_amt"))
        seat["events_count"] += 1
        if not seat["last_date"] or event["trade_date"] > seat["last_date"]:
            seat["last_date"] = event["trade_date"]
    all_seats = sorted(
        seats.values(), key=lambda s: s["buy_amt"] + s["sell_amt"], reverse=True
    )

    return {
        "empty": False,
        "as_of": data.as_of.isoformat(),
        "window_start": data.window_start.isoformat(),
        "window_end": data.window_end.isoformat(),
        "window_days": window_days,
        "stock": base,
        "positions": position_details,
        "lhb_records": lhb_records,
        "all_seats": all_seats[:20],
        "price_history": price_history,
        "roster_version": roster.version,
    }


def get_seats(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
    q: str = "",
) -> dict[str, Any]:
    roster = load_roster()
    data = load_window(conn, as_of=as_of, window_days=window_days, roster=roster)
    if data.as_of is None:
        return {"empty": True, "rows": [], "as_of": None}
    rows = build_seat_rows(data)
    query = (q or "").strip().lower()
    if query:
        rows = [
            r
            for r in rows
            if query in r["alias"].lower()
            or any(query in str(aka).lower() for aka in (r.get("aka") or []))
            or query in str(r.get("style") or "").lower()
            or any(query in str(s.get("dept_name") or "").lower() for s in r["seats"])
        ]
    return {
        "empty": False,
        "as_of": data.as_of.isoformat(),
        "window_start": data.window_start.isoformat(),
        "window_end": data.window_end.isoformat(),
        "window_days": window_days,
        "rows": rows,
        "total": len(rows),
    }


def get_seat_detail(
    conn: sqlite3.Connection,
    alias: str,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
) -> dict[str, Any]:
    roster = load_roster()
    data = load_window(conn, as_of=as_of, window_days=window_days, roster=roster)
    if data.as_of is None:
        raise NotFoundError("暂无龙虎榜数据")
    rows = build_seat_rows(data)
    summary = next((r for r in rows if r["alias"] == alias), None)
    if summary is None:
        info = roster.alias_info(alias)
        if info:
            return {
                "empty": True,
                "as_of": data.as_of.isoformat(),
                "window_start": data.window_start.isoformat(),
                "window_end": data.window_end.isoformat(),
                "window_days": window_days,
                "alias": alias,
                "info": info,
                "summary": None,
                "positions": [],
                "events": [],
                "message": "该游资在当前回看窗口内没有上榜记录。",
            }
        raise NotFoundError("未找到该游资标签")

    info = roster.alias_info(alias) or {"alias": alias, "seats": []}
    events = sorted(
        (e for e in data.events if e.get("alias") == alias),
        key=lambda e: (e["trade_date"], e["code"]),
        reverse=True,
    )
    positions = []
    for position in data.positions:
        if position.get("alias") != alias:
            continue
        p = _position_light(position)
        p_events = [
            e
            for e in data.events
            if e["code"] == position["code"] and e["seat_key"] == position["seat_key"]
        ]
        p_events.sort(key=lambda e: e["trade_date"])
        p["events"] = [
            {
                "trade_date": e["trade_date"],
                "buy_amt": _num(e.get("buy_amt")),
                "sell_amt": _num(e.get("sell_amt")),
                "net_amt": _num(e.get("net_amt")),
                "close": _num(e.get("close")),
                "change_rate": _num(e.get("change_rate")),
                "reason": e.get("reason"),
            }
            for e in p_events
        ]
        p["latest_event"] = p["events"][-1] if p["events"] else None
        p["change_pct"] = data.latest_change.get(position["code"])
        positions.append(p)
    positions.sort(
        key=lambda p: (
            p.get("status") != "holding",
            -_num(p.get("activity")),
        )
    )
    event_payload = [
        {
            "trade_date": e["trade_date"],
            "code": e["code"],
            "name": e.get("name"),
            "seat_key": e["seat_key"],
            "dept_name": e.get("dept_name"),
            "buy_amt": _num(e.get("buy_amt")),
            "sell_amt": _num(e.get("sell_amt")),
            "net_amt": _num(e.get("net_amt")),
            "close": _num(e.get("close")),
            "change_rate": _num(e.get("change_rate")),
            "reason": e.get("reason"),
        }
        for e in events[:80]
    ]
    return {
        "empty": False,
        "as_of": data.as_of.isoformat(),
        "window_start": data.window_start.isoformat(),
        "window_end": data.window_end.isoformat(),
        "window_days": window_days,
        "alias": alias,
        "info": info,
        "summary": summary,
        "positions": positions,
        "events": event_payload,
    }


def get_records(
    conn: sqlite3.Connection,
    *,
    limit: int = 40,
) -> dict[str, Any]:
    roster = load_roster()
    base = _base_meta(conn)
    stock_counts = {
        row["trade_date"]: row
        for row in conn.execute(
            """
            SELECT trade_date, COUNT(*) AS stock_count, SUM(buy_amt+sell_amt) AS turnover
            FROM lhb_stock_daily GROUP BY trade_date ORDER BY trade_date
            """
        ).fetchall()
    }
    event_counts = {
        row["trade_date"]: row
        for row in conn.execute(
            """
            SELECT trade_date, COUNT(*) AS event_count, COUNT(DISTINCT code) AS stock_count
            FROM seat_events GROUP BY trade_date ORDER BY trade_date
            """
        ).fetchall()
    }
    snapshot_counts = {
        row["snapshot_date"]: row["snapshot_count"]
        for row in conn.execute(
            "SELECT snapshot_date, COUNT(*) AS snapshot_count FROM cost_snapshots GROUP BY snapshot_date"
        ).fetchall()
    }
    event_rows = conn.execute(
        "SELECT trade_date, dept_name FROM seat_events ORDER BY trade_date"
    ).fetchall()
    famous_counts: dict[str, int] = defaultdict(int)
    for row in event_rows:
        if roster.match(row["dept_name"]):
            famous_counts[row["trade_date"]] += 1
    date_set = set(stock_counts) | set(event_counts)
    dates = sorted(date_set, reverse=True)
    date_rows = []
    for d in dates:
        stock_row = stock_counts.get(d)
        event_row = event_counts.get(d)
        date_rows.append(
            {
                "trade_date": d,
                "stock_count": stock_row["stock_count"] if stock_row else 0,
                "turnover": _num(stock_row["turnover"]) if stock_row else 0.0,
                "seat_event_count": event_row["event_count"] if event_row else 0,
                "seat_stock_count": event_row["stock_count"] if event_row else 0,
                "famous_event_count": famous_counts.get(d, 0),
                "snapshot_count": snapshot_counts.get(d, 0),
                "tracked": d >= (base["tracking_start"] or ""),
            }
        )
    sync_rows = conn.execute(
        "SELECT * FROM sync_log ORDER BY id DESC LIMIT ?", (max(1, min(limit, 100)),)
    ).fetchall()
    sync_logs = []
    for row in sync_rows:
        item = dict(row)
        try:
            item["stats"] = json.loads(item.get("stats") or "{}")
        except (TypeError, ValueError):
            item["stats"] = {}
        sync_logs.append(item)
    return {
        "as_of": base["latest_data_date"],
        "base_meta": base,
        "dates": date_rows,
        "sync_logs": sync_logs,
        "next_run": _next_effective_run(base["latest_data_date"]),
        "schedule_slots": [f"{h:02d}:{m:02d}" for h, m in SCHEDULE_SLOTS],
    }


def get_meta(conn: sqlite3.Connection) -> dict[str, Any]:
    roster = load_roster()
    base = _base_meta(conn)
    return {
        "app": {
            "name": "龙虎游资成本雷达",
            "version": "1.0.0",
            "offline": True,
        },
        **base,
        "now": now_cn().isoformat(timespec="seconds"),
        "next_run": _next_effective_run(base["latest_data_date"]),
        "schedule_slots": [f"{h:02d}:{m:02d}" for h, m in SCHEDULE_SLOTS],
        "sources": {
            "lhb": DATA_SOURCE_NAME,
            "prices": PRICE_SOURCE_NAME,
            "lhb_url": "https://data.eastmoney.com/stock/tradedetail.html",
        },
        "roster": roster.public_payload(),
        "methodology": {
            "window": "截止日往前 window_days 个自然日（含首尾），默认 30 日。",
            "primary": "FIFO 剩余持仓成本：按当日收盘价把买卖额折算为股数，卖出先冲减历史持仓，剩余批次加权平均。",
            "dialogue": "净买入加权成本：Σ(净买入额×收盘价)/Σ(净买入额)，净额合计≤0 时失效。",
            "buy_weighted": "买入加权成本：Σ(买入额×收盘价)/Σ(买入额)。",
        },
        "last_sync": _latest_sync(conn),
    }


def export_positions_csv(
    conn: sqlite3.Connection,
    *,
    as_of: str | date | None = None,
    window_days: int = 30,
) -> str:
    import csv
    import io

    data = load_window(conn, as_of=as_of, window_days=window_days)
    stock_rows = build_stock_rows(data, famous_only=False)
    stock_names = {row["code"]: row["name"] for row in stock_rows}
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "截止日",
            "窗口开始",
            "股票代码",
            "股票名称",
            "游资",
            "席位",
            "FIFO剩余持仓成本",
            "净买入加权成本(对话口径)",
            "买入加权成本",
            "最新收盘价",
            "FIFO浮动盈亏%",
            "FIFO估算剩余市值",
            "状态",
            "事件数",
            "最新事件",
            "备注",
        ]
    )
    positions = sorted(
        data.positions,
        key=lambda p: (p["code"], -_num(p.get("activity"))),
    )
    for p in positions:
        flags = "；".join(f.get("text", "") for f in p.get("flags") or [])
        writer.writerow(
            [
                data.as_of.isoformat() if data.as_of else "",
                data.window_start.isoformat() if data.window_start else "",
                p["code"],
                stock_names.get(p["code"]) or p.get("name"),
                p.get("alias"),
                p.get("dept_name"),
                _csv_num(p.get("fifo_cost")),
                _csv_num(p.get("net_weighted_cost")),
                _csv_num(p.get("buy_weighted_cost")),
                _csv_num(p.get("latest_close")),
                _csv_num(p.get("fifo_pnl_pct")),
                _csv_num(p.get("fifo_market_value")),
                p.get("status_label"),
                p.get("events_count"),
                p.get("last_event_date"),
                flags,
            ]
        )
    return "\ufeff" + output.getvalue()


def _csv_num(value: Any) -> str:
    if value is None:
        return ""
    try:
        return f"{float(value):.4f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(value)
