"""本地 HTTP 服务与 JSON API（仅标准库）。"""

from __future__ import annotations

import base64
import binascii
import hmac
import json
import mimetypes
import os
import re
import socket
import traceback
import urllib.parse
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import (
    __version__,
    analytics,
    config,
    duizi,
    fundflow,
    holdings_alerts,
    holdings_ocr,
    intraday,
    intraday_market,
    index_market,
    limit_up,
    portfolio,
    quotes,
    stock_intelligence,
    stock_unusual,
    technical,
    trade_signals,
)
from .config import WEB_DIR, today_cn
from . import lan
from .sync import SyncManager

STATIC_FILES = {
    "index.html": "text/html; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
    "styles.css": "text/css; charset=utf-8",
    "favicon.svg": "image/svg+xml",
    "manifest.webmanifest": "application/manifest+json; charset=utf-8",
    "apple-touch-icon.png": "image/png",
    "icons/icon-192.png": "image/png",
    "icons/icon-512.png": "image/png",
    "icons/icon-rounded-180.png": "image/png",
    "vendor/qrcode.min.js": "text/javascript; charset=utf-8",
    "vendor/qrcode.LICENSE.txt": "text/plain; charset=utf-8",
}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "SAMEORIGIN",
}


@dataclass
class AppContext:
    db_path: Path
    manager: SyncManager
    lan_mode: bool = False
    access_token: str | None = None
    token_fixed: bool = False
    trust_loopback: bool = True
    host: str = "127.0.0.1"
    port: int = 8765

    def __post_init__(self) -> None:
        self.db_path = Path(self.db_path)


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _int_param(query: dict[str, list[str]], name: str, default: int, minimum: int, maximum: int) -> int:
    values = query.get(name)
    if not values or values[0] == "":
        return default
    try:
        value = int(values[0])
    except (TypeError, ValueError) as exc:
        raise ApiError(f"参数 {name} 必须是整数") from exc
    return max(minimum, min(maximum, value))


def _bool_param(query: dict[str, list[str]], name: str, default: bool) -> bool:
    values = query.get(name)
    if not values:
        return default
    return values[0].strip().lower() not in {"0", "false", "no", "off"}


def _str_param(query: dict[str, list[str]], name: str, default: str = "") -> str:
    values = query.get(name)
    return values[0].strip() if values else default


def _date_param(query: dict[str, list[str]], name: str) -> str | None:
    value = _str_param(query, name)
    return value or None


def _price_bars_for_codes(conn, codes: list[str], *, days: int = 45) -> dict[str, list[dict[str, Any]]]:
    """Load recent daily OHLC bars from the local prices table for signal replay."""
    clean = [str(code) for code in codes if code]
    if not clean:
        return {}
    start = (today_cn() - timedelta(days=days)).isoformat()
    placeholders = ",".join("?" for _ in clean)
    rows = conn.execute(
        f"""
        SELECT code, trade_date, open, high, low, close, volume
        FROM prices
        WHERE code IN ({placeholders}) AND trade_date >= ?
        ORDER BY code, trade_date
        """,
        (*clean, start),
    ).fetchall()
    bars: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        bars.setdefault(row["code"], []).append(
            {
                "date": row["trade_date"],
                "open": row["open"],
                "high": row["high"],
                "low": row["low"],
                "close": row["close"],
                "volume": row["volume"],
            }
        )
    return bars


