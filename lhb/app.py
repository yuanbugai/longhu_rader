"""启动本地 Web 服务、内置调度器和浏览器。"""

from __future__ import annotations

import argparse
import errno
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from datetime import time as dtime
from pathlib import Path
from typing import Callable
from urllib.request import urlopen

from . import __version__, config, lan
from .config import HOST, PORT, today_cn
from .db import connect, init_db
from .scheduler import AutoScheduler
from .sync import SyncManager, sync_now
from .web import AppContext, RadarHTTPServer, make_handler


def _should_startup_sync(db_path, now) -> bool:
    conn = init_db(db_path)
    try:
        latest = conn.execute(
            "SELECT MAX(trade_date) AS d FROM lhb_stock_daily"
        ).fetchone()["d"]
        coverage_end = conn.execute(
            "SELECT value FROM meta WHERE key='coverage_end'"
        ).fetchone()
        if not latest:
            return True
        if not coverage_end or not coverage_end["value"]:
            return True
        if coverage_end["value"] < now.date().isoformat():
            return True
        if (
            now.weekday() < 5
            and now.time() >= dtime(17, 35)
            and latest < now.date().isoformat()
        ):
            return True
        return False
    finally:
        conn.close()


def create_server(
    *,
    host: str = HOST,
    port: int = PORT,
    db_path=None,
    quiet: bool = False,
    lan_mode: bool = False,
    access_token: str | None = None,
    token_fixed: bool = False,
    trust_loopback: bool = True,
):
    db_path = db_path or config.DB_PATH
    bootstrap = init_db(db_path)
    bootstrap.close()
    manager = SyncManager(db_path=db_path)
    ctx = AppContext(
        db_path=db_path,
        manager=manager,
        lan_mode=lan_mode,
        access_token=access_token,
        token_fixed=token_fixed,
        trust_loopback=trust_loopback,
        host=host,
        port=port,
    )
    server = RadarHTTPServer((host, port), make_handler(ctx), ctx)
    ctx.port = int(server.server_address[1])
    ctx.host = host
    server.quiet = quiet
    return server, manager, ctx


def _make_logger(log_file: str | None) -> Callable[..., None]:
    path = Path(log_file) if log_file else None

    def log(message: str, error: bool = False) -> None:
        stamp = datetime.now(config.CN_TZ).isoformat(timespec="seconds")
        line = f"[{stamp}] {message}"
        if path:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
            except OSError:
                pass
        stream = sys.stderr if error else sys.stdout
        if stream is not None:
            print(line, file=stream, flush=True)

    return log


def _run_sync_once(args) -> int:
    log = _make_logger(args.log_file)
    conn = connect(args.db)
    try:
        if args.skip_if_current:
            row = conn.execute("SELECT MAX(trade_date) AS d FROM lhb_stock_daily").fetchone()
            latest = row["d"] if row else None
            if latest and latest >= today_cn().isoformat():
                log(f"今日数据已完整（数据日 {latest}），跳过本次同步。")
                return 0
    except Exception:  # noqa: BLE001
        pass
    finally:
        conn.close()
    try:
        result = sync_now(
            mode=args.mode,
            trigger=args.trigger,
            db_path=args.db,
            progress=lambda step: log(f"同步：{step}"),
        )
        log(result.get("message") or "同步完成")
        return 0
    except Exception as exc:  # noqa: BLE001
        log(f"同步失败：{type(exc).__name__}: {exc}", error=True)
        return 1


def _bind_host(args) -> str:
    if args.local:
        return "127.0.0.1"
    if args.lan:
        return "0.0.0.0"
    if args.host:
        return args.host
    host_env = os.environ.get("LHB_RADAR_HOST")
    if host_env:
        return host_env
    return HOST


def _is_lan_host(host: str) -> bool:
    return host not in {"127.0.0.1", "localhost", "::1"}


