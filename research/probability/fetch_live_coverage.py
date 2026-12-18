#!/usr/bin/env python
"""Expand the live probability coverage beyond the 100-stock research pool.

The research model was trained/validated on 100 stocks. For the live card we
also cover every stock in the app's current Longhu data. Extra stocks are
fetched from Tencent's public qfq daily K-line endpoint with enough history for
all rolling features. Amount/turnover for extra stocks are approximated from
volume and (when available) the live quote-implied float shares.

Outputs (under research/probability/data):
    live_extra_klines.csv.gz
    live_extra_universe.csv
    live_coverage_meta.json
"""

from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = WORKSPACE / "data" / "lhb_radar.db"
TZ = ZoneInfo("Asia/Shanghai")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://gu.qq.com/",
    "Accept": "*/*",
}


def stock_symbol(code: str) -> str:
    if code.startswith("92"):
        return "bj" + code
    if code.startswith("6"):
        return "sh" + code
    if code.startswith(("8", "4")):
        return "bj" + code
    return "sz" + code


def fetch_kline(code: str, limit: int = 120) -> list[list]:
    symbol = stock_symbol(code)
    url = (
        "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param="
        f"{symbol},day,,,{limit},qfq"
    )
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=15) as response:
        payload = json.loads(response.read().decode("utf-8", errors="replace"))
    root = (payload.get("data") or {}).get(symbol) or {}
    return root.get("qfqday") or root.get("day") or []


def fetch_quotes(codes: list[str], batch_size: int = 50) -> dict[str, dict]:
    symbol_to_code = {stock_symbol(code): code for code in codes}
    result: dict[str, dict] = {}
    symbols = list(symbol_to_code)
    for start in range(0, len(symbols), batch_size):
        chunk = symbols[start : start + batch_size]
        url = "https://qt.gtimg.cn/q=" + ",".join(chunk)
        request = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                raw = response.read().decode("gb18030", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        for line in raw.splitlines():
            if '="' not in line or not line.startswith("v_"):
                continue
            symbol = line.split("=", 1)[0][2:]
            code = symbol_to_code.get(symbol)
            if not code:
                continue
            fields = line.split('"', 2)[1].split("~")
            if len(fields) < 46:
                continue
            stamp = fields[30].strip()
            if len(stamp) < 8:
                continue
            result[code] = {
                "date": f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}",
                "name": fields[1].strip(),
                "open": pd.to_numeric(fields[5], errors="coerce"),
                "close": pd.to_numeric(fields[3], errors="coerce"),
                "high": pd.to_numeric(fields[33], errors="coerce"),
                "low": pd.to_numeric(fields[34], errors="coerce"),
                "volume": pd.to_numeric(fields[6], errors="coerce"),
                "amount": pd.to_numeric(fields[37], errors="coerce") * 10000.0,
                "turnover": pd.to_numeric(fields[38], errors="coerce"),
            }
    return result


def build_extra_frame(code: str, name: str, rows: list[list], quote: dict | None) -> pd.DataFrame | None:
    if not rows:
        return None
    records: list[dict] = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 6:
            continue
        values = [pd.to_numeric(value, errors="coerce") for value in row[1:6]]
        if pd.isna(values[0]) or pd.isna(values[1]):
            continue
        records.append(
            {
                "date": str(row[0]),
                "open": values[0],
                "close": values[1],
                "high": values[2],
                "low": values[3],
                "volume": values[4],
            }
        )
    if not records:
        return None
    frame = pd.DataFrame(records).drop_duplicates("date").sort_values("date")
    float_shares = None
    if quote and quote.get("volume") and quote.get("turnover"):
        try:
            volume = float(quote["volume"])
            turnover = float(quote["turnover"])
            if volume > 0 and turnover > 0:
                float_shares = volume * 10000.0 / turnover
        except (TypeError, ValueError):
            float_shares = None
    prev_close = frame["close"].shift(1)
    frame["amount"] = frame["volume"] * 100.0 * (
        (frame["open"] + frame["high"] + frame["low"] + frame["close"]) / 4.0
    )
    if float_shares and float_shares > 0:
        frame["turnover"] = frame["volume"] * 10000.0 / float_shares
    else:
        frame["turnover"] = pd.NA
    frame["amplitude"] = (frame["high"] - frame["low"]) / prev_close * 100.0
    frame["pct_chg"] = (frame["close"] / prev_close - 1.0) * 100.0
    frame["change"] = frame["close"] - prev_close
    # For the latest day prefer the live quote's actual traded values.
    if quote and quote.get("date") == frame["date"].iloc[-1]:
        last = frame.index[-1]
        for field in ("open", "close", "high", "low", "volume"):
            value = quote.get(field)
            if value is not None and pd.notna(value):
                frame.at[last, field] = value
        if quote.get("amount") is not None and pd.notna(quote["amount"]) and quote["amount"] > 0:
            frame.at[last, "amount"] = quote["amount"]
        if quote.get("turnover") is not None and pd.notna(quote["turnover"]):
            frame.at[last, "turnover"] = quote["turnover"]
        # Keep the derived daily pct/change/amplitude from the live quote when supplied.
        if quote.get("name"):
            name = quote["name"]
    frame["code"] = code
    frame["name"] = name
    return frame


