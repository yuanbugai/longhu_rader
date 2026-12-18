"""SQLite 持久化层。仅使用 Python 标准库。"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .config import (
    DATA_DIR,
    DB_PATH,
    DEFAULT_LOOKBACK_DAYS,
    DEFAULT_TRACKING_START,
    DEFAULT_WINDOW_DAYS,
    iso_now,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS stocks (
    code TEXT PRIMARY KEY,
    name TEXT,
    market TEXT,
    secucode TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS lhb_stock_daily (
    trade_date TEXT NOT NULL,
    code TEXT NOT NULL,
    name TEXT,
    market TEXT,
    secucode TEXT,
    reason TEXT,
    change_type TEXT,
    trade_id TEXT,
    close REAL,
    change_rate REAL,
    turnover_rate REAL,
    buy_amt REAL DEFAULT 0,
    sell_amt REAL DEFAULT 0,
    net_amt REAL DEFAULT 0,
    deal_amt REAL,
    updated_at TEXT,
    PRIMARY KEY (trade_date, code)
);
CREATE INDEX IF NOT EXISTS idx_lhb_stock_date ON lhb_stock_daily(trade_date);
CREATE INDEX IF NOT EXISTS idx_lhb_stock_code ON lhb_stock_daily(code, trade_date);

CREATE TABLE IF NOT EXISTS seat_events (
    trade_date TEXT NOT NULL,
    code TEXT NOT NULL,
    name TEXT,
    seat_key TEXT NOT NULL,
    dept_code TEXT,
    dept_name TEXT,
    buy_amt REAL DEFAULT 0,
    sell_amt REAL DEFAULT 0,
    net_amt REAL DEFAULT 0,
    close REAL,
    change_rate REAL,
    reason TEXT,
    trade_id TEXT,
    updated_at TEXT,
    PRIMARY KEY (trade_date, code, seat_key)
);
CREATE INDEX IF NOT EXISTS idx_seat_events_date ON seat_events(trade_date);
CREATE INDEX IF NOT EXISTS idx_seat_events_code ON seat_events(code, trade_date);
CREATE INDEX IF NOT EXISTS idx_seat_events_key ON seat_events(seat_key, trade_date);
CREATE INDEX IF NOT EXISTS idx_seat_events_name ON seat_events(dept_name);

CREATE TABLE IF NOT EXISTS prices (
    code TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume REAL,
    source TEXT,
    PRIMARY KEY (code, trade_date)
);
CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(trade_date);

CREATE TABLE IF NOT EXISTS sync_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT,
    finished_at TEXT,
    status TEXT,
    trigger TEXT,
    start_date TEXT,
    end_date TEXT,
    stats TEXT,
    message TEXT
);

CREATE TABLE IF NOT EXISTS cost_snapshots (
    snapshot_date TEXT NOT NULL,
    code TEXT NOT NULL,
    name TEXT,
    seat_key TEXT NOT NULL,
    dept_name TEXT,
    alias TEXT,
    fifo_cost REAL,
    fifo_remaining_qty REAL,
    fifo_remaining_cost REAL,
    fifo_market_value REAL,
    fifo_pnl_pct REAL,
    net_weighted_cost REAL,
    buy_weighted_cost REAL,
    latest_close REAL,
    events_count INTEGER,
    last_event_date TEXT,
    window_start TEXT,
    created_at TEXT,
    PRIMARY KEY (snapshot_date, code, seat_key)
);
CREATE INDEX IF NOT EXISTS idx_snapshots_code ON cost_snapshots(code, seat_key, snapshot_date);
"""


def ensure_data_dir(path: Path | None = None) -> None:
    (path or DATA_DIR).mkdir(parents=True, exist_ok=True)


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DB_PATH
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: str | Path | None = None) -> sqlite3.Connection:
    conn = connect(db_path)
    conn.executescript(SCHEMA)
    ensure_settings(conn)
    conn.commit()
    return conn


def ensure_settings(conn: sqlite3.Connection) -> None:
    defaults = {
        "tracking_start": DEFAULT_TRACKING_START,
        "lookback_days": str(DEFAULT_LOOKBACK_DAYS),
        "default_window_days": str(DEFAULT_WINDOW_DAYS),
    }
    for key, value in defaults.items():
        conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES(?, ?)", (key, value))


def get_meta(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    if row is None:
        return default
    return row["value"]


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )


def get_meta_many(conn: sqlite3.Connection, keys: list[str]) -> dict[str, str | None]:
    if not keys:
        return {}
    placeholders = ",".join("?" for _ in keys)
    rows = conn.execute(
        f"SELECT key, value FROM meta WHERE key IN ({placeholders})", tuple(keys)
    ).fetchall()
    found = {r["key"]: r["value"] for r in rows}
    return {key: found.get(key) for key in keys}


def log_sync(
    conn: sqlite3.Connection,
    *,
    started_at: str,
    finished_at: str,
    status: str,
    trigger: str,
    start_date: str,
    end_date: str,
    stats: dict[str, Any] | None = None,
    message: str = "",
) -> int:
    cur = conn.execute(
        """
        INSERT INTO sync_log
            (started_at, finished_at, status, trigger, start_date, end_date, stats, message)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            started_at,
            finished_at,
            status,
            trigger,
            start_date,
            end_date,
            json.dumps(stats or {}, ensure_ascii=False),
            message[:1200],
        ),
    )
    return int(cur.lastrowid)


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def read_meta_json(conn: sqlite3.Connection, key: str, default: Any = None) -> Any:
    value = get_meta(conn, key)
    if value is None:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def now_iso() -> str:
    return iso_now()