def _existing_service_url(host: str, port: int) -> str | None:
    probe_host = {"0.0.0.0": "127.0.0.1", "::": "::1", "": "127.0.0.1"}.get(
        host, host
    )
    probe_authority = f"[{probe_host}]" if ":" in probe_host else probe_host
    probe_url = f"http://{probe_authority}:{port}/api/health"
    try:
        with urlopen(probe_url, timeout=1.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    if (
        not isinstance(payload, dict)
        or payload.get("ok") is not True
        or payload.get("version") != __version__
    ):
        return None

    browser_authority = f"[{probe_host}]" if ":" in probe_host else probe_host
    return f"http://{browser_authority}:{port}/"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="龙虎游资成本雷达本地服务")
    parser.add_argument(
        "--host",
        default=None,
        help="监听地址；默认仅本机 127.0.0.1。公网/局域网模式请显式使用 --lan 或 --host 0.0.0.0",
    )
    parser.add_argument("--lan", action="store_true", help="绑定 0.0.0.0 并启用手机配对访问")
    parser.add_argument("--local", action="store_true", help="强制仅本机访问（覆盖 --lan）")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-sync", action="store_true")
    parser.add_argument("--no-probability-worker", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--db", default=str(config.DB_PATH))
    parser.add_argument("--sync-once", action="store_true", help="只执行一次同步然后退出（计划任务用）")
    parser.add_argument("--mode", choices=["incremental", "backfill"], default="incremental")
    parser.add_argument("--trigger", default="sync-once")
    parser.add_argument("--skip-if-current", action="store_true")
    parser.add_argument("--log-file", default="")
    args = parser.parse_args(argv)

    if args.sync_once:
        return _run_sync_once(args)

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    host = _bind_host(args)
    lan_mode = _is_lan_host(host)
    access_token = None
    token_fixed = False
    if lan_mode:
        access_token = lan.load_or_create_access_token()
        token_fixed = lan.token_is_fixed()
    try:
        server, manager, ctx = create_server(
            host=host,
            port=args.port,
            db_path=args.db,
            quiet=args.quiet,
            lan_mode=lan_mode,
            access_token=access_token,
            token_fixed=token_fixed,
            trust_loopback=config.TRUST_LOOPBACK,
        )
    except OSError as exc:
        address_in_use = (
            getattr(exc, "winerror", None) == 10048
            or exc.errno == errno.EADDRINUSE
        )
        existing_url = (
            _existing_service_url(host, args.port) if address_in_use else None
        )
        if existing_url:
            print("检测到该端口上的龙虎雷达已经在运行。")
            if args.no_browser:
                print(f"正在运行的服务地址：{existing_url}")
            else:
                try:
                    opened = webbrowser.open(existing_url)
                except webbrowser.Error as browser_exc:
                    print(f"无法自动打开浏览器，请手动访问：{existing_url}（{browser_exc}）")
                else:
                    if opened:
                        print("已打开正在运行的页面。")
                    else:
                        print(f"请访问：{existing_url}")
            return 0
        print(f"无法启动服务：{exc}")
        print(f"端口 {args.port} 可能已被占用，或者本机防火墙不允许绑定 {host}。")
        print("请关闭已经运行的龙虎雷达窗口后重试。")
        return 1
    actual_port = ctx.port
    now = config.now_cn()
    if not args.no_sync and _should_startup_sync(args.db, now):
        ok, _status = manager.trigger(mode="incremental", trigger="startup")
        if not ok:
            print("已有同步任务运行中，跳过启动同步。", flush=True)

    stop_event = threading.Event()
    scheduler = AutoScheduler(manager, args.db, stop_event)
    scheduler.start()
    probability_worker = None
    if not args.no_probability_worker:
        probability_worker = _start_probability_worker()

    ipv4 = lan.local_ipv4_addresses()
    if host in {"0.0.0.0", ""}:
        browser_url = f"http://127.0.0.1:{actual_port}/"
    else:
        browser_url = f"http://{host}:{actual_port}/"
    print("=" * 64)
    print(f" 龙虎游资成本雷达 v{__version__}")
    print(f" 本机访问：{browser_url}")
    if lan_mode:
        print(" 手机访问（需同一 Wi-Fi，首次需配对码）：")
        if host in {"0.0.0.0", ""}:
            addresses = ipv4
        else:
            addresses = [host]
        if addresses:
            for address in addresses:
                print(f"   http://{address}:{actual_port}/  （配对码 {access_token}）")
        else:
            print("   未检测到局域网 IPv4 地址")
        print(" 若 Windows 防火墙弹窗，请选择“允许专用网络访问”。")
    print(" 数据保存在本机，关闭此窗口即停止服务。")
    print("=" * 64)
    if not args.no_browser:
        def _open() -> None:
            time.sleep(1.0)
            try:
                webbrowser.open(browser_url)
            except Exception as exc:  # noqa: BLE001
                print(f"自动打开浏览器失败，请手动访问 {browser_url}（{exc}）", flush=True)

        threading.Thread(target=_open, daemon=True).start()

    try:
        server.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        print("\n收到退出信号，正在停止…", flush=True)
    finally:
        stop_event.set()
        server.shutdown()
        server.server_close()
        _stop_probability_worker(probability_worker)
    return 0


def _start_probability_worker() -> subprocess.Popen | None:
    """Auto-start the optional Python 3.14 live-probability worker."""
    if os.environ.get("LHB_DISABLE_PROBABILITY_WORKER", "").lower() in {"1", "true", "yes", "on"}:
        return None
    worker = config.APP_DIR / "research" / "probability" / "live_worker.py"
    if not worker.exists():
        return None
    override = os.environ.get("LHB_PROBABILITY_PYTHON", "").strip()
    commands: list[list[str]] = []
    if override:
        commands.append([override])
    elif os.name == "nt":
        py_launcher = shutil.which("py")
        if py_launcher:
            commands.append([py_launcher, "-3.14"])
    else:
        for name in ("python3.14", "python3"):
            found = shutil.which(name)
            if found:
                commands.append([found])
                break
    if not commands:
        return None
    base = commands[0]
    command = [
        *base,
        str(worker),
        "--interval",
        "15",
        "--out",
        str(config.LIVE_PROBABILITY_PATH),
    ]
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    log_path = config.DATA_DIR / "probability_worker.log"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log:
            proc = subprocess.Popen(
                command,
                cwd=str(config.APP_DIR),
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                creationflags=flags,
            )
        return proc
    except OSError as exc:
        print(f"实时概率 worker 未能启动：{exc}", flush=True)
        return None


def _stop_probability_worker(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except Exception:  # noqa: BLE001
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    raise SystemExit(main())
