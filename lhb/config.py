"""应用配置与日期工具。"""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))

if FROZEN:
    # PyInstaller：只读资源位于 _MEIPASS（onefile）或程序目录（onedir），
    # 可写数据默认放在可执行文件旁边的 data 目录，便于做成便携包。
    _bundle_root = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    APP_DIR = Path(sys.executable).resolve().parent
    ROOT_DIR = _bundle_root
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    APP_DIR = ROOT_DIR

WEB_DIR = ROOT_DIR / "web"
DATA_DIR = Path(
    os.environ.get("LHB_RADAR_DATA_DIR", str(APP_DIR / "data"))
).resolve()
DB_PATH = Path(os.environ.get("LHB_RADAR_DB", str(DATA_DIR / "lhb_radar.db"))).resolve()
ROSTER_PATH = Path(
    os.environ.get("LHB_RADAR_ROSTER", str(DATA_DIR / "famous_seats.json"))
).resolve()
ROSTER_TEMPLATE_PATH = ROOT_DIR / "lhb" / "roster_default.json"
ACCESS_TOKEN_PATH = Path(
    os.environ.get("LHB_ACCESS_TOKEN_FILE", str(DATA_DIR / "access_token.txt"))
).resolve()
LIVE_PROBABILITY_PATH = Path(
    os.environ.get(
        "LHB_LIVE_PROBABILITY_FILE", str(DATA_DIR / "live_probability.json")
    )
).resolve()
HOLDINGS_PATH = Path(
    os.environ.get("LHB_HOLDINGS_FILE", str(DATA_DIR / "holdings.json"))
).resolve()

HOST = os.environ.get("LHB_RADAR_HOST", "127.0.0.1")
PORT = int(os.environ.get("LHB_RADAR_PORT") or os.environ.get("PORT") or "8765")
COOKIE_SECURE = os.environ.get("LHB_COOKIE_SECURE", "0").lower() in {"1", "true", "yes", "on"}
TRUST_LOOPBACK = os.environ.get("LHB_TRUST_LOOPBACK", "1").lower() not in {
    "0",
    "false",
    "no",
    "off",
}

# 中国 A 股使用固定的 UTC+8，无夏令时，避免 Windows 缺少 tzdata。
CN_TZ = timezone(timedelta(hours=8), name="Asia/Shanghai")

DEFAULT_TRACKING_START = os.environ.get("LHB_TRACKING_START", "2026-12-16")
DEFAULT_LOOKBACK_DAYS = 60
DEFAULT_WINDOW_DAYS = 30

# 工作日盘后自动同步时间（北京时间）。若当天数据尚未发布，后面的时段会继续重试。
SCHEDULE_SLOTS = ((17, 35), (19, 40), (21, 20))

DATA_SOURCE_NAME = "东方财富公开龙虎榜数据"
PRICE_SOURCE_NAME = "腾讯证券日K行情（东方财富日K备用）"


def now_cn() -> datetime:
    return datetime.now(CN_TZ)


def today_cn() -> date:
    return now_cn().date()


def iso_now() -> str:
    return now_cn().isoformat(timespec="seconds")


def parse_date(value: str | date | None, default: date | None = None) -> date | None:
    if value is None or value == "":
        return default
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return date.fromisoformat(str(value)[:10])


def window_bounds(as_of: date, window_days: int = DEFAULT_WINDOW_DAYS) -> tuple[date, date]:
    """返回 [开始日, 结束日]（含首尾）。

    30 日窗口取 as_of 往前 30 个自然日，因此含首尾共 31 个自然日，
    与对话中“11月16日至12月16日”的取法一致。
    """

    days = max(1, min(int(window_days), 180))
    return as_of - timedelta(days=days), as_of


def compact_date(value: str | date) -> str:
    d = parse_date(value)
    return d.strftime("%Y%m%d") if d else ""


def next_scheduled_run(now: datetime | None = None) -> datetime:
    """返回下一个工作日盘后自动同步时段（北京时间）。"""

    current = now.astimezone(CN_TZ) if now else now_cn()
    for _ in range(0, 8):
        if current.weekday() < 5:
            for hour, minute in SCHEDULE_SLOTS:
                candidate = current.replace(
                    hour=hour, minute=minute, second=0, microsecond=0
                )
                if candidate > current:
                    return candidate
        current = (current + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
    return current
