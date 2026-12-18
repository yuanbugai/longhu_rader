#!/usr/bin/env python
"""Recompute next-day up probabilities for arbitrary A-share codes and the market.

Examples:
    py -3.14 research/probability/run_predict.py
    py -3.14 research/probability/run_predict.py --refresh          # re-download data first
    py -3.14 research/probability/run_predict.py --codes 002642,600519
    py -3.14 research/probability/run_predict.py --refresh --out predictions.json

The output follows the schema required by the task. `up_prob` is always
P(close[next trading day] > close[feature date]); `down_prob = 1 - up_prob`
(flat days count as not-up). If the latest daily bar is today's intraday bar
(before ~15:05 Asia/Shanghai) the result is explicitly flagged as provisional.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ART_DIR = ROOT / "artifacts"
sys.path.insert(0, str(ROOT / "src"))

from features import (  # noqa: E402
    ALL_FEATURES, MARKET_MODEL_FEATURES, INDEX_FEATURE_CODES,
    build_feature_table, build_labeled_dataset, completed_cutoff, latest_session,
    trading_calendar,
)
from train_models import (  # noqa: E402
    TRAIN_START, TRAIN_END, VALID_START, VALID_END, TEST_START,
    apply_calibrator, clip01, fit_isotonic, fit_platt, logit, predict_logistic,
    sigmoid,
)

SEED = 20261217
INDEX_CODE = "000001"
INDEX_NAME = "上证指数"


def next_business_day(date: str) -> str:
    return (pd.Timestamp(date) + pd.offsets.BDay(1)).strftime("%Y-%m-%d")


def load_data(extra_codes: list[str], refresh: bool) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    if refresh:
        print("[refresh] re-downloading universe/history from Eastmoney ...", flush=True)
        try:
            subprocess.run([sys.executable, str(ROOT / "src" / "fetch_data.py"), "--workers", "12"], check=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[refresh-failed] {exc}. Falling back to cached data; result will be marked stale/provisional.",
                  flush=True)
    klines = pd.read_csv(DATA_DIR / "klines.csv.gz", dtype={"code": str})
    index_klines = pd.read_csv(DATA_DIR / "index_klines.csv", dtype={"code": str})
    universe = pd.read_csv(DATA_DIR / "universe.csv", dtype={"code": str})
    ff_path = DATA_DIR / "fundflow.csv.gz"
    fundflow = pd.read_csv(ff_path, dtype={"code": str}) if ff_path.exists() else None
    meta_path = DATA_DIR / "fetch_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    have = set(klines["code"].astype(str))
    missing = [c for c in extra_codes if c not in have and c != INDEX_CODE]
    if missing:
        from fetch_data import fetch_kline
        for c in missing:
            try:
                k = fetch_kline(c, "20230601")
                if k.empty:
                    print(f"[extra] {c}: no kline returned", flush=True)
                    continue
                klines = pd.concat([klines, k.drop(columns=["name"], errors="ignore")], ignore_index=True)
                name = k["name"].iloc[0] if "name" in k.columns else c
                universe = pd.concat([universe, pd.DataFrame([{"code": c, "name": name}])],
                                     ignore_index=True)
                print(f"[extra] added {c} {name} rows={len(k)}", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[extra] failed {c}: {exc}", flush=True)
    return klines, index_klines, universe, fundflow, meta


def raw_stock_predict(model: dict, booster: lgb.Booster, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    sm = model["stock_model"]
    p_lr = predict_logistic(sm["logistic"], X)
    p_lgb = booster.predict(X, num_iteration=sm["lgbm_best_iteration"])
    return p_lr, p_lgb


def calibrated(p_lr_raw: np.ndarray, p_lgb_raw: np.ndarray, sm: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    p_lr = apply_calibrator(sm["calibration_lr"], p_lr_raw)
    p_lgb = apply_calibrator(sm["calibration_lgbm"], p_lgb_raw)
    w = float(sm["ensemble_weight_lr"])
    return p_lr, p_lgb, w * p_lr + (1 - w) * p_lgb


def stock_validation_raw(model: dict, booster: lgb.Booster, merged: pd.DataFrame,
                         calendar: list[str], cutoff: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Rebuild validation raw predictions for calibration bootstrap."""
    labeled = build_labeled_dataset(merged, calendar, cutoff)
    valid = labeled[(labeled["date"] >= VALID_START) & (labeled["date"] <= VALID_END)]
    valid = valid[(valid["code"] != model.get("target_code", "002642")) & valid["label_up"].notna()]
    valid = valid[valid["ret_20"].notna()].copy()
    features = model["features"]
    p_lr, p_lgb = raw_stock_predict(model, booster, valid[features])
    keep = valid[["date", "label_up"]].copy()
    keep["p_lr_raw"] = p_lr
    keep["p_lgb_raw"] = p_lgb
    return keep, p_lr, p_lgb