def _live_probability_payload(code: str) -> dict[str, Any]:
    """读取本机概率 worker 写出的实时结果。"""
    path = config.LIVE_PROBABILITY_PATH
    if not path.exists():
        return {
            "available": False,
            "reason": "worker_not_running",
            "message": "实时概率服务未启动。",
            "coverage_count": 0,
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {
            "available": False,
            "reason": "worker_error",
            "message": "实时概率结果文件无法读取，请查看概率 worker 日志。",
            "coverage_count": 0,
        }
    now = config.now_cn()
    generated_at = data.get("generated_at")
    age_seconds: float | None = None
    if generated_at:
        try:
            parsed = datetime.fromisoformat(str(generated_at))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=config.CN_TZ)
            age_seconds = max(0.0, (now - parsed).total_seconds())
        except ValueError:
            age_seconds = None
    stale = age_seconds is None or age_seconds > 90
    stocks = data.get("stocks") or {}
    entry = stocks.get(code) if isinstance(stocks, dict) else None
    missing_latest = data.get("missing_latest") or []
    base = {
        "worker": data.get("worker"),
        "model_version": data.get("model_version"),
        "generated_at": generated_at,
        "feature_date": data.get("feature_date"),
        "target_date": data.get("target_date"),
        "is_intraday_provisional": data.get("is_intraday_provisional"),
        "universe_size": data.get("universe_size"),
        "coverage_count": data.get("coverage_count"),
        "missing_count": len(missing_latest),
        "age_seconds": round(age_seconds, 1) if age_seconds is not None else None,
        "stale": stale,
        "validation": data.get("validation") or {},
        "notes": data.get("notes") or [],
        "source": data.get("source"),
        "market": data.get("market"),
    }
    if not entry:
        if code in {str(item) for item in missing_latest}:
            return {
                **base,
                "available": False,
                "reason": "no_latest_market_data",
                "message": "该股停牌或暂无最新交易日行情，未生成实时概率。",
            }
        return {
            **base,
            "available": False,
            "reason": "not_covered",
            "message": (
                f"该股暂不在实时覆盖范围内（当前可计算 {data.get('coverage_count') or 0}/"
                f"{data.get('universe_size') or 0} 只）。"
            ),
        }
    return {
        **base,
        "available": True,
        "reason": None,
        "stock": entry,
    }


