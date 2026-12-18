"""龙虎榜数据日更：抓取、去重、入库、行情更新与成本快照。"""

from __future__ import annotations

import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable

from . import config
from .analytics import load_window
from .config import (
    DB_PATH,
    iso_now,
    parse_date,
    today_cn,
)
from .db import (
    get_meta,
    init_db,
    log_sync,
    set_meta,
)
from .eastmoney import (
    DataSourceError,
    fetch_daily_billboard,
    fetch_kline,
    fetch_seat_details,
    is_a_share_code,
)
from .roster import load_roster, normalize_seat_name

ProgressCallback = Callable[[str], None]


def _num(value: Any, default: float = 0.0) -> float:
    if value is None or value == "" or value == "-":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _date_value(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    text = text.split(" ", 1)[0].split("T", 1)[0]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def _trade_id(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text


def canonical_daily_rows(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """按 (交易日, 股票) 选取一条主披露记录。

    同一股票同一天可能因多个上榜原因被多次披露（单日榜、三日榜等）。
    这里取买卖金额合计最大的一条作为该股票当日主记录，避免重复计算。
    """

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for raw in rows:
        trade_date = _date_value(raw.get("TRADE_DATE"))
        code = str(raw.get("SECURITY_CODE") or "").strip()
        if not trade_date or not is_a_share_code(code):
            continue
        groups[(trade_date, code)].append(raw)
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for key, group in groups.items():
        chosen = max(
            group,
            key=lambda r: (
                _num(r.get("BILLBOARD_BUY_AMT")) + _num(r.get("BILLBOARD_SELL_AMT")),
                _trade_id(r.get("TRADE_ID")),
            ),
        )
        buy_amt = _num(chosen.get("BILLBOARD_BUY_AMT"))
        sell_amt = _num(chosen.get("BILLBOARD_SELL_AMT"))
        result[key] = {
            "trade_date": key[0],
            "code": key[1],
            "name": str(chosen.get("SECURITY_NAME_ABBR") or "").strip(),
            "market": str(chosen.get("MARKET") or "").strip(),
            "secucode": str(chosen.get("SECUCODE") or "").strip(),
            "reason": str(chosen.get("EXPLANATION") or chosen.get("EXPLAIN") or "").strip(),
            "change_type": str(chosen.get("CHANGE_TYPE") or "").strip(),
            "trade_id": _trade_id(chosen.get("TRADE_ID")),
            "close": _num(chosen.get("CLOSE_PRICE")),
            "change_rate": _num(chosen.get("CHANGE_RATE")),
            "turnover_rate": _num(chosen.get("TURNOVERRATE")),
            "buy_amt": buy_amt,
            "sell_amt": sell_amt,
            "net_amt": _num(chosen.get("BILLBOARD_NET_AMT"), buy_amt - sell_amt),
            "deal_amt": _num(chosen.get("BILLBOARD_DEAL_AMT"), buy_amt + sell_amt),
        }
    return result


def canonical_seat_events(
    rows: list[dict[str, Any]],
    canonical_daily: dict[tuple[str, str], dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """按主披露记录筛选并去重席位。

    龙虎榜买入前五和卖出前五会同时披露同一席位的买入额与卖出额，也可能在多个
    上榜原因中重复出现。这里保留与主披露 trade_id 匹配的记录；若缺失，则退回
    该股票当天的全部披露记录。同一席位按金额最大的一条保留，不重复相加。
    """

    grouped: dict[tuple[str, str], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for raw in rows:
        trade_date = _date_value(raw.get("TRADE_DATE"))
        code = str(raw.get("SECURITY_CODE") or "").strip()
        if not trade_date or not is_a_share_code(code):
            continue
        key = (trade_date, code)
        if key not in canonical_daily:
            continue
        grouped[key].append((_trade_id(raw.get("TRADE_ID")), raw))

    events: list[dict[str, Any]] = []
    fallback_days = 0
    for key, items in grouped.items():
        want_trade_id = canonical_daily[key].get("trade_id") or ""
        matching = [raw for trade_id, raw in items if want_trade_id and trade_id == want_trade_id]
        if not matching:
            fallback_days += 1
            matching = [raw for _, raw in items]
        by_seat: dict[str, dict[str, Any]] = {}
        for raw in matching:
            dept_code = str(raw.get("OPERATEDEPT_CODE") or "").strip()
            dept_name = str(raw.get("OPERATEDEPT_NAME") or "").strip()
            if not dept_name:
                continue
            seat_key = dept_code or f"NAME:{normalize_seat_name(dept_name)}"
            buy_amt = _num(raw.get("BUY"))
            sell_amt = _num(raw.get("SELL"))
            existing = by_seat.get(seat_key)
            if existing is None or buy_amt + sell_amt > existing["buy_amt"] + existing["sell_amt"]:
                by_seat[seat_key] = {
                    "trade_date": key[0],
                    "code": key[1],
                    "name": canonical_daily[key].get("name"),
                    "seat_key": seat_key,
                    "dept_code": dept_code,
                    "dept_name": dept_name,
                    "buy_amt": buy_amt,
                    "sell_amt": sell_amt,
                    "net_amt": _num(raw.get("NET"), buy_amt - sell_amt),
                    "close": _num(raw.get("CLOSE_PRICE"), canonical_daily[key].get("close", 0.0)),
                    "change_rate": _num(raw.get("CHANGE_RATE"), canonical_daily[key].get("change_rate", 0.0)),
                    "reason": str(raw.get("EXPLANATION") or canonical_daily[key].get("reason") or "").strip(),
                    "trade_id": _trade_id(raw.get("TRADE_ID")),
                }
        events.extend(by_seat.values())
    return events, fallback_days


def _write_range(
    conn,
    canonical_daily: dict[tuple[str, str], dict[str, Any]],
    events: list[dict[str, Any]],
    start_date: date,
    end_date: date,
) -> None:
    now = iso_now()
    start_s, end_s = start_date.isoformat(), end_date.isoformat()
    conn.execute(
        "DELETE FROM lhb_stock_daily WHERE trade_date >= ? AND trade_date <= ?",
        (start_s, end_s),
    )
    conn.execute(
        "DELETE FROM seat_events WHERE trade_date >= ? AND trade_date <= ?",
        (start_s, end_s),
    )
    for row in canonical_daily.values():
        conn.execute(
            """
            INSERT INTO lhb_stock_daily
                (trade_date, code, name, market, secucode, reason, change_type, trade_id,
                 close, change_rate, turnover_rate, buy_amt, sell_amt, net_amt, deal_amt, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(trade_date, code) DO UPDATE SET
                name=excluded.name, market=excluded.market, secucode=excluded.secucode,
                reason=excluded.reason, change_type=excluded.change_type, trade_id=excluded.trade_id,
                close=excluded.close, change_rate=excluded.change_rate,
                turnover_rate=excluded.turnover_rate, buy_amt=excluded.buy_amt,
                sell_amt=excluded.sell_amt, net_amt=excluded.net_amt,
                deal_amt=excluded.deal_amt, updated_at=excluded.updated_at
            """,
            (
                row["trade_date"], row["code"], row["name"], row["market"], row["secucode"],
                row["reason"], row["change_type"], row["trade_id"], row["close"],
                row["change_rate"], row["turnover_rate"], row["buy_amt"], row["sell_amt"],
                row["net_amt"], row["deal_amt"], now,
            ),
        )
        conn.execute(
            """
            INSERT INTO stocks(code, name, market, secucode, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                name=excluded.name, market=excluded.market,
                secucode=excluded.secucode, updated_at=excluded.updated_at
            """,
            (row["code"], row["name"], row["market"], row["secucode"], now),
        )
    for row in events:
        conn.execute(
            """
            INSERT INTO seat_events
                (trade_date, code, name, seat_key, dept_code, dept_name,
                 buy_amt, sell_amt, net_amt, close, change_rate, reason, trade_id, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(trade_date, code, seat_key) DO UPDATE SET
                name=excluded.name, dept_code=excluded.dept_code, dept_name=excluded.dept_name,
                buy_amt=excluded.buy_amt, sell_amt=excluded.sell_amt, net_amt=excluded.net_amt,
                close=excluded.close, change_rate=excluded.change_rate,
                reason=excluded.reason, trade_id=excluded.trade_id, updated_at=excluded.updated_at
            """,
            (
                row["trade_date"], row["code"], row["name"], row["seat_key"], row["dept_code"],
                row["dept_name"], row["buy_amt"], row["sell_amt"], row["net_amt"], row["close"],
                row["change_rate"], row["reason"], row["trade_id"], now,
            ),
        )


def _kline_codes(conn, reference_date: date) -> list[dict[str, Any]]:
    roster = load_roster()
    lower = (reference_date - timedelta(days=45)).isoformat()
    rows = conn.execute(
        """
        SELECT DISTINCT code, name, dept_name
        FROM seat_events WHERE trade_date >= ? AND trade_date <= ?
        """,
        (lower, reference_date.isoformat()),
    ).fetchall()
    codes: dict[str, dict[str, Any]] = {}
    for row in rows:
        if roster.match(row["dept_name"]):
            codes[row["code"]] = {
                "code": row["code"],
                "name": row["name"],
                "market": None,
                "secucode": None,
            }
    info_rows = conn.execute("SELECT code, market, secucode FROM stocks").fetchall()
    for row in info_rows:
        if row["code"] in codes:
            if not codes[row["code"]].get("market"):
                codes[row["code"]]["market"] = row["market"]
            if not codes[row["code"]].get("secucode"):
                codes[row["code"]]["secucode"] = row["secucode"]
    return sorted(codes.values(), key=lambda x: x["code"])


def _update_prices(
    conn,
    end_date: date,
    progress: ProgressCallback | None = None,
) -> dict[str, int]:
    latest_row = conn.execute("SELECT MAX(trade_date) AS d FROM lhb_stock_daily").fetchone()
    latest = parse_date(latest_row["d"]) if latest_row and latest_row["d"] else end_date
    reference = min(latest or end_date, end_date) if latest else end_date
    codes = _kline_codes(conn, reference)
    if not codes:
        return {"kline_codes": 0, "kline_rows": 0, "kline_errors": 0, "kline_empty": 0}
    start = end_date - timedelta(days=150)
    rows_by_code: dict[str, list[dict[str, Any]]] = {}
    errors: list[str] = []

    def worker(item: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
        return item["code"], fetch_kline(
            item["code"], item.get("market"), item.get("secucode"), start, end_date
        )

    total = len(codes)
    done = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        future_map = {pool.submit(worker, item): item for item in codes}
        for future in as_completed(future_map):
            item = future_map[future]
            done += 1
            try:
                code, rows = future.result()
                rows_by_code[code] = rows
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{item['code']}: {exc}")
            if progress and (done == total or done % 20 == 0):
                progress(f"更新行情 {done}/{total}")

    now = iso_now()
    inserted = 0
    empty = 0
    for code, rows in rows_by_code.items():
        if not rows:
            empty += 1
            continue
        for row in rows:
            conn.execute(
                """
                INSERT INTO prices(code, trade_date, open, high, low, close, volume, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code, trade_date) DO UPDATE SET
                    open=excluded.open, high=excluded.high, low=excluded.low,
                    close=excluded.close, volume=excluded.volume, source=excluded.source
                """,
                (
                    code, row["trade_date"], row.get("open"), row.get("high"), row.get("low"),
                    row["close"], row.get("volume"), row.get("source"),
                ),
            )
            inserted += 1
    conn.commit()
    if errors:
        # 行情失败不阻断龙虎榜入库；数量会写入同步统计与更新日志。
        # 不向 stdout 直接输出，保证 pythonw / 计划任务下也不会因无控制台而报错。
        pass
    return {
        "kline_codes": len(codes),
        "kline_rows": inserted,
        "kline_errors": len(errors),
        "kline_empty": empty,
    }


def _rebuild_snapshots(
    conn,
    snapshot_from: date,
    latest_data_date: date | None,
    progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    if latest_data_date is None:
        return {"snapshot_dates": 0, "snapshot_rows": 0}
    tracking_start = parse_date(get_meta(conn, "tracking_start")) or config.parse_date(
        config.DEFAULT_TRACKING_START
    )
    start = max(snapshot_from, tracking_start)
    if start > latest_data_date:
        return {"snapshot_dates": 0, "snapshot_rows": 0}
    date_rows = conn.execute(
        """
        SELECT DISTINCT trade_date FROM lhb_stock_daily
        WHERE trade_date >= ? AND trade_date <= ?
        ORDER BY trade_date
        """,
        (start.isoformat(), latest_data_date.isoformat()),
    ).fetchall()
    dates = [row["trade_date"] for row in date_rows]
    if not dates:
        return {"snapshot_dates": 0, "snapshot_rows": 0}
    conn.execute(
        "DELETE FROM cost_snapshots WHERE snapshot_date >= ? AND snapshot_date <= ?",
        (dates[0], dates[-1]),
    )
    window_days = int(get_meta(conn, "default_window_days") or config.DEFAULT_WINDOW_DAYS)
    now = iso_now()
    total_rows = 0
    for index, snap_date in enumerate(dates, start=1):
        window = load_window(conn, as_of=snap_date, window_days=window_days)
        for p in window.positions:
            conn.execute(
                """
                INSERT OR REPLACE INTO cost_snapshots
                    (snapshot_date, code, name, seat_key, dept_name, alias, fifo_cost,
                     fifo_remaining_qty, fifo_remaining_cost, fifo_market_value,
                     fifo_pnl_pct, net_weighted_cost, buy_weighted_cost, latest_close,
                     events_count, last_event_date, window_start, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snap_date, p["code"], p.get("name"), p["seat_key"], p.get("dept_name"),
                    p.get("alias"), p.get("fifo_cost"), p.get("fifo_remaining_qty"),
                    p.get("fifo_remaining_cost"), p.get("fifo_market_value"),
                    p.get("fifo_pnl_pct"), p.get("net_weighted_cost"),
                    p.get("buy_weighted_cost"), p.get("latest_close"), p.get("events_count"),
                    p.get("last_event_date"), window.window_start.isoformat() if window.window_start else None,
                    now,
                ),
            )
            total_rows += 1
        if progress and (len(dates) > 1):
            progress(f"生成每日快照 {index}/{len(dates)}")
    conn.commit()
    return {"snapshot_dates": len(dates), "snapshot_rows": total_rows}


def run_sync(
    conn,
    *,
    start_date: date,
    end_date: date,
    trigger: str = "manual",
    progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    """执行一次指定日期范围的数据同步。会写入 sync_log 并抛出数据源异常。"""

    if start_date > end_date:
        raise ValueError("开始日期不能晚于结束日期")
    started_at = iso_now()
    stats: dict[str, Any] = {}
    message = ""
    try:
        if progress:
            progress("拉取龙虎榜个股列表")
        daily_raw = fetch_daily_billboard(start_date, end_date)

        if not daily_raw:
            # 可能是周末/节假日，或当天盘后数据尚未发布。保留已有数据，不删除。
            finished_at = iso_now()
            existing_end = get_meta(conn, "coverage_end")
            existing_start = get_meta(conn, "coverage_start")
            set_meta(conn, "coverage_end", max(existing_end or end_date.isoformat(), end_date.isoformat()))
            set_meta(
                conn,
                "coverage_start",
                min(existing_start or start_date.isoformat(), start_date.isoformat()),
            )
            set_meta(conn, "last_attempt_at", finished_at)
            conn.commit()
            message = "该区间没有龙虎榜数据（可能为非交易日，或当日数据尚未发布）。"
            log_sync(
                conn,
                started_at=started_at,
                finished_at=finished_at,
                status="empty",
                trigger=trigger,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                stats={"daily_rows_raw": 0},
                message=message,
            )
            conn.commit()
            return {
                "status": "empty",
                "message": message,
                "stats": {"daily_rows_raw": 0},
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "finished_at": finished_at,
            }

        canonical_daily = canonical_daily_rows(daily_raw)
        if not canonical_daily:
            raise DataSourceError("龙虎榜个股列表中没有可用的 A 股记录")

        if progress:
            progress(f"拉取买卖席位明细（{len(canonical_daily)} 只股票·日期）")
        seat_raw = fetch_seat_details(start_date, end_date)
        if not seat_raw:
            raise DataSourceError("席位明细为空，为避免覆盖已有记录已中止本次更新")

        events, fallback_days = canonical_seat_events(seat_raw, canonical_daily)
        if not events:
            raise DataSourceError("席位明细未匹配到主披露记录，已中止本次更新")

        with conn:
            _write_range(conn, canonical_daily, events, start_date, end_date)

        data_dates = sorted({key[0] for key in canonical_daily})
        latest_data_date = data_dates[-1]
        if progress:
            progress("更新个股日K行情")
        kline_stats = _update_prices(conn, end_date, progress)

        tracking_start = parse_date(get_meta(conn, "tracking_start")) or config.parse_date(
            config.DEFAULT_TRACKING_START
        )
        snapshot_from = max(start_date, tracking_start)
        if progress:
            progress("生成每日成本快照")
        snapshot_stats = _rebuild_snapshots(
            conn,
            snapshot_from,
            parse_date(latest_data_date),
            progress,
        )

        finished_at = iso_now()
        stats = {
            "daily_rows_raw": len(daily_raw),
            "stock_days": len(canonical_daily),
            "seat_rows_raw": len(seat_raw),
            "seat_events": len(events),
            "data_dates": len(data_dates),
            "latest_data_date": latest_data_date,
            "fallback_trade_id_days": fallback_days,
            "snapshot_dates": snapshot_stats["snapshot_dates"],
            "snapshot_rows": snapshot_stats["snapshot_rows"],
            **kline_stats,
        }
        existing_start = get_meta(conn, "coverage_start")
        existing_end = get_meta(conn, "coverage_end")
        set_meta(
            conn,
            "coverage_start",
            min(existing_start or start_date.isoformat(), start_date.isoformat()),
        )
        set_meta(
            conn,
            "coverage_end",
            max(existing_end or end_date.isoformat(), end_date.isoformat()),
        )
        set_meta(conn, "last_success_at", finished_at)
        set_meta(conn, "last_attempt_at", finished_at)
        set_meta(conn, "last_data_date", latest_data_date)
        conn.commit()
        message = (
            f"已更新 {start_date.isoformat()} 至 {end_date.isoformat()}："
            f"{stats['data_dates']} 个交易日、{stats['stock_days']} 条个股主记录、"
            f"{stats['seat_events']} 条席位记录；最新数据日 {latest_data_date}。"
        )
        log_sync(
            conn,
            started_at=started_at,
            finished_at=finished_at,
            status="success",
            trigger=trigger,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            stats=stats,
            message=message,
        )
        conn.commit()
        return {
            "status": "success",
            "message": message,
            "stats": stats,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "finished_at": finished_at,
        }
    except Exception as exc:
        message = str(exc) or type(exc).__name__
        finished_at = iso_now()
        try:
            conn.rollback()
            log_sync(
                conn,
                started_at=started_at,
                finished_at=finished_at,
                status="error",
                trigger=trigger,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                stats=stats,
                message=f"{type(exc).__name__}: {message}",
            )
            conn.commit()
        except Exception:  # noqa: BLE001
            pass
        raise


def determine_incremental_range(conn, today: date | None = None) -> tuple[date, date]:
    today = today or today_cn()
    tracking_start = parse_date(get_meta(conn, "tracking_start")) or config.parse_date(
        config.DEFAULT_TRACKING_START
    )
    lookback = int(get_meta(conn, "lookback_days") or config.DEFAULT_LOOKBACK_DAYS)
    baseline_start = (tracking_start or today) - timedelta(days=lookback)
    coverage_end = parse_date(get_meta(conn, "coverage_end"))
    if coverage_end is None:
        return baseline_start, today
    start = max(baseline_start, coverage_end - timedelta(days=2))
    if start > today:
        start = today
    return start, today


def full_range(conn, today: date | None = None) -> tuple[date, date]:
    today = today or today_cn()
    tracking_start = parse_date(get_meta(conn, "tracking_start")) or config.parse_date(
        config.DEFAULT_TRACKING_START
    )
    lookback = int(get_meta(conn, "lookback_days") or config.DEFAULT_LOOKBACK_DAYS)
    return (tracking_start or today) - timedelta(days=lookback), today


class SyncManager:
    """后台同步管理器：同一时刻只允许一个同步任务，并向 UI 暴露进度。"""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DB_PATH
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._status: dict[str, Any] = {
            "running": False,
            "step": "",
            "message": "",
            "trigger": "",
            "mode": "",
            "started_at": None,
            "finished_at": None,
            "error": None,
            "last_result": None,
        }

    def status(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._status)

    def _set(self, **values: Any) -> None:
        with self._lock:
            self._status.update(values)

    def trigger(
        self,
        *,
        mode: str = "incremental",
        trigger: str = "manual",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[bool, dict[str, Any]]:
        with self._lock:
            if self._status.get("running"):
                return False, dict(self._status)
            self._status = {
                "running": True,
                "step": "准备同步",
                "message": "准备同步…",
                "trigger": trigger,
                "mode": mode,
                "started_at": iso_now(),
                "finished_at": None,
                "error": None,
                "last_result": self._status.get("last_result"),
            }
            thread = threading.Thread(
                target=self._worker,
                kwargs={
                    "mode": mode,
                    "trigger": trigger,
                    "start_date": start_date,
                    "end_date": end_date,
                },
                daemon=True,
                name="lhb-sync",
            )
            self._thread = thread
            thread.start()
            return True, dict(self._status)

    def _worker(
        self,
        *,
        mode: str,
        trigger: str,
        start_date: date | None,
        end_date: date | None,
    ) -> None:
        conn = None
        try:
            conn = init_db(self.db_path)

            def progress(step: str) -> None:
                self._set(step=step, message=step)

            if start_date and end_date:
                start, end = start_date, end_date
            elif mode == "backfill":
                start, end = full_range(conn)
            else:
                start, end = determine_incremental_range(conn)
            self._set(
                step="开始同步",
                message=f"同步区间 {start.isoformat()} 至 {end.isoformat()}",
            )
            result = run_sync(
                conn,
                start_date=start,
                end_date=end,
                trigger=trigger,
                progress=progress,
            )
            self._set(
                running=False,
                step="完成",
                message=result.get("message", "同步完成"),
                finished_at=result.get("finished_at") or iso_now(),
                error=None,
                last_result=result,
            )
        except Exception as exc:  # noqa: BLE001
            self._set(
                running=False,
                step="失败",
                message=str(exc) or type(exc).__name__,
                finished_at=iso_now(),
                error=str(exc) or type(exc).__name__,
            )
        finally:
            if conn is not None:
                conn.close()


def sync_now(
    *,
    mode: str = "incremental",
    trigger: str = "cli",
    db_path: str | Path | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    """同步执行的便捷函数，供独立定时脚本使用。"""

    conn = init_db(db_path)
    try:
        if start_date and end_date:
            start, end = start_date, end_date
        elif mode == "backfill":
            start, end = full_range(conn)
        else:
            start, end = determine_incremental_range(conn)
        return run_sync(
            conn,
            start_date=start,
            end_date=end,
            trigger=trigger,
            progress=progress or (lambda step: print(f"[sync] {step}", flush=True)),
        )
    finally:
        conn.close()
