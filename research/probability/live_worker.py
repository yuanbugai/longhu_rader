#!/usr/bin/env python
"""Real-time next-day up-probability worker for the research model.

It loads the cached 100-stock research universe, updates every stock's latest
daily bar and the four index bars from Tencent's public quote endpoint, rebuilds
the feature table, runs the trained stock/market models, and writes
``<workspace>/data/live_probability.json``.

This is a deliberately small live service. It does not retrain the model and it
does not use the research fund-flow history (which the final model never used).
It requires the Python 3.14 research environment (pandas/numpy/lightgbm/sklearn).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import traceback
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent.parent
sys.path.insert(0, str(ROOT / "src"))

import run_predict as rp  # noqa: E402
from features import build_feature_table  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
INDEX_PREFIX = {"000001": "sh", "399001": "sz", "399006": "sz", "000852": "sh"}
INDEX_CODES = list(INDEX_PREFIX)
DATA_DIR = ROOT / "data"
LIVE_DIR = ROOT / "live_state"
OUT_PATH = WORKSPACE / "data" / "live_probability.json"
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


def _num(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def fetch_quotes(symbols: list[str], batch_size: int = 50) -> dict[str, dict]:
    """Fetch Tencent batch quotes and return them keyed by full symbol."""
    result: dict[str, dict] = {}
    for start in range(0, len(symbols), batch_size):
        chunk = symbols[start : start + batch_size]
        url = "https://qt.gtimg.cn/q=" + ",".join(chunk)
        request = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read()
        text = raw.decode("gb18030", errors="replace")
        for line in text.splitlines():
            match = re.match(r'v_([a-z]{2}\d{6})="(.*)";?$', line.strip())
            if not match:
                continue
            symbol, payload = match.groups()
            fields = payload.split("~")
            if len(fields) < 46:
                continue
            stamp = fields[30].strip()
            quote_date = ""
            if re.fullmatch(r"\d{14}", stamp):
                quote_date = f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}"
            price = _num(fields[3])
            open_price = _num(fields[5])
            high_price = _num(fields[33])
            low_price = _num(fields[34])
            if (
                not quote_date
                or price is None
                or price <= 0
                or open_price is None
                or high_price is None
                or low_price is None
                or open_price <= 0
                or high_price <= 0
                or low_price <= 0
            ):
                continue
            amount = _num(fields[37])
            result[symbol] = {
                "date": quote_date,
                "open": open_price,
                "close": price,
                "high": high_price,
                "low": low_price,
                "volume": _num(fields[6]),
                "amount": amount * 10000.0 if amount is not None else None,
                "amplitude": _num(fields[43]),
                "pct_chg": _num(fields[32]),
                "change": _num(fields[31]),
                "turnover": _num(fields[38]),
                "name": fields[1].strip(),
            }
    return result


def apply_quote(
    frame: pd.DataFrame, code: str, quote: dict | None
) -> pd.DataFrame:
    if not quote:
        return frame
    rows = frame.index[frame["code"] == code]
    if len(rows) == 0:
        return frame
    last_index = rows[-1]
    last_date = str(frame.at[last_index, "date"])
    quote_date = str(quote.get("date") or "")
    if not quote_date or quote_date < last_date:
        return frame
    fields = ("open", "close", "high", "low", "volume", "amount", "amplitude", "pct_chg", "change", "turnover")
    if quote_date > last_date:
        new_row = frame.loc[last_index].copy()
        new_row["date"] = quote_date
        for field in fields:
            value = quote.get(field)
            if value is not None:
                new_row[field] = value
        frame = pd.concat([frame, new_row.to_frame().T], ignore_index=True)
    else:
        for field in fields:
            value = quote.get(field)
            if value is not None:
                frame.at[last_index, field] = value
    return frame


def _read_base(name: str, *, gzip: bool = False) -> pd.DataFrame:
    path = DATA_DIR / name
    return pd.read_csv(path, dtype={"code": str})


def load_state():
    base_klines = _read_base("klines.csv.gz")
    base_index = _read_base("index_klines.csv")
    universe = _read_base("universe.csv")
    research_codes = {str(code) for code in universe["code"]}
    extra_klines_path = DATA_DIR / "live_extra_klines.csv.gz"
    extra_universe_path = DATA_DIR / "live_extra_universe.csv"
    klines = base_klines
    if extra_klines_path.exists() and extra_universe_path.exists():
        try:
            extra_klines = pd.read_csv(extra_klines_path, dtype={"code": str})
            extra_universe = pd.read_csv(extra_universe_path, dtype={"code": str})
            extra_universe = extra_universe[~extra_universe["code"].isin(research_codes)]
            extra_klines = extra_klines[~extra_klines["code"].isin(research_codes)]
            if not extra_klines.empty:
                universe = pd.concat(
                    [universe, extra_universe[["code", "name"]]], ignore_index=True, sort=False
                )
                klines = pd.concat([base_klines, extra_klines], ignore_index=True, sort=False)
        except Exception as exc:  # noqa: BLE001
            print(f"[worker] extra coverage data unavailable: {exc}", flush=True)
    live_klines = LIVE_DIR / "klines_live.csv.gz"
    live_index = LIVE_DIR / "index_klines_live.csv"
    index_klines = base_index
    if live_klines.exists() and live_index.exists():
        try:
            candidate_klines = pd.read_csv(live_klines, dtype={"code": str})
            candidate_index = pd.read_csv(live_index, dtype={"code": str})
            desired_codes = {str(code) for code in universe["code"]}
            candidate_codes = {str(code) for code in candidate_klines["code"].unique()}
            if (
                candidate_klines["date"].max() >= base_klines["date"].max()
                and desired_codes.issubset(candidate_codes)
            ):
                klines = candidate_klines
                index_klines = candidate_index
        except Exception:  # noqa: BLE001
            pass
    ff_path = DATA_DIR / "fundflow.csv.gz"
    fundflow = pd.read_csv(ff_path, dtype={"code": str}) if ff_path.exists() else None
    meta_path = DATA_DIR / "fetch_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return klines, index_klines, universe, fundflow, meta, research_codes


def save_state(klines: pd.DataFrame, index_klines: pd.DataFrame) -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    temp_k = LIVE_DIR / "klines_live.csv.gz.tmp"
    temp_i = LIVE_DIR / "index_klines_live.csv.tmp"
    klines.to_csv(temp_k, index=False, compression="gzip")
    index_klines.to_csv(temp_i, index=False)
    temp_k.replace(LIVE_DIR / "klines_live.csv.gz")
    temp_i.replace(LIVE_DIR / "index_klines_live.csv")


def _reference_metadata() -> dict:
    path = ROOT / "predictions.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    target = data.get("target_stock") or {}
    market = data.get("market") or {}
    training = (data.get("training") or {}).get("metrics") or {}
    return {
        "target_ci_reference": target.get("ci_95"),
        "target_ci_method": target.get("ci_95_method"),
        "market_ci_reference": market.get("ci_95"),
        "validation": {
            "stock_chosen": (training.get("stock_test") or {}).get("chosen"),
            "stock_constant": (training.get("stock_test") or {}).get("constant_train_base_rate"),
            "market_test": (training.get("market_test") or {}).get("logistic_calibrated"),
        },
        "reference_generated_at": data.get("as_of"),
    }


def _result_payload(
    *,
    model: dict,
    merged: pd.DataFrame,
    mkt: pd.DataFrame,
    latest: str,
    now: pd.Timestamp,
    reference: dict,
    universe_size: int,
    universe_codes: list[str],
    research_codes: set[str],
) -> dict:
    stock_model = model["stock_model"]
    features = model["features"]
    latest_rows = merged[merged["date"] == latest].copy()
    latest_rows = latest_rows[latest_rows["code"].isin(universe_codes)]
    # The universe list is stored separately by the caller; fall back to all
    # latest rows if no explicit universe is present.
    if latest_rows.empty:
        return {}
    X = latest_rows[features]
    p_lr_raw, p_lgb_raw = rp.raw_stock_predict(model, _BOOSTER, X)
    p_lr, p_lgb, p_ensemble = rp.calibrated(p_lr_raw, p_lgb_raw, stock_model)
    stocks: dict[str, dict] = {}
    for i, row in latest_rows.reset_index(drop=True).iterrows():
        code = str(row["code"])
        raw_lr, raw_lgb = float(p_lr[i]), float(p_lgb[i])
        up = float(p_ensemble[i])
        stocks[code] = {
            "code": code,
            "name": str(row.get("name") or code),
            "up_prob": up,
            "down_prob": 1.0 - up,
            "p_logistic": raw_lr,
            "p_lightgbm": raw_lgb,
            "model_spread": [min(raw_lr, raw_lgb), max(raw_lr, raw_lgb)],
            "feature_date": latest,
            "target_date": rp.next_business_day(latest),
            "research_member": code in research_codes,
        }

    market_payload: dict = {"index": "上证指数", "index_code": "000001"}
    mm = model["market_model"]
    mkt_latest = mkt[mkt["date"] == latest]
    if not mkt_latest.empty:
        raw_market = float(
            rp.predict_logistic(mm["logistic"], mkt_latest[mm["features"]])[0]
        )
        calibrated_market = float(
            rp.apply_calibrator(mm["calibration"], np.array([raw_market]))[0]
        )
        market_payload.update(
            {
                "up_prob": calibrated_market,
                "down_prob": 1.0 - calibrated_market,
                "raw_prob": raw_market,
                "feature_date": latest,
                "target_date": rp.next_business_day(latest),
            }
        )

    target = stocks.get("002642")
    if target and reference.get("target_ci_reference"):
        target["ci_95_reference"] = reference["target_ci_reference"]
        target["ci_reference_note"] = reference.get("target_ci_method")
        target["ci_reference_at"] = reference.get("reference_generated_at")
    if market_payload.get("up_prob") is not None and reference.get("market_ci_reference"):
        market_payload["ci_95_reference"] = reference["market_ci_reference"]
        market_payload["ci_reference_at"] = reference.get("reference_generated_at")

    provisional = bool(
        str(now.date()) == latest and now.hour * 60 + now.minute < 15 * 60 + 5
    )
    return {
        "worker": "live-probability",
        "model_version": model.get("model_version"),
        "generated_at": now.isoformat(timespec="seconds"),
        "feature_date": latest,
        "target_date": rp.next_business_day(latest),
        "is_intraday_provisional": provisional,
        "universe_size": universe_size,
        "coverage_count": len(stocks),
        "missing_latest": sorted(set(universe_codes) - set(stocks)),
        "stocks": stocks,
        "market": market_payload,
        "validation": reference.get("validation") or {},
        "source": (
            "公开日线特征缓存 + 腾讯实时行情（股票池与指数最新价/量/额/换手）；"
            "模型不重训；扩展股票为模型外推，不构成投资建议"
        ),
        "notes": [
            "样本外没有可靠方向优势，概率只作研究性参考。",
            "模型训练与验证使用100只研究股票；研究池以外的股票为扩展覆盖，未经该股票池专项验证。",
            "停牌或暂无最新交易日行情的股票不生成概率。",
        ],
    }


_BOOSTER = None
_LOCK_HANDLE = None


def acquire_instance_lock():
    """Process-level lock so an auto-start and a manual worker don't duplicate."""
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = LIVE_DIR / "worker.lock"
    try:
        handle = open(lock_path, "a+b")
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"lock\n")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError:
        return None


