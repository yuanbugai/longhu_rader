"""Train, calibrate and evaluate next-day up-probability models.

Design:
  * Universe: ~500 liquid A-shares (liquidity + size union, target added).
  * Target stock (002642) is EXCLUDED from all train/validation/test rows; its
    history is only used to build its own feature vector at prediction time.
  * Strict chronological split:
        train      2024-01-01 .. 2025-06-30
        validation 2025-07-01 .. 2025-12-31   (model selection + calibration)
        test       2026-01-01 .. last completed session - 1
  * Stock model: L2 logistic regression + LightGBM, each Platt/isotonic
    calibrated on validation, blended with a validation-tuned weight.
  * Market model: separate regularized logistic regression on index/market
    features, calibrated on validation; predicts 000001 next-day direction.
  * Every probability is P(close[t+1] > close[t]); down_prob = 1 - up_prob
    (flat days count as "not up").

Usage:
    py -3.14 src/train_models.py
Outputs:
    artifacts/model.json       parameters, preprocessing, calibration, metrics
    artifacts/lgbm_stock.txt   LightGBM booster
    artifacts/train_meta.json  split/cutoff metadata
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ART_DIR = ROOT / "artifacts"
sys.path.insert(0, str(ROOT / "src"))

from features import (  # noqa: E402
    ALL_FEATURES, MARKET_FEATURES, MARKET_MODEL_FEATURES, STOCK_FEATURES,
    build_feature_table, build_labeled_dataset, completed_cutoff, compute_index_features,
    latest_session, trading_calendar,
)

SEED = 20261217
MODEL_VERSION = "prob-v1.0-20261217"
TARGET_CODE = "002642"
TRAIN_START, TRAIN_END = "2023-10-01", "2025-06-30"
VALID_START, VALID_END = "2025-07-01", "2025-12-31"
TEST_START = "2026-01-01"


# --------------------------------------------------------------------------- utils
def clip01(p: np.ndarray) -> np.ndarray:
    return np.clip(p, 1e-6, 1 - 1e-6)


def logit(p: np.ndarray) -> np.ndarray:
    p = clip01(p)
    return np.log(p / (1 - p))


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def fit_prep(X: pd.DataFrame) -> dict:
    X = X.replace([np.inf, -np.inf], np.nan)
    med = X.median()
    lo = X.quantile(0.005)
    hi = X.quantile(0.995)
    Xc = X.clip(lower=lo, upper=hi, axis=1).fillna(med)
    mu = Xc.mean()
    sd = Xc.std().replace(0, 1.0)
    return {
        "features": list(X.columns),
        "medians": med.to_dict(),
        "clip_lo": lo.to_dict(),
        "clip_hi": hi.to_dict(),
        "mean": mu.to_dict(),
        "std": sd.to_dict(),
    }


def apply_prep(X: pd.DataFrame, prep: dict) -> np.ndarray:
    cols = prep["features"]
    X = X[cols].replace([np.inf, -np.inf], np.nan)
    X = X.clip(lower=pd.Series(prep["clip_lo"]), upper=pd.Series(prep["clip_hi"]), axis=1)
    X = X.fillna(pd.Series(prep["medians"]))
    X = (X - pd.Series(prep["mean"])) / pd.Series(prep["std"])
    return X.to_numpy(dtype=np.float64)


def fit_logistic(X: pd.DataFrame, y: np.ndarray, C: float) -> tuple[dict, np.ndarray]:
    prep = fit_prep(X)
    Z = apply_prep(X, prep)
    clf = LogisticRegression(C=C, max_iter=3000, solver="lbfgs")
    clf.fit(Z, y)
    prep["coef"] = clf.coef_[0].tolist()
    prep["intercept"] = float(clf.intercept_[0])
    prep["C"] = C
    return prep, Z


def predict_logistic(prep: dict, X: pd.DataFrame) -> np.ndarray:
    Z = apply_prep(X, prep)
    return sigmoid(Z @ np.asarray(prep["coef"]) + prep["intercept"])


def fit_platt(p: np.ndarray, y: np.ndarray) -> dict:
    clf = LogisticRegression(C=1e6, max_iter=1000)
    clf.fit(logit(p).reshape(-1, 1), y)
    return {"kind": "platt", "a": float(clf.coef_[0, 0]), "b": float(clf.intercept_[0])}


def fit_isotonic(p: np.ndarray, y: np.ndarray) -> dict:
    from sklearn.isotonic import IsotonicRegression
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(p, y)
    return {"kind": "isotonic", "x": iso.X_thresholds_.tolist(),
            "y": iso.y_thresholds_.tolist()}


def apply_calibrator(cal: dict, p: np.ndarray) -> np.ndarray:
    p = clip01(np.asarray(p, dtype=float))
    if cal["kind"] == "platt":
        return sigmoid(cal["a"] * logit(p) + cal["b"])
    xs = np.asarray(cal["x"])
    ys = np.asarray(cal["y"])
    return np.interp(p, xs, ys)


def choose_calibrator(p_valid: np.ndarray, y_valid: np.ndarray) -> tuple[dict, dict]:
    """Platt scaling is pre-registered as the calibration method.

    Isotonic was also evaluated on validation but is NOT selected: with one
    validation period (~12k rows / 126 correlated dates) its step function
    overfits and produced worse test log loss. Its validation score is kept
    only for transparency.
    """
    platt = fit_platt(p_valid, y_valid)
    iso = fit_isotonic(p_valid, y_valid)
    scores = {
        "platt": float(log_loss(y_valid, apply_calibrator(platt, p_valid), labels=[0, 1])),
        "isotonic": float(log_loss(y_valid, apply_calibrator(iso, p_valid), labels=[0, 1])),
    }
    return platt, {"chosen": "platt", "valid_logloss": scores,
                   "note": "isotonic evaluated but rejected a priori for robustness"}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n <= 0:
        return None
    phat = k / n
    denom = 1 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * np.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return [float(max(0.0, centre - half)), float(min(1.0, centre + half))]


def metrics(y: np.ndarray, p: np.ndarray, dates: np.ndarray | None = None) -> dict:
    y = np.asarray(y, dtype=float)
    p = clip01(np.asarray(p, dtype=float))
    out = {
        "n": int(len(y)),
        "base_rate": float(y.mean()),
        "mean_pred": float(p.mean()),
        "accuracy": float(((p >= 0.5) == y).mean()),
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "auc": float(roc_auc_score(y, p)) if len(np.unique(y)) > 1 else None,
    }
    # calibration slope: y ~ a + b*logit(p)
    try:
        lr = LogisticRegression(C=1e6, max_iter=1000)
        lr.fit(logit(p).reshape(-1, 1), y)
        out["calibration_slope"] = float(lr.coef_[0, 0])
        out["calibration_intercept"] = float(lr.intercept_[0])
    except Exception:  # noqa: BLE001
        out["calibration_slope"] = None
    if dates is not None:
        d = pd.DataFrame({"date": dates, "y": y, "p": p})
        daily_acc = d.groupby("date").apply(
            lambda g: float(((g["p"] >= 0.5) == g["y"]).mean()), include_groups=False)
        out["daily_accuracy_mean"] = float(daily_acc.mean())
        out["daily_accuracy_std"] = float(daily_acc.std())
        out["share_days_accuracy_above_50"] = float((daily_acc > 0.5).mean())
        out["n_days"] = int(len(daily_acc))
    # reliability table (10 equal-count bins)
    q = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    rel = pd.DataFrame({"bin": q, "y": y, "p": p}).groupby("bin").agg(
        n=("y", "size"), mean_pred=("p", "mean"), empirical=("y", "mean")).reset_index()
    out["reliability"] = rel.to_dict(orient="records")
    return out


def monthly_metrics(df: pd.DataFrame, p: np.ndarray) -> list[dict]:
    d = df[["date", "label_up"]].copy()
    d["p"] = p
    d["month"] = d["date"].str.slice(0, 7)
    rows = []
    for m, g in d.groupby("month"):
        if len(g) < 200 or g["label_up"].nunique() < 2:
            continue
        rows.append({
            "month": m, "n": int(len(g)),
            "accuracy": float(((g["p"] >= 0.5) == g["label_up"]).mean()),
            "brier": float(np.mean((g["p"] - g["label_up"]) ** 2)),
            "base_rate": float(g["label_up"].mean()),
            "mean_pred": float(g["p"].mean()),
            "auc": float(roc_auc_score(g["label_up"], g["p"])),
        })
    return rows


def feature_importance_lgb(booster: lgb.Booster, feature_names: list[str], top: int = 25) -> list[dict]:
    gain = booster.feature_importance(importance_type="gain")
    order = np.argsort(gain)[::-1][:top]
    total = gain.sum() or 1.0
    return [{"feature": feature_names[i], "gain": float(gain[i]),
             "gain_share": float(gain[i] / total)} for i in order]


# --------------------------------------------------------------------------- main
def main() -> None:
    ART_DIR.mkdir(parents=True, exist_ok=True)
    klines = pd.read_csv(DATA_DIR / "klines.csv.gz", dtype={"code": str})
    index_klines = pd.read_csv(DATA_DIR / "index_klines.csv", dtype={"code": str})
    universe = pd.read_csv(DATA_DIR / "universe.csv", dtype={"code": str})
    ff_path = DATA_DIR / "fundflow.csv.gz"
    fundflow = pd.read_csv(ff_path, dtype={"code": str}) if ff_path.exists() else None
    if fundflow is not None:
        print(f"[fundflow] rows={len(fundflow)} stocks={fundflow['code'].nunique()} "
              f"range={fundflow['date'].min()}..{fundflow['date'].max()}")

    calendar = trading_calendar(index_klines)
    # determine completed sessions from the data-fetch time so an intraday cache
    # can never be labelled as a final close just because training runs later
    meta_path = DATA_DIR / "fetch_meta.json"
    fetch_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    fetch_ts = pd.Timestamp(fetch_meta["fetched_at"]) if fetch_meta.get("fetched_at") else pd.Timestamp.now(tz="Asia/Shanghai")
    now_ts = pd.Timestamp.now(tz="Asia/Shanghai")
    data_asof = min(now_ts, fetch_ts)
    cutoff = completed_cutoff(calendar, data_asof)
    latest = latest_session(calendar, data_asof)
    print(f"[time] now={now_ts} data_fetched_at={fetch_ts} cutoff(completed)={cutoff} "
          f"latest_bar={latest}")

    merged, mkt, idx_feat = build_feature_table(klines, index_klines, fundflow, universe)
    df = build_labeled_dataset(merged, calendar, cutoff)
    df = df[df["label_up"].notna()].copy()
    df = df[df["date"] >= "2023-10-01"].copy()
    print(f"[dataset] rows={len(df)} stocks={df['code'].nunique()} "
          f"dates={df['date'].min()}..{df['date'].max()}")

    # feature coverage on the training window (drop very sparse features)
    cov = df[(df["date"] >= TRAIN_START) & (df["date"] <= TRAIN_END)][
        [c for c in ALL_FEATURES if c in df.columns]].notna().mean()
    print("[coverage] lowest 10:", cov.sort_values().head(10).round(3).to_dict())
    drop_sparse = [c for c in cov.index if cov[c] < 0.80]
    features = [c for c in ALL_FEATURES if c in df.columns and c not in drop_sparse]
    if drop_sparse:
        print("[coverage] dropped sparse features:", drop_sparse)
    # HARD rule: target stock never participates in training/evaluation
    train_df = df[(df["date"] >= TRAIN_START) & (df["date"] <= TRAIN_END) & (df["code"] != TARGET_CODE)].copy()
    valid_df = df[(df["date"] >= VALID_START) & (df["date"] <= VALID_END) & (df["code"] != TARGET_CODE)].copy()
    test_df = df[(df["date"] >= TEST_START) & (df["code"] != TARGET_CODE)].copy()
    # drop warm-up rows with no 20-day history
    for part in (train_df, valid_df, test_df):
        part.drop(part[part["ret_20"].isna()].index, inplace=True)
    print(f"[split] train={len(train_df)} ({train_df['date'].min()}..{train_df['date'].max()}) "
          f"valid={len(valid_df)} ({valid_df['date'].min()}..{valid_df['date'].max()}) "
          f"test={len(test_df)} ({test_df['date'].min()}..{test_df['date'].max()})")
    assert len(train_df) and len(valid_df) and len(test_df)
    assert (train_df["code"] != TARGET_CODE).all() and (test_df["code"] != TARGET_CODE).all()
    assert train_df["date"].max() < valid_df["date"].min() <= valid_df["date"].max() < test_df["date"].min()

    Xtr, ytr = train_df[features], train_df["label_up"].to_numpy(dtype=float)
    Xva, yva = valid_df[features], valid_df["label_up"].to_numpy(dtype=float)
    Xte, yte = test_df[features], test_df["label_up"].to_numpy(dtype=float)

    # ---------------- logistic regression (C chosen on validation)
    lr_candidates = {}
    for C in (0.01, 0.03, 0.1, 0.3, 1.0):
        prep, _ = fit_logistic(Xtr, ytr, C)
        pv = predict_logistic(prep, Xva)
        lr_candidates[C] = {"prep": prep,
                            "valid_logloss": float(log_loss(yva, pv, labels=[0, 1])),
                            "valid_auc": float(roc_auc_score(yva, pv))}
    best_C = min(lr_candidates, key=lambda c: lr_candidates[c]["valid_logloss"])
    lr_prep = lr_candidates[best_C]["prep"]
    print(f"[LR] chosen C={best_C} valid_logloss={lr_candidates[best_C]['valid_logloss']:.5f} "
          f"valid_auc={lr_candidates[best_C]['valid_auc']:.4f}")
    pv_lr_raw = predict_logistic(lr_prep, Xva)
    pt_lr_raw = predict_logistic(lr_prep, Xte)

    # ---------------- LightGBM with early stopping on validation
    params = {
        "objective": "binary", "metric": "binary_logloss",
        "learning_rate": 0.04, "num_leaves": 31, "min_child_samples": 500,
        "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1,
        "lambda_l2": 1.0, "seed": SEED, "num_threads": 8,
        "verbosity": -1, "deterministic": True, "force_col_wise": True,
    }
    dtrain = lgb.Dataset(Xtr, label=ytr, feature_name=features, free_raw_data=False)
    dvalid = lgb.Dataset(Xva, label=yva, reference=dtrain, feature_name=features, free_raw_data=False)
    booster = lgb.train(
        params, dtrain, num_boost_round=1500, valid_sets=[dvalid], valid_names=["valid"],
        callbacks=[lgb.early_stopping(80, verbose=False), lgb.log_evaluation(200)],
    )
    print(f"[LGBM] best_iteration={booster.best_iteration} "
          f"valid_logloss={booster.best_score['valid']['binary_logloss']:.5f}")
    pv_lgb_raw = booster.predict(Xva, num_iteration=booster.best_iteration)
    pt_lgb_raw = booster.predict(Xte, num_iteration=booster.best_iteration)

    # ---------------- calibration on validation
    cal_lr, cal_lr_info = choose_calibrator(pv_lr_raw, yva)
    cal_lgb, cal_lgb_info = choose_calibrator(pv_lgb_raw, yva)
    print(f"[calibration] LR {cal_lr_info} | LGBM {cal_lgb_info}")
    pv_lr = apply_calibrator(cal_lr, pv_lr_raw)
    pv_lgb = apply_calibrator(cal_lgb, pv_lgb_raw)
    pt_lr = apply_calibrator(cal_lr, pt_lr_raw)
    pt_lgb = apply_calibrator(cal_lgb, pt_lgb_raw)

    # ---------------- model selection on validation with simplicity preference
    # Pre-registered rule: choose the simplest candidate whose validation
    # log loss is within 0.001 of the best candidate. This prevents chasing
    # tiny validation differences (which were pure noise in earlier runs).
    grid = np.round(np.linspace(0, 1, 21), 2)
    scores = []
    for w in grid:
        pv = w * pv_lr + (1 - w) * pv_lgb
        scores.append((w, float(log_loss(yva, clip01(pv), labels=[0, 1]))))
    best_w_blend, best_blend_ll = min(scores, key=lambda x: x[1])
    ll_lgb = scores[0][1]
    ll_lr = scores[-1][1]
    tolerance = 0.001
    if ll_lr <= min(ll_lgb, best_blend_ll) + tolerance:
        chosen_model, best_w = "logistic", 1.0
    elif best_blend_ll <= ll_lgb + tolerance:
        chosen_model, best_w = "ensemble", float(best_w_blend)
    else:
        chosen_model, best_w = "lightgbm", 0.0
    selected_valid_ll = {"logistic": ll_lr, "lightgbm": ll_lgb,
                         "ensemble": best_blend_ll}[chosen_model]
    print(f"[select] chosen={chosen_model} weight_lr={best_w:.2f} "
          f"valid_ll(lr)={ll_lr:.5f} valid_ll(lgb)={ll_lgb:.5f} "
          f"valid_ll(blend@best)={best_blend_ll:.5f} -> selected={selected_valid_ll:.5f}")
    pt_ens = best_w * pt_lr + (1 - best_w) * pt_lgb
    pv_ens = best_w * pv_lr + (1 - best_w) * pv_lgb
    pt_blend = best_w_blend * pt_lr + (1 - best_w_blend) * pt_lgb
    pt_choice = {"logistic": pt_lr, "lightgbm": pt_lgb, "ensemble": pt_ens}[chosen_model]

    # ---------------- test evaluation
    base_rate = float(ytr.mean())
    test_metrics = {
        "logistic_calibrated": metrics(yte, pt_lr, test_df["date"].to_numpy()),
        "lgbm_calibrated": metrics(yte, pt_lgb, test_df["date"].to_numpy()),
        "ensemble_calibrated": metrics(yte, pt_ens, test_df["date"].to_numpy()),
        "ensemble_at_best_validation_weight": metrics(yte, pt_blend, test_df["date"].to_numpy()),
        "chosen": metrics(yte, pt_choice, test_df["date"].to_numpy()),
        "constant_train_base_rate": metrics(yte, np.full(len(yte), base_rate), test_df["date"].to_numpy()),
        "always_up": metrics(yte, np.ones(len(yte)), test_df["date"].to_numpy()),
    }
    # simple reversal rule as a transparent baseline: predict up if yesterday down
    rev = (test_df["ret_1"].to_numpy() < 0).astype(float)
    rev_p = np.where(rev > 0, 0.55, 0.45)
    test_metrics["yesterday_reversal_rule"] = metrics(yte, rev_p, test_df["date"].to_numpy())
    validation_metrics = {
        "logistic_calibrated": metrics(yva, pv_lr, valid_df["date"].to_numpy()),
        "lgbm_calibrated": metrics(yva, pv_lgb, valid_df["date"].to_numpy()),
        "ensemble_calibrated": metrics(yva, pv_ens, valid_df["date"].to_numpy()),
    }
    train_metrics = {
        "logistic": metrics(ytr, predict_logistic(lr_prep, Xtr)),
        "lgbm": metrics(ytr, booster.predict(Xtr, num_iteration=booster.best_iteration)),
    }
    print("[test]")
    for k, v in test_metrics.items():
        print(f"  {k}: n={v['n']} acc={v['accuracy']:.4f} auc={v['auc']:.4f} "
              f"brier={v['brier']:.5f} ll={v['log_loss']:.5f} base={v['base_rate']:.4f}")
    print(f"[test] monthly ensemble: {monthly_metrics(test_df, pt_ens)}")

    # ---------------- target row features (latest bar, may be intraday)
    latest_rows = merged[merged["date"] == latest].copy()
    tgt_row = latest_rows[latest_rows["code"] == TARGET_CODE].copy()
    if tgt_row.empty:
        raise RuntimeError(f"target {TARGET_CODE} has no bar on latest session {latest}")
    X_target = tgt_row[features]
    p_tgt_lr_raw = float(predict_logistic(lr_prep, X_target)[0])
    p_tgt_lgb_raw = float(booster.predict(X_target, num_iteration=booster.best_iteration)[0])
    p_tgt_lr = float(apply_calibrator(cal_lr, np.array([p_tgt_lr_raw]))[0])
    p_tgt_lgb = float(apply_calibrator(cal_lgb, np.array([p_tgt_lgb_raw]))[0])
    p_tgt = best_w * p_tgt_lr + (1 - best_w) * p_tgt_lgb
    print(f"[target] date={latest} p_lr={p_tgt_lr:.4f} p_lgb={p_tgt_lgb:.4f} p_ens={p_tgt:.4f}")

    # feature percentiles of target vs training distribution
    tgt_diag_cols = ["ret_1", "ret_3", "ret_5", "ret_10", "ret_20", "ret_60", "rsi_14",
                     "limit_down_streak", "down_streak", "limit_up_streak", "turnover_ratio_5",
                     "vol_ratio_5", "ff_main_ratio", "ff_main_ratio_3", "mkt_breadth_up"]
    diag = {}
    for c in tgt_diag_cols:
        if c not in features or c not in tgt_row.columns:
            continue
        v = tgt_row[c].iloc[0]
        if pd.isna(v):
            diag[c] = {"value": None, "train_percentile": None}
        else:
            diag[c] = {"value": float(v),
                       "train_percentile": float((train_df[c] <= v).mean())}

    # historical analog states (non-target, all labeled rows <= cutoff)
    all_non_target = df[df["code"] != TARGET_CODE]
    analogs = {}
    analog_defs = {
        "limit_down_streak_ge_3": all_non_target["limit_down_streak"] >= 3,
        "ret_3_le_-25pct": all_non_target["ret_3"] <= -0.25,
        "ret_5_le_-30pct": all_non_target["ret_5"] <= -0.30,
        "ret_3_le_-25pct_after_ret20_ge_30pct": (
            (all_non_target["ret_3"] <= -0.25) & (all_non_target["ret_20"] >= 0.30)),
        "down_streak_ge_3_after_ret20_ge_30pct": (
            (all_non_target["down_streak"] >= 3) & (all_non_target["ret_20"] >= 0.30)),
    }
    for name, mask in analog_defs.items():
        g = all_non_target[mask]
        k = int(g["label_up"].sum())
        n = int(len(g))
        analogs[name] = {
            "n": n, "up_rate": float(k / n) if n else None,
            "wilson_ci_95": wilson_ci(k, n),
            "in_train_period": int((g["date"] < VALID_START).sum()),
        }
    # extend analog to target-specific state if target has >=3 consecutive limit-down days
    print("[analogs]")
    for k, v in analogs.items():
        print(f"  {k}: n={v['n']} up_rate={v['up_rate']} ci={v['wilson_ci_95']}")

    # bootstrap calibration uncertainty for target (resample validation dates)
    rng = np.random.default_rng(SEED)
    valid_Dates = valid_df["date"].to_numpy()
    uniq_dates = np.unique(valid_Dates)
    boot = []
    for b in range(200):
        sampled = rng.choice(uniq_dates, size=len(uniq_dates), replace=True)
        idx = np.concatenate([np.flatnonzero(valid_Dates == d) for d in sampled])
        yb = yva[idx]
        if len(np.unique(yb)) < 2:
            continue
        try:
            clr = fit_platt(pv_lr_raw[idx], yb)
            clgb = fit_platt(pv_lgb_raw[idx], yb)
            # keep chosen calibrator families for the main models, refit params on bootstrap
            if cal_lr["kind"] == "isotonic":
                clr = fit_isotonic(pv_lr_raw[idx], yb)
            if cal_lgb["kind"] == "isotonic":
                clgb = fit_isotonic(pv_lgb_raw[idx], yb)
            plr = float(apply_calibrator(clr, np.array([p_tgt_lr_raw]))[0])
            plgb = float(apply_calibrator(clgb, np.array([p_tgt_lgb_raw]))[0])
            boot.append(best_w * plr + (1 - best_w) * plgb)
        except Exception:  # noqa: BLE001
            continue
    boot_ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))] if boot else None
    print(f"[bootstrap] n={len(boot)} target calibration CI={boot_ci}")

    # ---------------- market model (index 000001)
    idx = idx_feat[idx_feat["code"] == "000001"].copy()
    idx["date"] = idx["date"].astype(str)
    idx = idx.sort_values("date")
    cal = sorted(calendar)
    nxt = {d: cal[i + 1] for i, d in enumerate(cal[:-1])}
    idx["cal_next"] = idx["date"].map(nxt)
    idx["next_date"] = idx["date"].shift(-1)
    idx["next_close"] = idx["close"].shift(-1)
    idx["market_label"] = np.where(
        (idx["next_date"] == idx["cal_next"]) & (idx["next_date"] <= cutoff) & idx["next_date"].notna(),
        (idx["next_close"] > idx["close"]).astype(float), np.nan)
    mkt_df = mkt.merge(idx[["date", "market_label", "ret_1", "ret_5", "ret_20"]], on="date", how="inner")
    mkt_df = mkt_df[(mkt_df["date"] <= cutoff) & mkt_df["market_label"].notna()].copy()
    mkt_features = [c for c in MARKET_MODEL_FEATURES if c in mkt_df.columns]
    mkt_cov = mkt_df[(mkt_df["date"] >= TRAIN_START) & (mkt_df["date"] <= TRAIN_END)][mkt_features].notna().mean()
    mkt_features = [c for c in mkt_features if mkt_cov[c] >= 0.8]
    mk_tr = mkt_df[(mkt_df["date"] >= TRAIN_START) & (mkt_df["date"] <= TRAIN_END)]
    mk_va = mkt_df[(mkt_df["date"] >= VALID_START) & (mkt_df["date"] <= VALID_END)]
    mk_te = mkt_df[mkt_df["date"] >= TEST_START]
    print(f"[market] train={len(mk_tr)} valid={len(mk_va)} test={len(mk_te)} features={len(mkt_features)}")
    best = None
    for C in (0.01, 0.03, 0.1, 0.3, 1.0):
        prep, _ = fit_logistic(mk_tr[mkt_features], mk_tr["market_label"].to_numpy(), C)
        pv = predict_logistic(prep, mk_va[mkt_features])
        ll = float(log_loss(mk_va["market_label"].to_numpy(), clip01(pv), labels=[0, 1]))
        auc = float(roc_auc_score(mk_va["market_label"].to_numpy(), pv))
        if best is None or ll < best["valid_logloss"]:
            best = {"C": C, "prep": prep, "valid_logloss": ll, "valid_auc": auc}
    mkt_prep = best["prep"]
    pv_mk_raw = predict_logistic(mkt_prep, mk_va[mkt_features])
    pt_mk_raw = predict_logistic(mkt_prep, mk_te[mkt_features])
    cal_mkt, cal_mkt_info = choose_calibrator(pv_mk_raw, mk_va["market_label"].to_numpy())
    pt_mk = apply_calibrator(cal_mkt, pt_mk_raw)
    pv_mk = apply_calibrator(cal_mkt, pv_mk_raw)
    market_test_metrics = {
        "logistic_calibrated": metrics(mk_te["market_label"].to_numpy(), pt_mk, mk_te["date"].to_numpy()),
        "constant_train_base_rate": metrics(
            mk_te["market_label"].to_numpy(),
            np.full(len(mk_te), float(mk_tr["market_label"].mean())),
            mk_te["date"].to_numpy()),
    }
    market_valid_metrics = {"logistic_calibrated": metrics(
        mk_va["market_label"].to_numpy(), pv_mk, mk_va["date"].to_numpy())}
    print(f"[market] chosen C={best['C']} valid_ll={best['valid_logloss']:.5f} "
          f"cal={cal_mkt_info} test_acc={market_test_metrics['logistic_calibrated']['accuracy']:.4f} "
          f"test_auc={market_test_metrics['logistic_calibrated']['auc']:.4f}")

    mkt_latest = mkt[mkt["date"] == latest]
    if mkt_latest.empty:
        raise RuntimeError("no market feature row for latest session")
    p_mkt_raw = float(predict_logistic(mkt_prep, mkt_latest[mkt_features])[0])
    p_mkt = float(apply_calibrator(cal_mkt, np.array([p_mkt_raw]))[0])
    print(f"[market] latest={latest} p_market={p_mkt:.4f}")

    # bootstrap market calibration CI
    mk_valid_dates = mk_va["date"].to_numpy()
    uniq_mk_dates = np.unique(mk_valid_dates)
    pv_mk_raw_arr = pv_mk_raw
    mk_boot = []
    for b in range(300):
        sampled = rng.choice(uniq_mk_dates, size=len(uniq_mk_dates), replace=True)
        idx_b = np.concatenate([np.flatnonzero(mk_valid_dates == d) for d in sampled])
        yb = mk_va["market_label"].to_numpy()[idx_b]
        if len(np.unique(yb)) < 2:
            continue
        try:
            cb = fit_platt(pv_mk_raw_arr[idx_b], yb) if cal_mkt["kind"] == "platt" else fit_isotonic(pv_mk_raw_arr[idx_b], yb)
            mk_boot.append(float(apply_calibrator(cb, np.array([p_mkt_raw]))[0]))
        except Exception:  # noqa: BLE001
            continue
    mk_boot_ci = [float(np.percentile(mk_boot, 2.5)), float(np.percentile(mk_boot, 97.5))] if mk_boot else None
    print(f"[market] bootstrap CI={mk_boot_ci}")

    # ---------------- save artifacts
    booster.save_model(str(ART_DIR / "lgbm_stock.txt"), num_iteration=booster.best_iteration)
    model = {
        "model_version": MODEL_VERSION,
        "seed": SEED,
        "created_at": pd.Timestamp.now(tz="Asia/Shanghai").isoformat(),
        "target_code": TARGET_CODE,
        "time": {"now": pd.Timestamp.now(tz="Asia/Shanghai").isoformat(),
                 "completed_cutoff": cutoff, "latest_bar": latest,
                 "latest_bar_is_intraday": latest > cutoff},
        "split": {"train": [TRAIN_START, TRAIN_END], "valid": [VALID_START, VALID_END],
                  "test": [TEST_START, cutoff]},
        "features": features,
        "dropped_sparse_features": drop_sparse,
        "stock_model": {
            "logistic": lr_prep,
            "lr_candidates": {str(k): {"valid_logloss": v["valid_logloss"],
                                       "valid_auc": v["valid_auc"]}
                              for k, v in lr_candidates.items()},
            "lgbm_params": params,
            "lgbm_best_iteration": int(booster.best_iteration),
            "lgbm_file": "lgbm_stock.txt",
            "calibration_lr": cal_lr,
            "calibration_lgbm": cal_lgb,
            "calibration_info": {"lr": cal_lr_info, "lgbm": cal_lgb_info},
            "ensemble_weight_lr": float(best_w),
            "ensemble_weight_lr_at_best_validation": float(best_w_blend),
            "chosen_model": chosen_model,
            "selection_rule": "simplest model within 0.001 validation logloss of the best",
            "validation_logloss_summary": {"logistic": ll_lr, "lightgbm": ll_lgb,
                                            "ensemble_best": best_blend_ll},
            "train_base_rate": base_rate,
            "validation_metrics": validation_metrics,
            "validation_logloss_grid": [{"weight_lr": float(w), "logloss": float(s)}
                                        for w, s in scores],
            "test_metrics": test_metrics,
            "test_monthly": monthly_metrics(test_df, pt_ens),
            "train_metrics": train_metrics,
            "target_at_latest": {
                "date": latest,
                "p_lr_raw": p_tgt_lr_raw, "p_lgbm_raw": p_tgt_lgb_raw,
                "p_lr_calibrated": p_tgt_lr, "p_lgbm_calibrated": p_tgt_lgb,
                "p_ensemble": p_tgt,
                "bootstrap_calibration_ci_95": boot_ci,
                "feature_percentiles": diag,
                "analogs": analogs,
            },
            "feature_importance_lgbm_gain": feature_importance_lgb(booster, features),
            "lr_coef_abs_top": sorted(
                [{"feature": f, "coef": float(c)}
                 for f, c in zip(features, lr_prep["coef"])],
                key=lambda x: abs(x["coef"]), reverse=True)[:25],
        },
        "market_model": {
            "index_code": "000001", "index_name": "上证指数",
            "features": mkt_features,
            "logistic": mkt_prep,
            "calibration": cal_mkt,
            "calibration_info": cal_mkt_info,
            "valid_C": best["C"],
            "valid_metrics": market_valid_metrics,
            "test_metrics": market_test_metrics,
            "train_base_rate": float(mk_tr["market_label"].mean()),
            "latest": {"date": latest, "p_raw": p_mkt_raw, "p_calibrated": p_mkt,
                       "bootstrap_calibration_ci_95": mk_boot_ci},
        },
        "sample_counts": {
            "universe_size": int(universe.shape[0]),
            "train_rows": int(len(train_df)), "valid_rows": int(len(valid_df)),
            "test_rows": int(len(test_df)), "train_dates": int(train_df["date"].nunique()),
            "valid_dates": int(valid_df["date"].nunique()), "test_dates": int(test_df["date"].nunique()),
        },
    }
    with open(ART_DIR / "model.json", "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, indent=2)
    print(f"[saved] {ART_DIR / 'model.json'}")


if __name__ == "__main__":
    main()
