"""Download public A-share data from Eastmoney for the next-day up-probability study.

All endpoints are public quote/history APIs (no login, no proprietary data):
  - universe snapshot: push2.eastmoney.com/api/qt/clist/get
  - daily K-line:     push2his.eastmoney.com/api/qt/stock/kline/get
  - daily fund flow:  push2his.eastmoney.com/api/qt/stock/fflow/daykline/get

Usage:
    py -3.14 src/fetch_data.py                 # refresh history for the fixed existing universe
    py -3.14 src/fetch_data.py --skip-fundflow # faster, price/volume only
    py -3.14 src/fetch_data.py --reselect-universe  # rebuild the stock pool from a new snapshot

Outputs (under research/probability/data):
    universe.csv        selected stock pool (liquidity + size union)
    klines.csv.gz       daily OHLCV for the pool (forward adjusted, qfq)
    index_klines.csv    daily OHLCV for 000001/399001/399006/000852
    fundflow.csv.gz     daily main/large/small order net flow (Eastmoney definition)
    fetch_meta.json     download metadata (timestamps, row counts)
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Referer": "https://quote.eastmoney.com/",
    "Accept": "application/json,text/plain,*/*",
}

INDEXES = {
    "000001": ("1.000001", "上证指数"),
    "399001": ("0.399001", "深证成指"),
    "399006": ("0.399006", "创业板指"),
    "000852": ("1.000852", "中证1000"),
}

KLINE_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
KLINE_COLS = [
    "date", "open", "close", "high", "low", "volume", "amount",
    "amplitude", "pct_chg", "change", "turnover",
]


def secid(code: str) -> str:
    return ("1." if code.startswith(("6", "68", "9")) else "0.") + code


def _get_json(url: str, params: dict, retries: int = 3, timeout: int = 20) -> dict:
    last = None
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"request failed: {url} {params}: {last}")


def fetch_universe(n_amount: int, n_mcap: int, target: str = "002642") -> pd.DataFrame:
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1, "pz": 60000, "po": 1, "np": 1, "fltt": 2, "invt": 2,
        "fid": "f6",
        "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
        "fields": "f2,f3,f5,f6,f8,f12,f14,f20,f21,f100",
    }
    params["pz"] = 100
    js = _get_json(url, params)
    total = int((js.get("data") or {}).get("total") or 0)
    diff = list((js.get("data") or {}).get("diff") or [])
    pages = int(np.ceil(total / 100)) if total else 1

    def _page(pn: int) -> list:
        try:
            j = _get_json(url, dict(params, pn=pn), retries=2, timeout=12)
            return list((j.get("data") or {}).get("diff") or [])
        except Exception as exc:  # noqa: BLE001
            print(f"[universe] page {pn} failed: {str(exc)[:100]}", flush=True)
            return []

    if pages > 1:
        fetched = 0
        with ThreadPoolExecutor(max_workers=12) as ex:
            for part in ex.map(_page, range(2, pages + 1)):
                diff.extend(part)
                fetched += len(part)
                if fetched // 1000 != (fetched - len(part)) // 1000:
                    print(f"[universe] fetched {len(diff)}/{total}", flush=True)
    df = pd.DataFrame(diff)
    if df.empty:
        raise RuntimeError("empty universe snapshot")
    df = df.rename(columns={
        "f2": "price", "f3": "pct_chg", "f5": "volume", "f6": "amount",
        "f8": "turnover", "f12": "code", "f14": "name", "f20": "mcap",
        "f21": "float_mcap", "f100": "industry",
    })
    df["code"] = df["code"].astype(str).str.zfill(6)
    for col in ["price", "pct_chg", "volume", "amount", "turnover", "mcap", "float_mcap"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad = df["name"].astype(str).str.contains("ST|退", regex=True, na=True)
    fresh = df["name"].astype(str).str.match(r"^[NC]", na=False)
    base = df[~bad & ~fresh].copy()
    by_amount = base.sort_values("amount", ascending=False).head(n_amount)
    by_mcap = base.sort_values("mcap", ascending=False).head(n_mcap)
    selected = pd.concat([by_amount, by_mcap]).drop_duplicates("code")
    tgt = df[df["code"] == target]
    selected = pd.concat([selected, tgt]).drop_duplicates("code")
    selected = selected.sort_values("amount", ascending=False).reset_index(drop=True)
    selected["selection"] = "liquidity_or_size_union"
    selected.loc[selected["code"] == target, "selection"] = "target_forced_include"
    # rank columns used for disclosure only
    selected["amount_rank"] = selected["amount"].rank(ascending=False, method="min").astype("Int64")
    selected["mcap_rank"] = selected["mcap"].rank(ascending=False, method="min").astype("Int64")
    return selected


def fetch_kline(code: str, beg: str = "20230601") -> pd.DataFrame:
    is_index = len(code) == 6 and code in INDEXES
    sid = INDEXES[code][0] if is_index else secid(code)
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": sid, "klt": 101, "fqt": 1, "beg": beg, "end": "20500101",
        "fields1": "f1,f2,f3,f4,f5,f6", "fields2": KLINE_FIELDS2,
    }
    js = _get_json(url, params)
    data = js.get("data") or {}
    klines = data.get("klines") or []
    rows = [line.split(",") for line in klines]
    df = pd.DataFrame(rows, columns=KLINE_COLS)
    if df.empty:
        return df
    df["code"] = code
    df["name"] = data.get("name", code)
    for col in KLINE_COLS[1:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def fetch_fundflow(code: str) -> pd.DataFrame:
    url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
    params = {
        "secid": secid(code), "klt": 101, "lmt": 0,
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
    }
    js = _get_json(url, params)
    data = js.get("data") or {}
    klines = data.get("klines") or []
    rows = [line.split(",") for line in klines]
    cols = [
        "date", "main_net", "small_net", "medium_net", "large_net", "xlarge_net",
        "main_ratio", "small_ratio", "medium_ratio", "large_ratio", "xlarge_ratio",
        "close", "pct_chg", "f64", "f65",
    ]
    df = pd.DataFrame(rows, columns=cols)
    if df.empty:
        return df
    df["code"] = code
    for col in cols[1:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df[["code", "date", "main_net", "small_net", "medium_net", "large_net",
               "xlarge_net", "main_ratio", "small_ratio", "medium_ratio",
               "large_ratio", "xlarge_ratio"]]


def parallel_download(codes: list[str], fn, workers: int, label: str) -> tuple[pd.DataFrame, list]:
    frames, failed = [], []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, c): c for c in codes}
        done = 0
        for fut in as_completed(futs):
            c = futs[fut]
            done += 1
            try:
                frames.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                failed.append({"code": c, "error": str(exc)[:200]})
            if done % 100 == 0 or done == len(codes):
                print(f"[{label}] {done}/{len(codes)} elapsed={time.time()-t0:.1f}s failed={len(failed)}",
                      flush=True)
    df = pd.concat([f for f in frames if not f.empty], ignore_index=True) if frames else pd.DataFrame()
    return df, failed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-amount", type=int, default=420)
    ap.add_argument("--n-mcap", type=int, default=160)
    ap.add_argument("--beg", default="20230601")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--skip-fundflow", action="store_true")
    ap.add_argument("--skip-klines", action="store_true")
    ap.add_argument("--universe-file", default=None,
                    help="reuse an existing universe.csv instead of downloading a new snapshot")
    ap.add_argument("--reselect-universe", action="store_true",
                    help="force a new universe snapshot selection (otherwise data/universe.csv is reused if present)")
    args = ap.parse_args()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()

    existing = DATA_DIR / "universe.csv"
    if args.universe_file:
        universe = pd.read_csv(args.universe_file, dtype={"code": str})
        print(f"[universe] reused {len(universe)} codes from {args.universe_file}")
    elif existing.exists() and not args.reselect_universe:
        # Keep the stock pool fixed so feature definitions / market breadth stay
        # consistent with the trained model when refreshing data.
        universe = pd.read_csv(existing, dtype={"code": str})
        print(f"[universe] reused fixed pool of {len(universe)} codes from {existing} "
              f"(use --reselect-universe to rebuild it)")
    else:
        universe = fetch_universe(args.n_amount, args.n_mcap)
        universe.to_csv(DATA_DIR / "universe.csv", index=False, encoding="utf-8-sig")
        print(f"[universe] selected {len(universe)} stocks "
              f"(top {args.n_amount} by amount + top {args.n_mcap} by mcap + target)")

    codes = universe["code"].astype(str).str.zfill(6).tolist()
    meta = {"fetched_at": now.isoformat(), "timezone": str(now.tzinfo),
            "universe_size": len(codes), "beg": args.beg,
            "n_amount": args.n_amount, "n_mcap": args.n_mcap}

    if not args.skip_klines:
        kdf, kfail = parallel_download(codes, lambda c: fetch_kline(c, args.beg),
                                       args.workers, "kline")
        if kdf.empty or kdf["code"].nunique() < int(0.9 * len(codes)):
            raise RuntimeError(
                f"kline download too incomplete ({kdf['code'].nunique() if not kdf.empty else 0}/{len(codes)}); "
                "existing cache left untouched")
        kdf.to_csv(DATA_DIR / "klines.csv.gz", index=False, compression="gzip")
        print(f"[kline] rows={len(kdf)} stocks={kdf['code'].nunique()} failed={len(kfail)}")
        idf, ifail = parallel_download(list(INDEXES), fetch_kline, 4, "index")
        if idf.empty or idf["code"].nunique() < len(INDEXES):
            raise RuntimeError("index kline download incomplete; existing cache left untouched")
        idf["name"] = idf["code"].map({k: v[1] for k, v in INDEXES.items()})
        idf.to_csv(DATA_DIR / "index_klines.csv", index=False)
        print(f"[index] rows={len(idf)} failed={len(ifail)}")
        meta.update({"kline_rows": int(len(kdf)), "kline_failed": kfail,
                     "index_rows": int(len(idf)), "index_failed": ifail})
    else:
        print("[kline] skipped (using cache)")

    if not args.skip_fundflow:
        fdf, ffail = parallel_download(codes, fetch_fundflow, args.workers, "fundflow")
        if not fdf.empty and fdf["code"].nunique() >= int(0.5 * len(codes)):
            fdf.to_csv(DATA_DIR / "fundflow.csv.gz", index=False, compression="gzip")
            print(f"[fundflow] rows={len(fdf)} stocks={fdf['code'].nunique()} failed={len(ffail)}")
            meta.update({"fundflow_rows": int(len(fdf)), "fundflow_failed": ffail})
        else:
            print(f"[fundflow] too incomplete ({len(ffail)} failures); existing cache left untouched")

    with open(DATA_DIR / "fetch_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("[done] metadata written to", DATA_DIR / "fetch_meta.json")


if __name__ == "__main__":
    main()
