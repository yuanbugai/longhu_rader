"""Feature engineering for the next-day up-probability study.

Strict no-lookahead rules:
  * every feature of row (code, t) uses only data with date <= t;
  * label(t) = 1{close[t+1] > close[t]} and is only defined when t+1 is the
    immediately following market trading day and its close is a completed close;
  * rolling statistics are computed per stock in chronological order;
  * cross-sectional ranks use only stocks present on the same date;
  * market features use index/breadth data of date t only.

The same functions are used by the training pipeline and by run_predict.py.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

LIMIT_BOARDS = ("300", "301", "688", "689")
INDEX_FEATURE_CODES = {
    "sh": "000001", "sz": "399001", "cyb": "399006", "zz1000": "000852",
}

STOCK_FEATURES = [
    # price / volume
    "ret_1", "ret_3", "ret_5", "ret_10", "ret_20", "ret_60",
    "gap_open", "intraday_ret", "clv", "amplitude",
    "range_pos_20", "dist_high_20", "dist_low_20",
    "vol_ratio_5", "turnover_ratio_5", "amount_log", "turnover",
    "atr14_pct", "rv_5", "rv_20", "rv_ratio_5_20", "rsi_14",
    "ma5_dist", "ma10_dist", "ma20_dist", "ma60_dist",
    "ma5_slope_5", "ma20_slope_10",
    "macd_dif_pct", "macd_dea_pct", "macd_hist_pct", "boll_pos",
    "up_limit", "down_limit", "limit_up_streak", "limit_down_streak",
    "up_streak", "down_streak",
    # fund flow (Eastmoney order-size definition)
    "ff_main_ratio", "ff_xlarge_ratio", "ff_small_ratio",
    "ff_main_ratio_3", "ff_main_ratio_5",
    # cross-sectional ranks within the same-date universe
    "ret_1_rank", "ret_5_rank", "ret_20_rank", "turnover_rank",
    "amount_rank", "ff_main_ratio_rank",
]

MARKET_FEATURES = [
    "mkt_breadth_up", "mkt_median_ret", "mkt_up_limit_share",
    "mkt_down_limit_share", "mkt_amount_ratio_5", "mkt_rv_20",
    "sh_ret_1", "sh_ret_5", "sh_ret_20", "sh_ma20_dist", "sh_ma60_dist",
    "sh_rv_20", "sh_rsi_14",
    "sz_ret_1", "cyb_ret_1", "cyb_ret_5", "cyb_ret_20",
    "zz1000_ret_1", "zz1000_ret_5", "zz1000_ret_20",
]

MARKET_MODEL_FEATURES = [
    "mkt_breadth_up", "mkt_median_ret", "mkt_up_limit_share",
    "mkt_down_limit_share", "mkt_amount_ratio_5", "mkt_rv_20",
    "sh_ret_1", "sh_ret_3", "sh_ret_5", "sh_ret_10", "sh_ret_20",
    "sh_ma5_dist", "sh_ma20_dist", "sh_ma60_dist", "sh_rsi_14",
    "sh_rv_20", "sh_boll_pos",
    "sz_ret_1", "sz_ret_5", "cyb_ret_1", "cyb_ret_5", "cyb_ret_20",
    "zz1000_ret_1", "zz1000_ret_5", "zz1000_ret_20",
]

ALL_FEATURES = STOCK_FEATURES + MARKET_FEATURES


def market_now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="Asia/Shanghai")


def trading_calendar(index_klines: pd.DataFrame) -> list[str]:
    return sorted(index_klines.loc[index_klines["code"] == "000001", "date"].unique().tolist())


def completed_cutoff(calendar: list[str], now: pd.Timestamp | None = None) -> str:
    """Last session whose official close is available.

    The Eastmoney daily bar of the current session is intraday until the close.
    Before 15:05 Asia/Shanghai on a trading day, the current date is excluded.
    """
    now = now or market_now()
    today = now.strftime("%Y-%m-%d")
    hm = now.hour * 60 + now.minute
    if today in calendar and hm >= 15 * 60 + 5:
        return today
    prior = [d for d in calendar if d < today]
    if not prior:
        raise RuntimeError("calendar has no completed session")
    return prior[-1]


def latest_session(calendar: list[str], now: pd.Timestamp | None = None) -> str:
    """Latest trading date present in the data (may be today's intraday bar)."""
    now = now or market_now()
    today = now.strftime("%Y-%m-%d")
    prior = [d for d in calendar if d <= today]
    return prior[-1]


def _group_roll(df: pd.DataFrame, col: str, window: int, fn: str, shift: int = 0) -> pd.Series:
    def _f(s: pd.Series) -> pd.Series:
        x = s.shift(shift) if shift else s
        return getattr(x.rolling(window, min_periods=max(3, window // 2)), fn)()
    return df.groupby("code", sort=False)[col].transform(_f)


def _group_ewm(df: pd.DataFrame, col: str, span: int) -> pd.Series:
    return df.groupby("code", sort=False)[col].transform(lambda s: s.ewm(span=span, adjust=False).mean())


def _streak(flag: pd.Series, codes: pd.Series) -> pd.Series:
    out = np.zeros(len(flag), dtype=np.int32)
    prev_code, cur = None, 0
    vals = flag.to_numpy()
    code_vals = codes.to_numpy()
    for i in range(len(vals)):
        if code_vals[i] != prev_code:
            cur = 0
            prev_code = code_vals[i]
        cur = cur + 1 if bool(vals[i]) else 0
        out[i] = cur
    return pd.Series(out, index=flag.index)


def compute_stock_raw_features(klines: pd.DataFrame, names: dict[str, str]) -> pd.DataFrame:
    df = klines.copy()
    df["date"] = df["date"].astype(str)
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    df["name"] = df["code"].map(names).fillna(df.get("name", ""))
    g = df.groupby("code", sort=False)

    df["prev_close"] = g["close"].shift(1)
    df["ret_1"] = df["close"] / df["prev_close"] - 1.0
    for n in (3, 5, 10, 20, 60):
        df[f"ret_{n}"] = df["close"] / g["close"].shift(n) - 1.0
    df["gap_open"] = df["open"] / df["prev_close"] - 1.0
    df["intraday_ret"] = df["close"] / df["open"] - 1.0
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    df["clv"] = (df["close"] - df["low"]) / rng - 0.5
    df["amplitude"] = (df["high"] - df["low"]) / df["prev_close"]

    hi20 = _group_roll(df, "high", 20, "max")
    lo20 = _group_roll(df, "low", 20, "min")
    df["range_pos_20"] = (df["close"] - lo20) / (hi20 - lo20).replace(0, np.nan)
    df["dist_high_20"] = df["close"] / hi20 - 1.0
    df["dist_low_20"] = df["close"] / lo20 - 1.0

    vol_ma5 = _group_roll(df, "volume", 5, "mean", shift=1)
    df["vol_ratio_5"] = df["volume"] / vol_ma5.replace(0, np.nan)
    to_ma5 = _group_roll(df, "turnover", 5, "mean", shift=1)
    df["turnover_ratio_5"] = df["turnover"] / to_ma5.replace(0, np.nan)
    df["amount_log"] = np.log1p(df["amount"].clip(lower=0))

    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["prev_close"]).abs(),
        (df["low"] - df["prev_close"]).abs(),
    ], axis=1).max(axis=1)
    df["_tr"] = tr
    df["atr14_pct"] = _group_roll(df, "_tr", 14, "mean") / df["close"]
    df["rv_5"] = _group_roll(df, "ret_1", 5, "std")
    df["rv_20"] = _group_roll(df, "ret_1", 20, "std")
    df["rv_ratio_5_20"] = df["rv_5"] / df["rv_20"].replace(0, np.nan)

    # Wilder RSI(14)
    delta = g["close"].diff()
    up = delta.clip(lower=0)
    down = (-delta).clip(lower=0)
    df["_up"] = up
    df["_down"] = down
    avg_up = df.groupby("code", sort=False)["_up"].transform(
        lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    avg_down = df.groupby("code", sort=False)["_down"].transform(
        lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    rs = avg_up / avg_down.replace(0, np.nan)
    df["rsi_14"] = 100.0 - 100.0 / (1.0 + rs)

    for n in (5, 10, 20, 60):
        ma = _group_roll(df, "close", n, "mean")
        df[f"ma{n}_dist"] = df["close"] / ma - 1.0
        df[f"_ma{n}"] = ma
    df["ma5_slope_5"] = df["_ma5"] / df.groupby("code", sort=False)["_ma5"].shift(5) - 1.0
    df["ma20_slope_10"] = df["_ma20"] / df.groupby("code", sort=False)["_ma20"].shift(10) - 1.0

    ema12 = _group_ewm(df, "close", 12)
    ema26 = _group_ewm(df, "close", 26)
    df["_dif"] = ema12 - ema26
    df["_dea"] = df.groupby("code", sort=False)["_dif"].transform(
        lambda s: s.ewm(span=9, adjust=False).mean())
    df["macd_dif_pct"] = df["_dif"] / df["close"]
    df["macd_dea_pct"] = df["_dea"] / df["close"]
    df["macd_hist_pct"] = (df["_dif"] - df["_dea"]) / df["close"]

    std20 = _group_roll(df, "close", 20, "std")
    df["boll_pos"] = (df["close"] - df["_ma20"]) / (2.0 * std20.replace(0, np.nan))

    # price-limit flags: 20% boards, ST 5%, otherwise 10%; require close at limit side
    is_20 = df["code"].str.startswith(LIMIT_BOARDS)
    is_st = df["name"].astype(str).str.contains("ST", na=False)
    thr = np.where(is_20, 0.195, np.where(is_st, 0.0475, 0.095))
    pct = df["pct_chg"] / 100.0
    at_high = df["close"] >= df["high"] - 0.001
    at_low = df["close"] <= df["low"] + 0.001
    df["up_limit"] = ((pct >= thr) & at_high).astype(np.int8)
    df["down_limit"] = ((pct <= -thr) & at_low).astype(np.int8)
    df["limit_up_streak"] = _streak(df["up_limit"], df["code"])
    df["limit_down_streak"] = _streak(df["down_limit"], df["code"])
    df["up_streak"] = _streak(df["ret_1"] > 0, df["code"])
    df["down_streak"] = _streak(df["ret_1"] < 0, df["code"])

    keep = ["code", "date", "name", "open", "high", "low", "close", "volume",
            "amount", "turnover", "pct_chg", "ret_1", "up_limit", "down_limit"] + [
        c for c in STOCK_FEATURES if c not in ("up_limit", "down_limit") and c in df.columns]
    keep = list(dict.fromkeys(keep))
    return df[keep].copy()


def add_cross_sectional_ranks(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    rank_map = {
        "ret_1_rank": "ret_1", "ret_5_rank": "ret_5", "ret_20_rank": "ret_20",
        "turnover_rank": "turnover", "amount_rank": "amount",
        "ff_main_ratio_rank": "ff_main_ratio",
    }
    for new, src in rank_map.items():
        r = out[src].groupby(out["date"]).rank(pct=True)
        out[new] = np.asarray(r).reshape(-1)
    return out


def merge_fundflow(features: pd.DataFrame, fundflow: pd.DataFrame) -> pd.DataFrame:
    out = features.copy()
    if fundflow is None or fundflow.empty:
        for col in ("ff_main_ratio", "ff_xlarge_ratio", "ff_small_ratio",
                    "ff_main_ratio_3", "ff_main_ratio_5"):
            out[col] = np.nan
        return out
    ff = fundflow.copy()
    ff["date"] = ff["date"].astype(str)
    ff = ff.sort_values(["code", "date"])
    g = ff.groupby("code", sort=False)
    for n in (3, 5):
        ff[f"_main_sum_{n}"] = g["main_net"].transform(
            lambda s: s.rolling(n, min_periods=n).sum())
        ff[f"_amount_proxy_{n}"] = g["main_net"].transform(
            lambda s: s.rolling(n, min_periods=n).sum())  # placeholder, replaced below
    # use stock amount for ratio scaling (merge happens in build_features)
    keep = ["code", "date", "main_ratio", "xlarge_ratio", "small_ratio",
            "_main_sum_3", "_main_sum_5"]
    out = out.merge(ff[keep], on=["code", "date"], how="left")
    out = out.rename(columns={"main_ratio": "ff_main_ratio",
                              "xlarge_ratio": "ff_xlarge_ratio",
                              "small_ratio": "ff_small_ratio"})
    # 3/5-day cumulative main net ratio: sum(main_net)/sum(amount), amount = turnover-free RMB amount
    # compute sum(amount) over same windows from the price table
    out = out.sort_values(["code", "date"]).reset_index(drop=True)
    g2 = out.groupby("code", sort=False)
    for n in (3, 5):
        amt_sum = g2["amount"].transform(lambda s: s.rolling(n, min_periods=n).sum())
        out[f"ff_main_ratio_{n}"] = out[f"_main_sum_{n}"] / amt_sum.replace(0, np.nan)
    out = out.drop(columns=["_main_sum_3", "_main_sum_5"])
    return out


def compute_index_features(index_klines: pd.DataFrame) -> pd.DataFrame:
    df = index_klines.copy()
    df["date"] = df["date"].astype(str)
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["ret_1"] = df["close"] / g["close"].shift(1) - 1.0
    for n in (3, 5, 10, 20):
        df[f"ret_{n}"] = df["close"] / g["close"].shift(n) - 1.0
    for n in (5, 20, 60):
        ma = _group_roll(df, "close", n, "mean")
        df[f"ma{n}_dist"] = df["close"] / ma - 1.0
        df[f"_ma{n}"] = ma
    df["rv_20"] = _group_roll(df, "ret_1", 20, "std")
    df["rsi_14"] = _rsi(df)
    std20 = _group_roll(df, "close", 20, "std")
    df["boll_pos"] = (df["close"] - df["_ma20"]) / (2.0 * std20.replace(0, np.nan))
    return df


def _rsi(df: pd.DataFrame) -> pd.Series:
    delta = df.groupby("code", sort=False)["close"].diff()
    up = delta.clip(lower=0)
    down = (-delta).clip(lower=0)
    df["_u"] = up
    df["_d"] = down
    au = df.groupby("code", sort=False)["_u"].transform(
        lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    ad = df.groupby("code", sort=False)["_d"].transform(
        lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    rs = au / ad.replace(0, np.nan)
    return 100.0 - 100.0 / (1.0 + rs)


def compute_market_features(features: pd.DataFrame, index_klines: pd.DataFrame) -> pd.DataFrame:
    idx = compute_index_features(index_klines)
    # index rows -> columns sh_*, sz_*, ...
    frames = []
    for key, code in INDEX_FEATURE_CODES.items():
        part = idx[idx["code"] == code].copy()
        if part.empty:
            continue
        cols = {"ret_1", "ret_3", "ret_5", "ret_10", "ret_20", "ma5_dist", "ma20_dist",
                "ma60_dist", "rv_20", "rsi_14", "boll_pos"}
        part = part[["date"] + sorted(cols)].rename(
            columns={c: f"{key}_{c}" for c in sorted(cols)})
        frames.append(part)
    mkt = frames[0]
    for f in frames[1:]:
        mkt = mkt.merge(f, on="date", how="outer")

    # breadth from the sampled universe (same-date only)
    day = features.groupby("date").agg(
        mkt_breadth_up=("ret_1", lambda s: float((s > 0).mean())),
        mkt_median_ret=("ret_1", "median"),
        mkt_up_limit_share=("up_limit", "mean"),
        mkt_down_limit_share=("down_limit", "mean"),
        mkt_amount=("amount", "sum"),
        mkt_rv_20=("ret_1", "std"),
    ).reset_index().sort_values("date")
    day["mkt_amount_ratio_5"] = day["mkt_amount"] / day["mkt_amount"].shift(1).rolling(5).mean()
    day = day.drop(columns=["mkt_amount"])
    mkt = mkt.merge(day, on="date", how="left")
    wanted = ["date"] + MARKET_FEATURES + [f"sh_{c}" for c in ("ret_3", "ret_10", "ma5_dist", "boll_pos")] + [
        f"sz_{c}" for c in ("ret_5",)] + [f"cyb_{c}" for c in ("ret_20",)]
    # de-duplicate and keep a superset for the market-only model
    seen, cols = set(), []
    for c in wanted:
        if c in mkt.columns and c not in seen:
            seen.add(c)
            cols.append(c)
    return mkt[cols].copy()


def build_feature_table(
    klines: pd.DataFrame,
    index_klines: pd.DataFrame,
    fundflow: pd.DataFrame | None,
    universe: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Returns (stock features merged with market features, market features, index features)."""
    names = {}
    if universe is not None and not universe.empty:
        names = dict(zip(universe["code"].astype(str).str.zfill(6), universe["name"].astype(str)))
    stock = compute_stock_raw_features(klines, names)
    stock = merge_fundflow(stock, fundflow)
    stock = add_cross_sectional_ranks(stock)
    mkt = compute_market_features(stock, index_klines)
    merged = stock.merge(mkt, on="date", how="left")
    return merged, mkt, compute_index_features(index_klines)


def build_labeled_dataset(
    merged: pd.DataFrame,
    calendar: list[str],
    cutoff: str,
) -> pd.DataFrame:
    """Add forward labels; only rows whose t and t+1 are both completed sessions."""
    df = merged.copy()
    df["date"] = df["date"].astype(str)
    cal = sorted(calendar)
    nxt = {d: cal[i + 1] for i, d in enumerate(cal[:-1])}
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["next_date"] = g["date"].shift(-1)
    df["next_close"] = g["close"].shift(-1)
    df["cal_next"] = df["date"].map(nxt)
    aligned = (df["next_date"] == df["cal_next"]) & (df["next_date"].notna()) & (df["next_date"] <= cutoff)
    df["label_up"] = np.where(aligned, (df["next_close"] > df["close"]).astype(float), np.nan)
    df["label_date"] = np.where(aligned, df["next_date"], None)
    df = df[(df["date"] <= cutoff)].copy()
    return df


def latest_feature_rows(merged: pd.DataFrame, date: str) -> pd.DataFrame:
    return merged[merged["date"].astype(str) == date].copy()