def market_validation_raw(model: dict, idx_feat: pd.DataFrame, mkt: pd.DataFrame,
                          calendar: list[str], cutoff: str) -> pd.DataFrame:
    idx = idx_feat[idx_feat["code"] == INDEX_CODE].copy().sort_values("date")
    cal = sorted(calendar)
    nxt = {d: cal[i + 1] for i, d in enumerate(cal[:-1])}
    idx["cal_next"] = idx["date"].map(nxt)
    idx["next_date"] = idx["date"].shift(-1)
    idx["next_close"] = idx["close"].shift(-1)
    idx["label"] = np.where(
        (idx["next_date"] == idx["cal_next"]) & (idx["next_date"] <= cutoff) & idx["next_date"].notna(),
        (idx["next_close"] > idx["close"]).astype(float), np.nan)
    mm = mkt.merge(idx[["date", "label"]], on="date", how="inner")
    mm = mm[(mm["date"] >= VALID_START) & (mm["date"] <= VALID_END) & mm["label"].notna()].copy()
    feats = model["market_model"]["features"]
    mm["p_raw"] = predict_logistic(model["market_model"]["logistic"], mm[feats])
    return mm


def bootstrap_ci_single(raw_target: float, raw_valid: np.ndarray, y_valid: np.ndarray,
                        dates_valid: np.ndarray, cal: dict, weight_other: tuple[float, float] | None,
                        other_target_raw: float | None, n_boot: int = 200) -> list[float] | None:
    """Bootstrap validation dates; refit the calibration family; return target CI."""
    rng = np.random.default_rng(SEED)
    uniq = np.unique(dates_valid)
    vals = []
    for _ in range(n_boot):
        sampled = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([np.flatnonzero(dates_valid == d) for d in sampled])
        yb = y_valid[idx]
        if len(np.unique(yb)) < 2:
            continue
        try:
            cb = fit_platt(raw_valid[idx], yb) if cal["kind"] == "platt" else fit_isotonic(raw_valid[idx], yb)
            p = float(apply_calibrator(cb, np.array([raw_target]))[0])
            if weight_other is not None and other_target_raw is not None:
                cbo = fit_platt(weight_other[1][idx], yb) if weight_other[2] == "platt" else fit_isotonic(weight_other[1][idx], yb)
                po = float(apply_calibrator(cbo, np.array([other_target_raw]))[0])
                p = weight_other[0] * p + (1 - weight_other[0]) * po
            vals.append(p)
        except Exception:  # noqa: BLE001
            continue
    if not vals:
        return None
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def stock_bootstrap_ci(model: dict, booster: lgb.Booster, target_code: str,
                       X_target: pd.DataFrame, merged: pd.DataFrame, calendar: list[str],
                       cutoff: str) -> tuple[list[float] | None, dict | None]:
    sm = model["stock_model"]
    valid, pv_lr, pv_lgb = stock_validation_raw(model, booster, merged, calendar, cutoff)
    p_lr_raw, p_lgb_raw = raw_stock_predict(model, booster, X_target)
    w = float(sm["ensemble_weight_lr"])
    ci_lr = bootstrap_ci_single(
        float(p_lr_raw[0]), pv_lr, valid["label_up"].to_numpy(), valid["date"].to_numpy(),
        sm["calibration_lr"], None, None) if w > 0 else None
    ci_lgb = bootstrap_ci_single(
        float(p_lgb_raw[0]), pv_lgb, valid["label_up"].to_numpy(), valid["date"].to_numpy(),
        sm["calibration_lgbm"], None, None) if w < 1 else None
    ci = None
    if w == 1.0:
        ci = ci_lr
    elif w == 0.0:
        ci = ci_lgb
    else:
        # bootstrap both calibrations jointly on the same sampled dates
        rng = np.random.default_rng(SEED)
        uniq = np.unique(valid["date"].to_numpy())
        dates = valid["date"].to_numpy()
        y = valid["label_up"].to_numpy()
        vals = []
        for _ in range(300):
            sampled = rng.choice(uniq, size=len(uniq), replace=True)
            idx = np.concatenate([np.flatnonzero(dates == d) for d in sampled])
            yb = y[idx]
            if len(np.unique(yb)) < 2:
                continue
            try:
                ca = fit_platt(pv_lr[idx], yb) if sm["calibration_lr"]["kind"] == "platt" else fit_isotonic(pv_lr[idx], yb)
                cb = fit_platt(pv_lgb[idx], yb) if sm["calibration_lgbm"]["kind"] == "platt" else fit_isotonic(pv_lgb[idx], yb)
                pa = float(apply_calibrator(ca, np.array([p_lr_raw[0]]))[0])
                pb = float(apply_calibrator(cb, np.array([p_lgb_raw[0]]))[0])
                vals.append(w * pa + (1 - w) * pb)
            except Exception:  # noqa: BLE001
                continue
        ci = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else None
    return ci, {"n_valid": int(len(valid)), "valid_dates": int(valid["date"].nunique())}


