"""命令行单次同步，用于 Windows 计划任务或手动补数据。"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from lhb import config
from lhb.config import CN_TZ, today_cn
from lhb.db import connect
from lhb.sync import sync_now


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="单次拉取并入库龙虎榜数据")
    parser.add_argument("--mode", choices=["incremental", "backfill"], default="incremental")
    parser.add_argument("--start", default="")
    parser.add_argument("--end", default="")
    parser.add_argument("--trigger", default="task")
    parser.add_argument("--db", default=str(config.DB_PATH))
    parser.add_argument(
        "--skip-if-current",
        action="store_true",
        help="如果今天的数据已经落库，直接跳过（供盘后重试任务使用）",
    )
    parser.add_argument("--log-file", default="", help="追加写入运行日志的路径")
    args = parser.parse_args(argv)
    start = date.fromisoformat(args.start) if args.start else None
    end = date.fromisoformat(args.end) if args.end else None
    if bool(start) != bool(end):
        print("--start 与 --end 必须同时提供", file=sys.stderr)
        return 2
    log_path = Path(args.log_file) if args.log_file else None

    def log(message: str, error: bool = False) -> None:
        stamp = datetime.now(CN_TZ).isoformat(timespec="seconds")
        line = f"[{stamp}] {message}"
        if log_path:
            try:
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with log_path.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
            except OSError:
                pass
        stream = sys.stderr if error else sys.stdout
        if stream is not None:
            print(line, file=stream, flush=True)

    if args.skip_if_current:
        conn = None
        try:
            conn = connect(args.db)
            row = conn.execute("SELECT MAX(trade_date) AS d FROM lhb_stock_daily").fetchone()
            latest = row["d"] if row else None
        except Exception:  # noqa: BLE001
            latest = None
        finally:
            if conn is not None:
                conn.close()
        if latest and latest >= today_cn().isoformat():
            log(f"今日数据已完整（数据日 {latest}），跳过本次同步。")
            return 0

    try:
        result = sync_now(
            mode=args.mode,
            trigger=args.trigger,
            db_path=args.db,
            start_date=start,
            end_date=end,
            progress=lambda step: log(f"同步：{step}"),
        )
        log(result.get("message") or "同步完成")
        return 0
    except Exception as exc:  # noqa: BLE001
        log(f"同步失败：{type(exc).__name__}: {exc}", error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
