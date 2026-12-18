"""内置盘后自动同步调度器。"""

from __future__ import annotations

import threading
from datetime import time

from .config import SCHEDULE_SLOTS, now_cn, parse_date
from .db import connect


class AutoScheduler(threading.Thread):
    """工作日在盘后时段自动拉取；若当天数据尚未发布，后续时段会重试。"""

    def __init__(self, manager, db_path, stop_event: threading.Event) -> None:
        super().__init__(daemon=True, name="lhb-scheduler")
        self.manager = manager
        self.db_path = db_path
        self.stop_event = stop_event
        self._attempted: set[tuple[str, str]] = set()
        self._attempted_day = ""

    def _latest_data_date(self) -> str | None:
        conn = connect(self.db_path)
        try:
            row = conn.execute("SELECT MAX(trade_date) AS d FROM lhb_stock_daily").fetchone()
            return row["d"] if row and row["d"] else None
        finally:
            conn.close()

    def run(self) -> None:
        while not self.stop_event.is_set():
            try:
                self._tick()
            except Exception as exc:  # noqa: BLE001
                print(f"[scheduler] {type(exc).__name__}: {exc}", flush=True)
            self.stop_event.wait(20)

    def _tick(self) -> None:
        now = now_cn()
        day_key = now.date().isoformat()
        if day_key != self._attempted_day:
            self._attempted_day = day_key
            self._attempted = set()
        if now.weekday() >= 5:
            return
        passed_slot: tuple[int, int] | None = None
        for hour, minute in SCHEDULE_SLOTS:
            if now.time() >= time(hour, minute):
                passed_slot = (hour, minute)
        if passed_slot is None:
            return
        key = (day_key, f"{passed_slot[0]:02d}:{passed_slot[1]:02d}")
        if key in self._attempted:
            return
        status = self.manager.status()
        if status.get("running"):
            return
        latest = self._latest_data_date()
        if latest and latest >= day_key:
            self._attempted.add(key)
            return
        self._attempted.add(key)
        label = f"scheduler-{key[1]}"
        self.manager.trigger(mode="incremental", trigger=label)