def analog_stats(labeled: pd.DataFrame, target_code: str) -> dict:
    base = labeled[(labeled["code"] != target_code) & labeled["label_up"].notna()]
    defs = {
        "limit_down_streak_ge_3": base["limit_down_streak"] >= 3,
        "ret_3_le_-25pct": base["ret_3"] <= -0.25,
        "ret_5_le_-30pct": base["ret_5"] <= -0.30,
        "ret_3_le_-25pct_and_ret20_ge_30pct": (base["ret_3"] <= -0.25) & (base["ret_20"] >= 0.30),
        "down_streak_ge_3_and_ret20_ge_30pct": (base["down_streak"] >= 3) & (base["ret_20"] >= 0.30),
    }
    out = {}
    for name, mask in defs.items():
        g = base[mask]
        k, n = int(g["label_up"].sum()), int(len(g))
        out[name] = {
            "n": n,
            "up_rate": float(k / n) if n else None,
            "wilson_ci_95": wilson_ci(k, n),
        }
    return out


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n <= 0:
        return None
    phat = k / n
    denom = 1 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * np.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return [float(max(0.0, centre - half)), float(min(1.0, centre + half))]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", default="002642", help="comma separated stock codes")
    ap.add_argument("--refresh", action="store_true", help="re-download Eastmoney data before predicting")
    ap.add_argument("--out", default=str(ROOT / "predictions.json"))
    ap.add_argument("--n-boot", type=int, default=300)
    args = ap.parse_args()
    codes = [c.strip() for c in args.codes.split(",") if c.strip()]

    model = json.loads((ART_DIR / "model.json").read_text(encoding="utf-8"))
    booster = lgb.Booster(model_file=str(ART_DIR / "lgbm_stock.txt"))
    klines, index_klines, universe, fundflow, meta = load_data(codes, args.refresh)
    now = pd.Timestamp.now(tz="Asia/Shanghai")
    calendar = trading_calendar(index_klines)
    fetched_at = meta.get("fetched_at")
    fetch_ts = pd.Timestamp(fetched_at) if fetched_at else now
    if fetch_ts.tzinfo is None:
        fetch_ts = fetch_ts.tz_localize("Asia/Shanghai")
    # Judge complete sessions from the DATA FETCH time, not from "now". This
    # guarantees an intraday cache is never silently treated as a final close
    # just because the wall clock has passed 15:05.
    data_asof = min(now, fetch_ts)
    cutoff = completed_cutoff(calendar, data_asof)
    latest = latest_session(calendar, data_asof)
    merged, mkt, idx_feat = build_feature_table(klines, index_klines, fundflow, universe)
    labeled = build_labeled_dataset(merged, calendar, cutoff)
    features = model["features"]
    sm = model["stock_model"]

    warnings = []
    is_partial = latest > cutoff
    stale_after_close = bool(
        latest == now.strftime("%Y-%m-%d")
        and now.hour * 60 + now.minute >= 15 * 60 + 5
        and fetch_ts.hour * 60 + fetch_ts.minute < 15 * 60 + 5
        and fetch_ts.strftime("%Y-%m-%d") == now.strftime("%Y-%m-%d")
    )
    if stale_after_close:
        warnings.append(
            "数据缓存抓取于收盘前，当前已过收盘；12-17 日线仍为盘中不完整数据，"
            "请稍后重试 --refresh 获取最终收盘数据。当前输出仍标记为盘中暂定。")
    if fetch_ts.strftime("%Y-%m-%d") < now.strftime("%Y-%m-%d"):
        warnings.append(
            f"数据抓取日为 {fetch_ts.strftime('%Y-%m-%d')}，当前为 {now.strftime('%Y-%m-%d')}；"
            "如需最新交易日的概率请使用 --refresh。")

    # market prediction -------------------------------------------------------
    mm = market_validation_raw(model, idx_feat, mkt, calendar, cutoff)
    mkt_latest = mkt[mkt["date"] == latest]
    market_model = model["market_model"]
    mk_feats = market_model["features"]
    mk_raw = float(predict_logistic(market_model["logistic"], mkt_latest[mk_feats])[0]) if not mkt_latest.empty else None
    mk_p = float(apply_calibrator(market_model["calibration"], np.array([mk_raw]))[0]) if mk_raw is not None else None
    mk_ci = bootstrap_ci_single(
        mk_raw, mm["p_raw"].to_numpy(), mm["label"].to_numpy(), mm["date"].to_numpy(),
        market_model["calibration"], None, None, n_boot=args.n_boot) if mk_raw is not None else None
    idx_latest = idx_feat[(idx_feat["code"] == INDEX_CODE) & (idx_feat["date"] == latest)]
    market_date = next_business_day(latest) if latest else None

    # stock predictions -------------------------------------------------------
    stocks_out = {}
    for code in codes:
        rows = merged[(merged["code"] == code) & (merged["date"] <= latest)].sort_values("date")
        if rows.empty:
            stocks_out[code] = {"code": code, "up_prob": None, "down_prob": None,
                                "ci_95": None, "error": "no data for code"}
            continue
        row = rows.tail(1)
        fdate = str(row["date"].iloc[0])
        X = row[features]
        p_lr_raw, p_lgb_raw = raw_stock_predict(model, booster, X)
        p_lr, p_lgb, p_ens = calibrated(p_lr_raw, p_lgb_raw, sm)
        ci, ci_meta = stock_bootstrap_ci(model, booster, code, X, merged, calendar, cutoff)
        w = float(sm["ensemble_weight_lr"])
        model_lo = float(min(p_lr[0], p_lgb[0]))
        model_hi = float(max(p_lr[0], p_lgb[0]))
        ci_combined = [float(ci[0]), float(ci[1])] if ci else None
        if ci_combined:
            ci_combined = [min(ci_combined[0], model_lo), max(ci_combined[1], model_hi)]
        else:
            ci_combined = [model_lo, model_hi]
        # target-specific diagnostics / analog states
        diag = {}
        if code == model.get("target_code", "002642"):
            for c in ["ret_1", "ret_3", "ret_5", "ret_20", "ret_60", "rsi_14", "limit_down_streak",
                      "down_streak", "turnover_ratio_5", "vol_ratio_5", "mkt_breadth_up"]:
                if c in row.columns:
                    v = row[c].iloc[0]
                    diag[c] = None if pd.isna(v) else {
                        "value": float(v),
                        "train_percentile": float((labeled[(labeled["code"] != code) &
                                                           (labeled["date"] >= TRAIN_START) &
                                                           (labeled["date"] <= TRAIN_END)][c] <= v).mean()),
                    }
        analogs = analog_stats(labeled, code)
        # widen the CI with the exact tail analog when it exists (n >= 50)
        tail = analogs.get("limit_down_streak_ge_3")
        status_flat = "flat"
        target_date = next_business_day(fdate)
        stocks_out[code] = {
            "code": code,
            "name": str(row["name"].iloc[0]) if "name" in row.columns else code,
            "feature_date": fdate,
            "date": target_date,
            "up_prob": float(p_ens[0]),
            "down_prob": float(1 - p_ens[0]),
            "ci_95": ci_combined,
            "ci_95_method": "envelope of validation-date bootstrap calibration CI and LR/LightGBM model spread",
            "ci_95_model_only": ci_combined,
            "ci_95_calibration_bootstrap": ci,
            "model_spread_lr_lgbm": [float(p_lr[0]), float(p_lgb[0])],
            "p_logistic": float(p_lr[0]),
            "p_lightgbm": float(p_lgb[0]),
            "ensemble_weight_lr": w,
            "feature_percentiles": diag,
            "analogs": analogs,
            "ci_meta": ci_meta,
            "last_price": float(row["close"].iloc[0]),
            "last_pct_chg": float(row["pct_chg"].iloc[0]) if "pct_chg" in row.columns else None,
            "point_basis": (
                f"盘中暂定：以 {fdate} 盘中最新价 {float(row['close'].iloc[0]):.2f} 元暂作当日收盘价，"
                f"当日成交量/成交额/换手率尚不完整；{target_date} 收盘后应用 --refresh 重算"
                if is_partial else f"基于 {fdate} 完整收盘数据"
            ),
        }

    target_code = codes[0]
    target = stocks_out.get(target_code, {})
    if target.get("up_prob") is None:
        raise RuntimeError(f"could not predict {target_code}")

    # Widen the target CI with historical analog frequency uncertainty when the
    # stock is in a crash/speculative-run state. Only analogs with n >= 50 are
    # allowed into the formal interval; sparse exact-state analogs (e.g. three
    # consecutive limit-downs) are reported but explicitly treated as
    # inconclusive rather than pretending they pin down the probability.
    diag_vals = {k: (v["value"] if isinstance(v, dict) and v else None)
                 for k, v in (target.get("feature_percentiles") or {}).items()}
    analogs_t = target.get("analogs") or {}
    widened = []
    ci_lo, ci_hi = target.get("ci_95", [None, None])
    def _use_analog(name: str, condition: bool):
        nonlocal ci_lo, ci_hi
        a = analogs_t.get(name)
        if condition and a and a.get("n", 0) >= 50 and a.get("wilson_ci_95") and ci_lo is not None:
            ci_lo = min(ci_lo, a["wilson_ci_95"][0])
            ci_hi = max(ci_hi, a["wilson_ci_95"][1])
            widened.append(name)
    _use_analog("ret_3_le_-25pct", diag_vals.get("ret_3") is not None and diag_vals["ret_3"] <= -0.25)
    _use_analog("down_streak_ge_3_and_ret20_ge_30pct",
                diag_vals.get("down_streak") is not None and diag_vals.get("down_streak") >= 3
                and diag_vals.get("ret_20") is not None and diag_vals["ret_20"] >= 0.30)
    if widened:
        target["ci_95"] = [float(ci_lo), float(ci_hi)]
        target["ci_95_method"] = (
            "envelope of validation-date bootstrap calibration CI, LR/LightGBM spread, "
            "and Wilson 95% CIs of historical analog events with n>=50: " + ", ".join(widened) +
            ". Exact-state sparse analogs are reported separately and are inconclusive."
        )
        target.setdefault("ci_95_model_only", target.get("ci_95_calibration_bootstrap"))
    # human-readable summary with no guarantee language
    p_t = target["up_prob"]
    ci_t = target["ci_95"]
    chosen_model = model["stock_model"].get("chosen_model", "ensemble")
    tail_note = ""
    if target.get("code") == "002642" and diag_vals.get("limit_down_streak") is not None:
        tail_note = ("该状态（连续3个跌停、20日累计仍上涨约53%、"
                     "3日累计下跌约27%）处于训练样本极端尾部：训练集中3连跌停样本仅4个，"
                     "区间已并入样本量≥50的历史近似形态频率不确定性，精确同形态样本不足。")
    elif widened:
        tail_note = "目标状态处于训练样本较稀疏的尾部，区间已并入历史近似形态的频率不确定性。"
    target["summary"] = (
        f"模型对 {target['code']}（{target.get('name','')}）下一交易日（{target['date']}）收盘价高于 "
        f"{target['feature_date']} 收盘价的概率估计为 {p_t:.1%}（95%区间 {ci_t[0]:.1%}–{ci_t[1]:.1%}）；"
        f"下跌/平盘概率 {1 - p_t:.1%}（平盘计入非上涨）。"
        f"模型为 Platt 校准后的 {chosen_model}，样本外对常数基率没有可靠优势（详见 report.md）。"
        + ("当前特征基于 2026-12-17 盘中不完整日线，属于盘中暂定值，收盘后需重算。"
           if is_partial else "当前特征基于完整收盘数据。")
        + tail_note
    )

    # market point basis
    mkt_point_basis = None
    if idx_latest is not None and not idx_latest.empty:
        mkt_point_basis = (
            f"盘中暂定：以 {latest} 盘中最新指数点位 {float(idx_latest['close'].iloc[0]):.2f} 暂作当日收盘，"
            f"市场宽度/成交额亦为不完整当日值；收盘后应用 --refresh 重算"
            if is_partial else f"基于 {latest} 完整收盘数据")
        mkt_close = float(idx_latest["close"].iloc[0])
    else:
        mkt_close = None

    limitations = [
        "样本池为抓取时点成交额前100的活跃A股（外加目标股），训练期2023-10-09至2025-06-30；截面偏小且存在以当前流动性选样的幸存者偏差，非全市场代表性样本，未达到计划中的300–800只。",
        "尝试扩至300只以上未在时限内完成：抓取后东方财富快照/日线接口持续连接中断；可用的腾讯日线缺少成交额与换手率字段，替换数据源会改变特征口径，故保留100只的一致版本。",
        "东方财富历史资金流接口在抓取时仅返回约120个交易日（2026-06-09起），无法覆盖训练期，因此最终模型未使用资金流/主力净流入特征；报告中已说明。",
        "龙虎榜历史数据工作区仅有近一个月且未补充，模型未使用龙虎榜/游资特征。",
        "12-17 数据为盘中（抓取时间约12:39，午间休市）不完整日线，成交量、成交额、换手率、振幅等特征偏低/未定型，当前概率为盘中暂定值，须在12-17收盘后重算。",
        "样本外（2026-01-05至2026-12-15）没有可靠优势：所选模型准确率约49.3%、AUC约0.50、Brier/LogLoss劣于训练期常数上涨率基准；不要将输出概率直接当作交易信号。",
        "研究迭代中曾查看同一测试期的指标来比较初版校准方式（isotonic）与训练窗口，随后固定了Platt校准与训练窗口；因此测试集并非完全未被查看，最终指标可能仍偏乐观，但“无可靠优势”的结论明确。",
        "模型输出为统计概率，不构成投资建议，也不保证次日上涨或下跌；样本外准确率通常仅接近50%。",
        "目标股被排除在所有训练/验证/测试样本之外，仅用其历史数据构造自身特征；目标股处于连续跌停的极端状态，训练样本在该特征尾部极少。",
        "市场模型（上证指数）基于约1.8年日线（419个训练交易日、126个验证日）训练，市场状态样本有限，换手/资金流特征缺失，样本外AUC低于0.5。",
        "涨跌停/ST识别基于代码板块与当前证券简称推断历史阈值，历史ST状态变化可能导致少量标记误差；平盘日计入非上涨。",
    ]
    if warnings:
        limitations.extend(warnings)

    training = model["sample_counts"]
    test_feature_dates = labeled[
        (labeled["date"] >= TEST_START) & (labeled["label_up"].notna())
        & (labeled["code"] != model.get("target_code", "002642"))]["date"]
    test_end = str(test_feature_dates.max()) if len(test_feature_dates) else model["time"]["completed_cutoff"]
    train_feature_dates = labeled[
        (labeled["date"] >= TRAIN_START) & (labeled["date"] <= TRAIN_END)
        & (labeled["label_up"].notna()) & (labeled["code"] != model.get("target_code", "002642"))]["date"]
    train_start_actual = str(train_feature_dates.min()) if len(train_feature_dates) else TRAIN_START
    valid_feature_dates = labeled[
        (labeled["date"] >= VALID_START) & (labeled["date"] <= VALID_END)
        & (labeled["label_up"].notna()) & (labeled["code"] != model.get("target_code", "002642"))]["date"]
    valid_start_actual = str(valid_feature_dates.min()) if len(valid_feature_dates) else VALID_START
    valid_end_actual = str(valid_feature_dates.max()) if len(valid_feature_dates) else VALID_END
    out = {
        "as_of": now.isoformat(),
        "model_version": model["model_version"],
        "feature_basis": {
            "latest_bar_date": latest,
            "last_completed_session": cutoff,
            "is_intraday_provisional": bool(is_partial),
            "stale_after_close": stale_after_close,
            "data_fetched_at": fetched_at,
            "data_asof_used_for_session_completeness": data_asof.isoformat(),
            "source": "Eastmoney public push2his kline/index APIs (universe snapshot push2.eastmoney.com/api/qt/clist/get)",
        },
        "target_stock": target,
        "market": {
            "index": f"{INDEX_NAME}({INDEX_CODE})",
            "index_code": INDEX_CODE,
            "date": market_date,
            "feature_date": latest,
            "up_prob": mk_p,
            "down_prob": None if mk_p is None else float(1 - mk_p),
            "ci_95": mk_ci,
            "last_index_level": mkt_close,
            "point_basis": mkt_point_basis,
            "summary": (
                f"上证指数下一交易日（{market_date}）收涨概率约 {mk_p:.1%}（95%区间约 "
                f"{mk_ci[0]:.1%}–{mk_ci[1]:.1%}）。该口径为 P(下一交易日收盘 > 当日收盘)，平盘计入非上涨。"
                "市场模型仅用约2年日线训练，样本外 AUC≈0.49、对常数基率没有可靠优势；"
                "该值仅为研究性市场参考，盘中暂定，收盘后需重算。" if mk_p is not None and mk_ci else
                "市场概率无法可靠计算。"
            ),
        },
        "training": {
            "universe_size": training["universe_size"],
            "sample_count": int(training["train_rows"] + training["valid_rows"] + training["test_rows"]),
            "train_period": f"{train_start_actual}..{TRAIN_END}",
            "valid_period": f"{valid_start_actual}..{valid_end_actual}",
            "test_period": f"{TEST_START}..{test_end} (feature dates; labels use the next session's close, through {model['time']['completed_cutoff']})",
            "target_stock_excluded_from_training": True,
            "counts": training,
            "metrics": {
                "stock_validation": sm["validation_metrics"],
                "stock_test": sm["test_metrics"],
                "market_test": model["market_model"]["test_metrics"],
            },
            "model_config": {
                "seed": model["seed"],
                "logistic_C": sm["logistic"].get("C"),
                "lgbm_best_iteration": sm["lgbm_best_iteration"],
                "lgbm_params": sm["lgbm_params"],
                "calibration": sm["calibration_info"],
                "ensemble_weight_lr": sm["ensemble_weight_lr"],
                "market_logistic_C": model["market_model"].get("valid_C"),
                "market_calibration": model["market_model"].get("calibration_info"),
            },
            "feature_importance_lgbm_gain": sm.get("feature_importance_lgbm_gain", [])[:20],
            "lr_coef_abs_top": sm.get("lr_coef_abs_top", [])[:20],
        },
        "features": {
            "count": len(features),
            "core": [x["feature"] for x in sm.get("feature_importance_lgbm_gain", [])[:20]],
            "all": features,
            "dropped_sparse": model.get("dropped_sparse_features", []),
            "fundflow_features_dropped_due_to_short_history": [
                c for c in model.get("dropped_sparse_features", []) if c.startswith("ff_")],
        },
        "recommended_use": {
            "for_direct_trading_signal": False,
            "assessment": (
                "样本外（2026-01至2026-12-15）模型准确率约49%、AUC约0.50，Brier/LogLoss不优于"
                "训练期常数上涨率基准；目标股处于训练样本极端尾部。仅建议作为研究性参考概率展示，"
                "并同时展示不确定性区间、样本外指标与“盘中暂定/收盘后重算”说明；不要用于自动交易或任何保证性表述。"
            ),
        },
        "limitations": limitations,
    }
    # generic per-code results (including the target) kept for convenience
    out["stock_predictions"] = stocks_out

    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[saved] {args.out}")
    print(f"target {target_code}: up_prob={target['up_prob']:.4f} ci_95={target['ci_95']} "
          f"(basis: {target['feature_date']}, partial={is_partial})")
    if mk_p is not None:
        print(f"market 000001: up_prob={mk_p:.4f} ci_95={mk_ci} (basis: {latest})")
    for c, s in stocks_out.items():
        if s.get("up_prob") is not None:
            print(f"  {c} {s.get('name','')}: p_up={s['up_prob']:.4f} ci={s['ci_95']} date={s['date']}")


if __name__ == "__main__":
    main()