def main() -> None:
    global _BOOSTER, _LOCK_HANDLE
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=float, default=15.0, help="seconds between updates")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--out", default=str(OUT_PATH))
    args = parser.parse_args()

    _LOCK_HANDLE = acquire_instance_lock()
    if _LOCK_HANDLE is None:
        print("[worker] another live worker is already running; exiting.", flush=True)
        return

    model = json.loads((ROOT / "artifacts" / "model.json").read_text(encoding="utf-8"))
    _BOOSTER = lgb.Booster(model_file=str(ROOT / "artifacts" / "lgbm_stock.txt"))
    klines, index_klines, universe, fundflow, meta, research_codes = load_state()
    universe_codes = sorted({str(code) for code in universe["code"].tolist()})
    # Explicitly include the research target if it somehow dropped out.
    if "002642" not in universe_codes:
        universe_codes.append("002642")
    stock_symbols = {code: stock_symbol(code) for code in universe_codes}
    index_symbols = {code: prefix + code for code, prefix in INDEX_PREFIX.items()}
    reference = _reference_metadata()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    last_save = 0.0
    print(f"[worker] start universe={len(universe_codes)} out={out_path}", flush=True)
    try:
        while True:
            t0 = time.time()
            try:
                symbols = list(dict.fromkeys([*stock_symbols.values(), *index_symbols.values()]))
                quotes = fetch_quotes(symbols)
                for code, symbol in stock_symbols.items():
                    klines = apply_quote(klines, code, quotes.get(symbol))
                for code, symbol in index_symbols.items():
                    index_klines = apply_quote(index_klines, code, quotes.get(symbol))
                merged, mkt, _idx_feat = build_feature_table(
                    klines, index_klines, fundflow, universe
                )
                if merged.empty:
                    raise RuntimeError("feature table is empty")
                latest = str(merged["date"].max())
                now = pd.Timestamp.now(tz="Asia/Shanghai")
                payload = _result_payload(
                    model=model,
                    merged=merged,
                    mkt=mkt,
                    latest=latest,
                    now=now,
                    reference=reference,
                    universe_size=len(universe_codes),
                    universe_codes=universe_codes,
                    research_codes=research_codes,
                )
                if not payload or not payload.get("stocks"):
                    raise RuntimeError("no live stock predictions produced")
                tmp = out_path.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
                tmp.replace(out_path)
                if args.once or time.time() - last_save >= 60:
                    save_state(klines, index_klines)
                    last_save = time.time()
                target = payload["stocks"].get("002642", {})
                print(
                    f"[worker] {now.strftime('%H:%M:%S')} stocks={payload['coverage_count']} "
                    f"002642 up={target.get('up_prob', float('nan')):.4f} "
                    f"feature_date={latest} took={time.time() - t0:.2f}s",
                    flush=True,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[worker] error {type(exc).__name__}: {exc}", flush=True)
                traceback.print_exc()
            if args.once:
                break
            time.sleep(max(1.0, args.interval))
    except KeyboardInterrupt:
        print("[worker] stopping", flush=True)
    finally:
        try:
            save_state(klines, index_klines)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    main()