def make_handler(ctx: AppContext) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = f"LhbRadar/{__version__}"
        protocol_version = "HTTP/1.1"

        # ---------- helpers ----------
        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
            if getattr(self.server, "quiet", False):
                return
            message = fmt % args
            message = re.sub(r"(?i)(token=)[^&\s\"]+", r"\1***", message)
            print(f"[web] {self.address_string()} {message}", flush=True)

        def _client_is_local(self) -> bool:
            return lan.is_loopback(self.client_address[0])

        def _client_is_direct_local(self) -> bool:
            if not self._client_is_local():
                return False
            return not ctx.lan_mode or ctx.trust_loopback

        def _candidate_tokens(self) -> list[str]:
            values: list[str] = []
            header = self.headers.get("X-Access-Token")
            if header:
                values.append(header.strip())
            cookie_header = self.headers.get("Cookie") or ""
            for part in cookie_header.split(";"):
                name, _, value = part.strip().partition("=")
                if name == "lhb_token" and value:
                    values.append(urllib.parse.unquote(value.strip()))
            parsed = urllib.parse.urlsplit(self.path)
            for value in urllib.parse.parse_qs(parsed.query, keep_blank_values=False).get("token", []):
                if value:
                    values.append(value.strip())
            return [value for value in values if value]

        def _auth_ok(self) -> bool:
            if not ctx.lan_mode:
                return True
            if ctx.trust_loopback and self._client_is_local():
                return True
            expected = str(ctx.access_token or "")
            if not expected:
                return False
            expected_bytes = expected.encode("utf-8")
            for candidate in self._candidate_tokens():
                if hmac.compare_digest(candidate.encode("utf-8"), expected_bytes):
                    return True
            return False

        def _issue_cookie_if_needed(self) -> None:
            if not ctx.lan_mode or not ctx.access_token:
                return
            if ctx.trust_loopback and self._client_is_local():
                return
            if not self._auth_ok():
                return
            value = urllib.parse.quote(str(ctx.access_token), safe="")
            cookie = f"lhb_token={value}; Max-Age=31536000; Path=/; HttpOnly; SameSite=Lax"
            if config.COOKIE_SECURE:
                cookie += "; Secure"
            self._pending_headers["Set-Cookie"] = cookie

        def _require_auth(self) -> bool:
            if self._auth_ok():
                self._issue_cookie_if_needed()
                return True
            self._error(401, "需要配对码", code="pairing_required")
            return False

        def _lan_info_payload(self) -> dict[str, Any]:
            if ctx.host in {"0.0.0.0", ""}:
                local_url = f"http://127.0.0.1:{ctx.port}/"
            else:
                local_url = f"http://{ctx.host}:{ctx.port}/"
            if not ctx.lan_mode:
                return {
                    "lan_mode": False,
                    "local_url": local_url,
                    "token_fixed": ctx.token_fixed,
                    "urls": [],
                    "hint": "当前为仅本机模式；请使用“启动-手机访问”方式启动后再让手机访问。",
                }
            token = str(ctx.access_token or "")
            addresses = (
                lan.local_ipv4_addresses()
                if ctx.host in {"0.0.0.0", ""}
                else [ctx.host]
            )
            urls = []
            for address in addresses:
                base = f"http://{address}:{ctx.port}/"
                pair = f"{base}?token={urllib.parse.quote(token, safe='')}#/stocks"
                urls.append({"address": address, "url": base, "pair_url": pair})
            return {
                "lan_mode": True,
                "local_url": local_url,
                "token_fixed": ctx.token_fixed,
                "token": token,
                "urls": urls,
                "hostname": socket.gethostname(),
                "hint": "确保 iPhone 与这台电脑连接同一个 Wi-Fi，并用相机扫描二维码。",
            }

        def _send_bytes(
            self,
            status: int,
            body: bytes,
            content_type: str,
            *,
            cache: str = "no-store",
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            for key, value in SECURITY_HEADERS.items():
                self.send_header(key, value)
            combined_headers = {**self._pending_headers, **(extra_headers or {})}
            for key, value in combined_headers.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self._send_bytes(status, body, "application/json; charset=utf-8")

        def _error(self, status: int, message: str, *, code: str | None = None) -> None:
            payload: dict[str, Any] = {"error": message}
            if code:
                payload["code"] = code
            self._json(payload, status=status)

        def _query(self, raw_query: str) -> dict[str, list[str]]:
            return urllib.parse.parse_qs(raw_query, keep_blank_values=True)

        def _read_json_body(self, *, max_bytes: int = 100_000) -> dict[str, Any]:
            length_header = self.headers.get("Content-Length") or "0"
            try:
                length = int(length_header)
            except ValueError as exc:
                raise ApiError("请求体长度无效") from exc
            if length > max_bytes:
                raise ApiError("请求体过大", status=413)
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as exc:
                raise ApiError("请求体不是合法的 JSON") from exc
            if not isinstance(payload, dict):
                raise ApiError("请求体应为 JSON 对象")
            return payload

        # ---------- routing ----------
        def do_GET(self) -> None:  # noqa: N802
            self._pending_headers: dict[str, str] = {}
            try:
                self._handle_get()
            except ApiError as exc:
                self._error(exc.status, exc.message)
            except analytics.NotFoundError as exc:
                self._error(404, str(exc))
            except analytics.AnalyticsError as exc:
                self._error(400, str(exc))
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._error(500, f"服务器内部错误：{type(exc).__name__}: {exc}")

        def do_HEAD(self) -> None:  # noqa: N802
            self.do_GET()

        def do_POST(self) -> None:  # noqa: N802
            self._pending_headers = {}
            try:
                self._handle_post()
            except ApiError as exc:
                self._error(exc.status, exc.message)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._error(500, f"服务器内部错误：{type(exc).__name__}: {exc}")

        def _handle_get(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            query = self._query(parsed.query)
            if ctx.lan_mode:
                # 手机扫码首次打开（?token=...）时即写入 SameSite Cookie，
                # 之后 CSV 导出等普通链接下载也会自动携带鉴权信息。
                self._issue_cookie_if_needed()
            if path in ("/", "/index.html"):
                self._static("index.html")
                return
            if path.startswith("/assets/"):
                name = path.rsplit("/", 1)[-1]
                self._static(name)
                return
            if path.lstrip("/") in STATIC_FILES:
                self._static(path.lstrip("/"))
                return
            if path in {"/favicon.ico", "/favicon.svg"}:
                self._static("favicon.svg")
                return
            if path.startswith("/api/"):
                self._handle_api_get(path, query)
                return
            # 支持无 hash 的分享/书签路径：回退到单页应用，由前端处理。
            if "." not in path.rsplit("/", 1)[-1]:
                self._static("index.html")
                return
            self._error(404, "资源不存在")

        def _static(self, name: str) -> None:
            if name not in STATIC_FILES:
                self._error(404, "资源不存在")
                return
            file_path = WEB_DIR / name
            if not file_path.exists():
                self._error(404, "资源不存在")
                return
            body = file_path.read_bytes()
            content_type = STATIC_FILES.get(name) or mimetypes.guess_type(name)[0] or "application/octet-stream"
            self._send_bytes(200, body, content_type, cache="no-cache")

        def _handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
            if path == "/api/health":
                auth_ok = self._auth_ok()
                self._issue_cookie_if_needed()
                self._json(
                    {
                        "ok": True,
                        "version": __version__,
                        "now": config.now_cn().isoformat(timespec="seconds"),
                        "lan_mode": ctx.lan_mode,
                        "client_local": self._client_is_local(),
                        "lan_info_available": (
                            self._client_is_direct_local() if ctx.lan_mode else False
                        ),
                        "needs_pairing": bool(ctx.lan_mode and not auth_ok),
                    }
                )
                return
            if not self._require_auth():
                return
            if path == "/api/lan-info":
                if not self._client_is_direct_local():
                    self._error(403, "配对信息仅可在运行服务的电脑本机查看")
                    return
                self._json(self._lan_info_payload())
                return
            quote_match = re.fullmatch(r"/api/quote/(\d{6})", path)
            if quote_match:
                try:
                    code = quote_match.group(1)
                    quote = quotes.fetch_quote(code)
                    try:
                        warning = duizi.analyze_quote(code, quote)
                    except Exception:  # noqa: BLE001
                        warning = None
                    if warning:
                        quote["duizi"] = warning
                    self._json(quote)
                except quotes.QuoteError as exc:
                    self._error(503, str(exc))
                return
            extra_match = re.fullmatch(r"/api/stocks/(\d{6})/extra", path)
            if extra_match:
                code = extra_match.group(1)
                payload: dict[str, Any] = {"code": code}
                try:
                    fund_flow = fundflow.fetch_fund_flow(code, days=60)
                    all_days = fund_flow.get("days") or []
                    payload["fund_flow"] = {**fund_flow, "days": all_days[-10:]}
                    payload["fund_flow_daily"] = [
                        {
                            "date": day.get("date"),
                            "inflow": day.get("total_inflow"),
                            "outflow": day.get("total_outflow"),
                            "net": day.get("total_net"),
                            "main_net": day.get("main_net"),
                            "intraday": bool(day.get("intraday")),
                        }
                        for day in all_days
                    ]
                except Exception as exc:  # noqa: BLE001
                    payload["fund_flow"] = {"error": str(exc) or "资金流向暂时不可用"}
                    payload["fund_flow_daily"] = []
                try:
                    current_flow = fundflow.fetch_intraday_fund_flow(code)
                    if current_flow and current_flow.get("error"):
                        raise fundflow.FundFlowError(str(current_flow["error"]))
                    current_flow["signal"] = fundflow.classify_flow_price(
                        current_flow, current_flow.get("change_pct")
                    )
                    payload["current_fund_flow"] = current_flow
                except Exception as exc:  # noqa: BLE001
                    # On closed/non-trading days, use the latest completed trading day's flow.
                    try:
                        history = fundflow.fetch_fund_flow(code, days=3)
                        completed = next(
                            (item for item in reversed(history.get("days", [])) if item.get("date")),
                            None,
                        )
                        if not completed:
                            raise fundflow.FundFlowError("没有可用的上一交易日资金流向")
                        completed = dict(completed)
                        completed["signal"] = fundflow.classify_flow_price(
                            completed, completed.get("change_pct")
                        )
                        completed["is_previous_day"] = True
                        payload["current_fund_flow"] = completed
                    except Exception as history_exc:  # noqa: BLE001
                        payload["current_fund_flow"] = {
                            "error": str(history_exc) or str(exc) or "资金流向暂时不可用"
                        }
                try:
                    payload["stock_unusual"] = stock_unusual.fetch_stock_unusual(code)
                except Exception as exc:  # noqa: BLE001
                    payload["stock_unusual"] = {
                        "code": code,
                        "items": [],
                        "error": str(exc) or "股票异动数据暂时不可用",
                    }
                try:
                    payload["technical"] = technical.fetch_technical(code)
                except Exception as exc:  # noqa: BLE001
                    payload["technical"] = {"error": str(exc) or "技术指标暂时不可用"}
                try:
                    payload["intraday"] = intraday.fetch_intraday(code)
                except Exception as exc:  # noqa: BLE001
                    payload["intraday"] = {"error": str(exc) or "盘中异动暂时不可用"}
                try:
                    conn = analytics_db_connect(ctx)
                    try:
                        payload["lhb_daily"] = analytics.get_stock_lhb_daily(conn, code)
                    finally:
                        conn.close()
                except Exception:  # noqa: BLE001
                    payload["lhb_daily"] = []
                self._json(payload)
                return
            window = _int_param(query, "window", config.DEFAULT_WINDOW_DAYS, 1, 180)
            as_of = _date_param(query, "as_of")
            if as_of:
                try:
                    date.fromisoformat(as_of)
                except ValueError as exc:
                    raise ApiError("as_of 日期格式应为 YYYY-MM-DD") from exc
            conn = analytics_db_connect(ctx)
            try:
                if path == "/api/status":
                    self._json({"sync": ctx.manager.status(), "server_time": config.now_cn().isoformat(timespec="seconds")})
                    return
                if path == "/api/meta":
                    self._json(analytics.get_meta(conn))
                    return
                if path == "/api/overview":
                    self._json(analytics.get_overview(conn, as_of=as_of, window_days=window))
                    return
                if path in {"/api/market-status", "/api/market-status/"}:
                    try:
                        self._json(index_market.get_market_status())
                    except index_market.IndexMarketError as exc:
                        self._error(503, str(exc))
                    return
                if path in {"/api/market-anomalies", "/api/market-anomalies/"}:
                    try:
                        self._json(index_market.get_market_status())
                    except index_market.IndexMarketError as exc:
                        self._error(503, str(exc))
                    return
                if path == "/api/intraday-anomalies":
                    scope = analytics.get_window_stock_scope(
                        conn, as_of=as_of, window_days=window, famous_only=True
                    )
                    payload = intraday_market.build_anomalies(
                        scope["codes"],
                        scope["names"],
                        exclude_st=True,
                        exclude_chinext=True,
                    )
                    payload["scope_as_of"] = scope["as_of"]
                    payload["window_start"] = scope["window_start"]
                    payload["window_end"] = scope["window_end"]
                    self._json(payload)
                    return
                if path == "/api/trade-signals":
                    scope = analytics.get_window_stock_scope(
                        conn, as_of=as_of, window_days=window, famous_only=True
                    )
                    try:
                        payload = trade_signals.build_signals(
                            scope["codes"], scope["names"]
                        )
                    except trade_signals.SignalError as exc:
                        self._error(503, str(exc))
                        return
                    try:
                        bars_by_code = _price_bars_for_codes(conn, scope["codes"])
                        previous = trade_signals.build_previous_signals(
                            scope["codes"],
                            scope["names"],
                            bars_by_code=bars_by_code,
                        )
                        previous_codes = sorted(
                            {
                                str(item.get("code"))
                                for side in ("buy", "sell")
                                for item in (previous.get(side) or {}).get("items") or []
                                if item.get("code")
                            }
                        )
                        today_quotes: dict[str, dict[str, Any]] = {}
                        if previous_codes:
                            try:
                                today_quotes = quotes.fetch_quotes(previous_codes)
                            except Exception:  # noqa: BLE001
                                today_quotes = {}
                        payload["previous"] = trade_signals.with_today_performance(
                            previous,
                            today_quotes,
                            bars_by_code=bars_by_code,
                        )
                    except Exception:  # noqa: BLE001
                        payload["previous"] = {
                            "date": None,
                            "error": "前一日对比数据暂时不可用",
                            "buy": {"count": 0, "candidate_count": 0, "items": []},
                            "sell": {"count": 0, "candidate_count": 0, "items": []},
                        }
                    payload["scope_as_of"] = scope["as_of"]
                    payload["window_start"] = scope["window_start"]
                    payload["window_end"] = scope["window_end"]
                    self._json(payload)
                    return
                if path == "/api/limit-up" or path == "/api/limit-up/":
                    date_text = _str_param(query, "date")
                    if date_text and not re.fullmatch(r"\d{8}|\d{4}-\d{2}-\d{2}", date_text):
                        raise ApiError("date 参数格式应为 YYYY-MM-DD 或 YYYYMMDD")
                    try:
                        payload = limit_up.build_limit_up_board(date_text or None)
                    except limit_up.LimitUpError as exc:
                        self._error(503, str(exc))
                        return
                    self._json(payload)
                    return
                if path == "/api/stock-search":
                    q = _str_param(query, "q")
                    if not q:
                        self._json({"query": "", "items": []})
                        return
                    limit = _int_param(query, "limit", 10, 1, 20)
                    try:
                        payload = portfolio.search_stocks(q, limit=limit)
                    except portfolio.PortfolioError as exc:
                        self._error(503, str(exc))
                        return
                    self._json(payload)
                    return
                if path == "/api/holdings/intraday-alerts":
                    try:
                        payload = holdings_alerts.build_holding_alerts()
                    except portfolio.PortfolioError as exc:
                        self._error(500, str(exc))
                        return
                    self._json(payload)
                    return
                if path == "/api/holdings/intelligence":
                    payload = stock_intelligence.build_holdings_intelligence()
                    self._json(payload)
                    return
                if path == "/api/holdings":
                    try:
                        payload = portfolio.analyze_holdings()
                    except portfolio.PortfolioError as exc:
                        self._error(500, str(exc))
                        return
                    self._json(payload)
                    return
                if path == "/api/stocks":
                    limit_raw = _str_param(query, "limit")
                    limit = None
                    if limit_raw:
                        limit = _int_param(query, "limit", 100, 1, 500)
                    payload = analytics.get_stocks(
                        conn,
                        as_of=as_of,
                        window_days=window,
                        q=_str_param(query, "q"),
                        sort=_str_param(query, "sort", "hot"),
                        limit=limit,
                        famous_only=_bool_param(query, "famous_only", True),
                    )
                    self._json(payload)
                    return
                probability_match = re.fullmatch(r"/api/stocks/(\d{6})/probability", path)
                if probability_match:
                    self._json(_live_probability_payload(probability_match.group(1)))
                    return
                intelligence_match = re.fullmatch(
                    r"/api/stocks/(\d{6})/intelligence", path
                )
                if intelligence_match:
                    try:
                        payload = stock_intelligence.build_stock_intelligence(
                            intelligence_match.group(1)
                        )
                    except stock_intelligence.IntelligenceError as exc:
                        raise ApiError(str(exc), status=400) from exc
                    self._json(payload)
                    return
                match = re.fullmatch(r"/api/stocks/([^/]+)", path)
                if match:
                    code = urllib.parse.unquote(match.group(1)).strip()
                    if not re.fullmatch(r"\d{6}", code):
                        raise ApiError("股票代码应为 6 位数字")
                    self._json(analytics.get_stock_detail(conn, code, as_of=as_of, window_days=window))
                    return
                if path == "/api/seats":
                    self._json(
                        analytics.get_seats(
                            conn,
                            as_of=as_of,
                            window_days=window,
                            q=_str_param(query, "q"),
                        )
                    )
                    return
                match = re.fullmatch(r"/api/seats/([^/]+)", path)
                if match:
                    alias = urllib.parse.unquote(match.group(1)).strip()
                    payload = analytics.get_seat_detail(
                        conn, alias, as_of=as_of, window_days=window
                    )
                    positions = payload.get("positions") or []
                    codes = [p.get("code") for p in positions if p.get("code")]
                    if codes:
                        try:
                            live_quotes = quotes.fetch_quotes(codes)
                        except Exception:  # noqa: BLE001
                            live_quotes = {}
                        for position in positions:
                            quote = live_quotes.get(position.get("code"))
                            if not quote:
                                continue
                            position["live_price"] = quote.get("price")
                            position["live_change_pct"] = quote.get("change_pct")
                            position["live_timestamp"] = quote.get("timestamp")
                            position["live_is_stale"] = quote.get("is_stale")
                    self._json(payload)
                    return
                if path == "/api/records":
                    limit = _int_param(query, "limit", 40, 1, 100)
                    self._json(analytics.get_records(conn, limit=limit))
                    return
                if path == "/api/export/positions.csv":
                    text = analytics.export_positions_csv(conn, as_of=as_of, window_days=window)
                    stamp = as_of or analytics.resolve_as_of(conn) or today_cn()
                    filename = f"lhb_positions_{stamp}.csv"
                    body = text.encode("utf-8")
                    self._send_bytes(
                        200,
                        body,
                        "text/csv; charset=utf-8",
                        cache="no-store",
                        extra_headers={"Content-Disposition": f'attachment; filename="{filename}"'},
                    )
                    return
                self._error(404, "接口不存在")
            finally:
                conn.close()

        def _handle_post(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path.rstrip("/")
            if not self._require_auth():
                return
            if path == "/api/lan/rotate-token":
                if not ctx.lan_mode:
                    self._error(400, "当前不是手机访问模式")
                    return
                if not self._client_is_direct_local():
                    self._error(403, "只能在运行服务的电脑本机更换配对码")
                    return
                if ctx.token_fixed:
                    self._error(400, "配对码由环境变量 LHB_ACCESS_TOKEN 固定，无法在页面内更换")
                    return
                ctx.access_token = lan.load_or_create_access_token(force=True)
                self._json({"ok": True, **self._lan_info_payload()})
                return
            if path == "/api/holdings":
                payload = self._read_json_body()
                try:
                    result = portfolio.upsert_holding(
                        payload.get("code"),
                        payload.get("quantity"),
                        payload.get("cost"),
                        payload.get("name"),
                    )
                except portfolio.PortfolioError as exc:
                    self._error(400, str(exc))
                    return
                self._json({"ok": True, **result})
                return
            if path == "/api/holdings/import":
                payload = self._read_json_body()
                try:
                    result = portfolio.upsert_many(
                        payload.get("items"), replace=bool(payload.get("replace"))
                    )
                except portfolio.PortfolioError as exc:
                    self._error(400, str(exc))
                    return
                self._json({"ok": True, **result})
                return
            if path == "/api/holdings/ocr":
                payload = self._read_json_body(max_bytes=22_000_000)
                image = payload.get("image")
                if not isinstance(image, str) or not image.strip():
                    raise ApiError("没有收到截图")
                if image.startswith("data:"):
                    try:
                        header, encoded = image.split(",", 1)
                    except ValueError as exc:
                        raise ApiError("截图编码无效") from exc
                    if not header.startswith("data:image/"):
                        raise ApiError("截图格式仅支持图片")
                else:
                    encoded = image
                try:
                    raw = base64.b64decode(encoded.strip(), validate=True)
                except (binascii.Error, ValueError) as exc:
                    raise ApiError("截图编码无效") from exc
                try:
                    result = holdings_ocr.recognize_image(raw)
                except holdings_ocr.HoldingsOcrError as exc:
                    self._error(400, str(exc))
                    return
                self._json({"ok": True, **result})
                return
            if path == "/api/holdings/delete":
                payload = self._read_json_body()
                try:
                    deleted = portfolio.delete_holding(payload.get("code"))
                except portfolio.PortfolioError as exc:
                    self._error(400, str(exc))
                    return
                self._json({"ok": True, "deleted": deleted})
                return
            if path != "/api/sync":
                self._error(404, "接口不存在")
                return
            payload = self._read_json_body()
            mode = str(payload.get("mode") or "incremental").strip().lower()
            if mode not in {"incremental", "backfill"}:
                raise ApiError("mode 只能是 incremental 或 backfill")
            start_value = payload.get("start_date")
            end_value = payload.get("end_date")
            start_date: date | None = None
            end_date: date | None = None
            if start_value or end_value:
                if not (start_value and end_value):
                    raise ApiError("自定义日期范围必须同时提供 start_date 和 end_date")
                try:
                    start_date = date.fromisoformat(str(start_value))
                    end_date = date.fromisoformat(str(end_value))
                except ValueError as exc:
                    raise ApiError("日期格式应为 YYYY-MM-DD") from exc
                if start_date > end_date:
                    raise ApiError("开始日期不能晚于结束日期")
                if end_date > today_cn():
                    raise ApiError("结束日期不能晚于今天")
                if (end_date - start_date).days > 366:
                    raise ApiError("单次同步范围不能超过 366 天")
            ok, status = ctx.manager.trigger(
                mode=mode,
                trigger="manual",
                start_date=start_date,
                end_date=end_date,
            )
            if not ok:
                self._json(
                    {"error": "已有同步任务正在进行", "sync": status},
                    status=409,
                )
                return
            self._json(
                {"message": "同步任务已启动", "sync": status},
                status=202,
            )

    return Handler


def analytics_db_connect(ctx: AppContext):
    # 延迟导入避免循环依赖；每次请求一个短连接，WAL 模式下读取与同步互不阻塞。
    from .db import connect

    return connect(ctx.db_path)


class RadarHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # Windows 上 SO_REUSEADDR 允许多个进程绑定同一端口，容易出现“旧实例只监听
    # 127.0.0.1、新实例监听 0.0.0.0”的分裂状态；禁用后重复启动会正确报端口占用。
    allow_reuse_address = os.name != "nt"

    def __init__(self, server_address, handler, ctx: AppContext):
        super().__init__(server_address, handler)
        self.ctx = ctx
        self.quiet = False

    def handle_error(self, request, client_address) -> None:  # noqa: ANN001
        # 浏览器关闭标签页/刷新时会正常断开 keep-alive 连接；不把这类
        # 客户端断开当作服务端异常打印堆栈。
        import sys

        exc = sys.exc_info()[1]
        if isinstance(
            exc,
            (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError),
        ):
            return
        if isinstance(exc, OSError):
            return
        super().handle_error(request, client_address)