def main() -> None:
    base = pd.read_csv(DATA_DIR / "universe.csv", dtype={"code": str})
    base_codes = {str(code) for code in base["code"]}
    names = dict(zip(base["code"].astype(str), base["name"].astype(str)))
    conn = sqlite3.connect(DB_PATH)
    lhb_codes = {str(row[0]) for row in conn.execute("SELECT DISTINCT code FROM lhb_stock_daily")}
    for code, name in conn.execute("SELECT code, name FROM stocks"):
        names.setdefault(str(code), str(name))
    conn.close()
    union = sorted(base_codes | lhb_codes)
    extra = sorted(set(union) - base_codes)
    for code in extra:
        names.setdefault(code, code)
    print(f"[coverage] base={len(base_codes)} lhb={len(lhb_codes)} union={len(union)} extra={len(extra)}", flush=True)

    quotes = fetch_quotes(extra)
    print(f"[coverage] quotes={len(quotes)}/{len(extra)}", flush=True)

    frames: list[pd.DataFrame] = []
    failed: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        future_map = {pool.submit(fetch_kline, code, 120): code for code in extra}
        done = 0
        for future in as_completed(future_map):
            code = future_map[future]
            done += 1
            try:
                rows = future.result()
                frame = build_extra_frame(code, names.get(code, code), rows, quotes.get(code))
                if frame is None:
                    failed.append({"code": code, "error": "empty kline"})
                else:
                    frames.append(frame)
            except Exception as exc:  # noqa: BLE001
                failed.append({"code": code, "error": f"{type(exc).__name__}: {exc}"})
            if done % 50 == 0 or done == len(extra):
                print(f"[coverage] kline {done}/{len(extra)}", flush=True)

    if frames:
        result = pd.concat(frames, ignore_index=True)
        result = result[
            [
                "date", "open", "close", "high", "low", "volume", "amount",
                "amplitude", "pct_chg", "change", "turnover", "code", "name",
            ]
        ]
        result.to_csv(DATA_DIR / "live_extra_klines.csv.gz", index=False, compression="gzip")
        covered_codes = sorted(result["code"].astype(str).unique())
        covered_names = {code: names.get(code, code) for code in covered_codes}
        extra_universe = pd.DataFrame(
            {"code": covered_codes, "name": [covered_names[c] for c in covered_codes]}
        )
        extra_universe.to_csv(DATA_DIR / "live_extra_universe.csv", index=False)
    else:
        covered_codes = []

    meta = {
        "fetched_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "base_codes": len(base_codes),
        "lhb_codes": len(lhb_codes),
        "union_codes": len(union),
        "extra_codes": len(extra),
        "covered_extra_codes": len(covered_codes),
        "failed": failed,
        "note": "Extra stocks use Tencent qfq OHLCV and approximate amount/turnover derived from volume and quote-implied float shares.",
    }
    (DATA_DIR / "live_coverage_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[coverage] covered extra={len(covered_codes)} failed={len(failed)}", flush=True)
    if failed:
        print("[coverage] sample failures:", failed[:10], flush=True)


if __name__ == "__main__":
    main()
