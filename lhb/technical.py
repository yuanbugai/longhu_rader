"""移动平均线、MACD 与基于最新日K的技术面参考信号。"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
from typing import Any

from . import local_kline, quotes
from .config import now_cn


class TechnicalError(RuntimeError):
    """技术指标暂时不可用。"""


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}
_MA_PERIODS = (5, 10, 20, 30, 60)
_CHART_BARS = 90
_CACHE_TTL = 30.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()


def _request_bytes(url: str, *, referer: str) -> bytes:
    request = urllib.request.Request(url, headers={**_HEADERS, "Referer": referer})
    with urllib.request.urlopen(request, timeout=9) as response:
        return response.read()


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def parse_eastmoney_kline(payload: dict[str, Any], code: str) -> dict[str, Any]:
    data = payload.get("data") or {}
    lines = data.get("klines") or []
    bars: list[dict[str, Any]] = []
    for line in lines:
        parts = str(line).split(",")
        if len(parts) < 3:
            continue
        close = _float(parts[2])
        if close is None:
            continue
        bars.append(
            {
                "date": parts[0],
                "open": _float(parts[1]),
                "close": close,
                "high": _float(parts[3]) if len(parts) > 3 else None,
                "low": _float(parts[4]) if len(parts) > 4 else None,
                "volume": _float(parts[5]) if len(parts) > 5 else None,
            }
        )
    if not bars:
        raise TechnicalError("东方财富没有返回日K数据")
    return {"bars": bars, "source": "东方财富前复权日K", "name": data.get("name") or code}


def parse_tencent_kline(payload: dict[str, Any], symbol: str, code: str) -> dict[str, Any]:
    root = (payload.get("data") or {}).get(symbol) or {}
    lines = root.get("qfqday") or root.get("day") or []
    bars: list[dict[str, Any]] = []
    for row in lines:
        if not isinstance(row, (list, tuple)) or len(row) < 3:
            continue
        close = _float(row[2])
        if close is None:
            continue
        bars.append(
            {
                "date": str(row[0]),
                "open": _float(row[1]),
                "close": close,
                "high": _float(row[3]) if len(row) > 3 else None,
                "low": _float(row[4]) if len(row) > 4 else None,
                "volume": _float(row[5]) if len(row) > 5 else None,
            }
        )
    if not bars:
        raise TechnicalError("腾讯没有返回日K数据")
    return {"bars": bars, "source": "腾讯前复权日K", "name": code}


def fetch_kline(code: str, *, limit: int = 160) -> dict[str, Any]:
    errors: list[str] = []
    try:
        params = {
            "secid": quotes.eastmoney_secid(code),
            "klt": "101",
            "fqt": "1",
            "lmt": str(limit),
            "end": "20500101",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        }
        raw = _request_bytes(
            "https://push2his.eastmoney.com/api/qt/stock/kline/get?"
            + urllib.parse.urlencode(params),
            referer="https://quote.eastmoney.com/",
        )
        return parse_eastmoney_kline(json.loads(raw.decode("utf-8", errors="replace")), code)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"eastmoney: {exc}")
    try:
        symbol = quotes.market_prefix(code) + code
        params = urllib.parse.urlencode(
            {"param": f"{symbol},day,,,{limit},qfq"}
        )
        raw = _request_bytes(
            f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?{params}",
            referer="https://gu.qq.com/",
        )
        return parse_tencent_kline(
            json.loads(raw.decode("utf-8", errors="replace")), symbol, code
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"tencent: {exc}")
    raise TechnicalError("日K行情暂时不可用（" + "；".join(errors[:2]) + "）")


def _ema(values: list[float], period: int) -> list[float]:
    alpha = 2.0 / (period + 1.0)
    result: list[float] = []
    previous = values[0]
    for value in values:
        previous = value * alpha + previous * (1.0 - alpha)
        result.append(previous)
    return result


def _macd_signal(
    dif: list[float], dea: list[float], hist: list[float], dates: list[str]
) -> dict[str, Any]:
    count = len(dif)
    if count < 2:
        return {
            "signal": "样本不足",
            "signal_key": "watch",
            "bias": "中性",
            "state": "insufficient",
            "advice": "日K样本不足，暂无法给出 MACD 参考信号。",
        }
    last_cross: tuple[str, int] | None = None
    for index in range(1, count):
        prev = dif[index - 1] - dea[index - 1]
        current = dif[index] - dea[index]
        if prev <= 0 < current:
            last_cross = ("golden", index)
        elif prev >= 0 > current:
            last_cross = ("death", index)
    latest_dif = dif[-1]
    latest_dea = dea[-1]
    latest_hist = hist[-1]
    previous_hist = hist[-2]
    days_ago = count - 1 - last_cross[1] if last_cross else None
    cross = last_cross[0] if last_cross else "none"

    if latest_dif > latest_dea:
        if cross == "golden" and days_ago is not None and days_ago <= 2:
            state, signal_key, signal, bias = "golden_cross", "buy", "买入信号", "偏多"
            advice = "MACD 金叉，短线偏多；若重新跌破 DEA，则信号失效。"
            if latest_dif < 0:
                advice += " 当前金叉位于零轴下方，属于弱势反弹，宜轻仓谨慎。"
        elif latest_hist > previous_hist:
            state, signal_key, signal, bias = "bullish", "hold", "偏多持有", "偏多"
            advice = "DIF 位于 DEA 上方且柱体继续放大，多头动能占优；跌破 5/10 日线注意减仓。"
        else:
            state, signal_key, signal, bias = "weakening", "watch", "持有观察", "中性偏多"
            advice = "DIF 仍在 DEA 上方，但柱体开始缩短，多头动能减弱；反弹可考虑分批止盈。"
    elif latest_dif < latest_dea:
        if cross == "death" and days_ago is not None and days_ago <= 2:
            state, signal_key, signal, bias = "death_cross", "sell", "卖出信号", "偏空"
            advice = "MACD 死叉，短线偏空；反弹至 DEA 附近承压时注意减仓或规避。"
            if latest_dif > 0:
                advice += " 当前仍在零轴上方，可能属于上涨中的回调。"
        elif latest_hist < previous_hist:
            state, signal_key, signal, bias = "bearish", "sell", "偏空回避", "偏空"
            advice = "MACD 柱体继续向下扩张，空头动能较强；以观望或控制仓位为主。"
        else:
            state, signal_key, signal, bias = "recovering", "watch", "观望", "中性偏空"
            advice = "空头动能有所收敛，但尚未金叉；等待 DIF 上穿 DEA 再考虑介入。"
    else:
        state, signal_key, signal, bias = "neutral", "watch", "观望", "中性"
        advice = "DIF 与 DEA 重合，方向未明；等待新的交叉信号。"

    return {
        "signal": signal,
        "signal_key": signal_key,
        "bias": bias,
        "state": state,
        "advice": advice,
        "cross": cross,
        "cross_label": {"golden": "金叉", "death": "死叉", "none": "暂无"}[cross],
        "cross_date": dates[last_cross[1]] if last_cross else None,
        "cross_days_ago": days_ago,
        "zero_axis": "上方" if latest_dif >= 0 else "下方",
    }


def compute_technical(
    bars: list[dict[str, Any]],
    *,
    current_price: float | None = None,
    current_bar: dict[str, Any] | None = None,
    code: str = "",
    name: str = "",
    source: str = "",
    price_timestamp: str | None = None,
) -> dict[str, Any]:
    clean_bars = [
        bar for bar in bars if isinstance(bar, dict) and bar.get("date") and _float(bar.get("close")) is not None
    ]
    if len(clean_bars) < 35:
        raise TechnicalError("历史日K不足 35 个交易日，无法计算均线和 MACD")
    clean_bars.sort(key=lambda bar: bar["date"])
    closes = [_float(bar["close"]) or 0.0 for bar in clean_bars]
    dates = [str(bar["date"]) for bar in clean_bars]
    price = _float(current_price)
    if price is None or price <= 0:
        price = closes[-1]
    price_series = closes[:]
    if current_price:
        # 若行情日期与最后一根K线相同，用实时价替代其收盘；若更新，则补一根当日K线。
        quote_date = (price_timestamp or "")[:10]
        if quote_date == dates[-1]:
            price_series[-1] = price
            if current_bar:
                merged = dict(clean_bars[-1])
                merged["close"] = price
                for key in ("open", "high", "low", "volume"):
                    value = _float((current_bar or {}).get(key))
                    if value is not None:
                        merged[key] = value
                clean_bars[-1] = merged
        elif quote_date and quote_date > dates[-1]:
            dates.append(quote_date)
            price_series.append(price)
            new_bar: dict[str, Any] = {"date": quote_date, "close": price}
            if current_bar:
                for key in ("open", "high", "low", "volume"):
                    value = _float((current_bar or {}).get(key))
                    if value is not None:
                        new_bar[key] = value
            clean_bars.append(new_bar)

    moving_averages: list[dict[str, Any]] = []
    for period in _MA_PERIODS:
        if len(price_series) < period:
            continue
        value = sum(price_series[-period:]) / period
        distance = (price / value - 1.0) * 100.0
        moving_averages.append(
            {
                "period": period,
                "value": round(value, 3),
                "distance_pct": round(distance, 2),
                "position": "above" if price >= value else "below",
            }
        )
    if not moving_averages:
        raise TechnicalError("历史日K不足，无法计算均线")
    for item in moving_averages:
        item["near"] = abs(item["distance_pct"]) <= 1.5
    nearest = min(moving_averages, key=lambda item: abs(item["distance_pct"]))
    for item in moving_averages:
        item["is_nearest"] = item["period"] == nearest["period"]

    alignment = "样本不足"
    if len(moving_averages) >= 3:
        values = {item["period"]: item["value"] for item in moving_averages}
        keys = sorted(values)
        if all(values[keys[i]] > values[keys[i + 1]] for i in range(len(keys) - 1)):
            alignment = "多头排列"
        elif all(values[keys[i]] < values[keys[i + 1]] for i in range(len(keys) - 1)):
            alignment = "空头排列"
        else:
            alignment = "均线交织"

    if len(price_series) < 35:
        raise TechnicalError("历史日K不足，无法计算 MACD")
    ema12 = _ema(price_series, 12)
    ema26 = _ema(price_series, 26)
    dif = [a - b for a, b in zip(ema12, ema26)]
    dea = _ema(dif, 9)
    hist = [(a - b) * 2.0 for a, b in zip(dif, dea)]
    macd = {
        "dif": round(dif[-1], 3),
        "dea": round(dea[-1], 3),
        "hist": round(hist[-1], 3),
        "prev_hist": round(hist[-2], 3),
        "date": dates[-1],
        "zero_axis": "上方" if dif[-1] >= 0 else "下方",
        **_macd_signal(dif, dea, hist, dates),
    }
    above = [item["period"] for item in moving_averages if item["position"] == "above"]
    below = [item["period"] for item in moving_averages if item["position"] == "below"]
    return {
        "code": code,
        "name": name,
        "as_of": dates[-1],
        "bars": len(clean_bars),
        "current_price": round(price, 3),
        "price_timestamp": price_timestamp,
        "source": source or "日K",
        "moving_averages": moving_averages,
        "nearest": nearest,
        "ma_alignment": alignment,
        "above_periods": above,
        "below_periods": below,
        "macd": macd,
        "chart": _build_chart(clean_bars, price_series),
        "disclaimer": (
            "均线为前复权日K的简单移动平均；MACD 采用标准参数 (12,26,9)。"
            "金叉/死叉等结论为规则化技术解读，指标存在滞后性，不构成投资建议。"
        ),
    }


def _build_chart(
    bars: list[dict[str, Any]],
    closes: list[float],
    *,
    max_bars: int = _CHART_BARS,
) -> dict[str, Any]:
    """日K蜡烛与均线序列，供前端绘制 K 线图。"""
    if not bars:
        return {"bars": [], "ma": {}, "periods": list(_MA_PERIODS)}
    start = max(0, len(bars) - max_bars)
    chart_bars: list[dict[str, Any]] = []
    previous_close: float | None = None
    for index in range(start, len(bars)):
        bar = bars[index]
        close = _float(bar.get("close"))
        if close is None or close <= 0:
            continue
        open_price = _float(bar.get("open"))
        high = _float(bar.get("high"))
        low = _float(bar.get("low"))
        if previous_close is not None and previous_close > 0:
            if open_price is None or open_price <= 0:
                open_price = previous_close
            if high is None or high <= 0:
                high = max(open_price, close, previous_close)
            if low is None or low <= 0:
                low = min(open_price, close, previous_close)
        else:
            open_price = open_price if open_price and open_price > 0 else close
            high = high if high and high > 0 else max(open_price, close)
            low = low if low and low > 0 else min(open_price, close)
        high = max(high, open_price, close)
        low = min(low, open_price, close)
        chart_bars.append(
            {
                "date": str(bar.get("date")),
                "open": round(open_price, 3),
                "high": round(high, 3),
                "low": round(low, 3),
                "close": round(close, 3),
                "volume": _float(bar.get("volume")),
            }
        )
        previous_close = close

    ma: dict[str, list[float | None]] = {}
    for period in _MA_PERIODS:
        series: list[float | None] = []
        for index in range(start, start + len(chart_bars)):
            if index + 1 < period:
                series.append(None)
                continue
            window = closes[index + 1 - period : index + 1]
            series.append(round(sum(window) / period, 3) if window else None)
        ma[str(period)] = series
    return {
        "bars": chart_bars,
        "ma": ma,
        "periods": list(_MA_PERIODS),
        "start": chart_bars[0]["date"] if chart_bars else None,
        "end": chart_bars[-1]["date"] if chart_bars else None,
    }


def fetch_technical(code: str, *, name: str = "") -> dict[str, Any]:
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise TechnicalError("股票代码格式不正确")
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(code)
        if cached and now - cached[0] < _CACHE_TTL:
            return dict(cached[1])

    kline = local_kline.load_bars(code, require_fresh=True)
    if kline is None:
        try:
            kline = fetch_kline(code)
        except TechnicalError:
            kline = local_kline.load_bars(code, require_fresh=False)
            if kline is None:
                raise
    quote: dict[str, Any] | None = None
    try:
        quote = quotes.fetch_quote(code)
    except Exception:  # noqa: BLE001
        quote = None
    price = _float((quote or {}).get("price"))
    current_bar = None
    if quote and price:
        current_bar = {
            "open": _float(quote.get("open")),
            "high": _float(quote.get("high")),
            "low": _float(quote.get("low")),
            "volume": _float(quote.get("volume")),
        }
    technical = compute_technical(
        kline["bars"],
        current_price=price,
        current_bar=current_bar,
        code=code,
        name=name or str(kline.get("name") or code),
        source=str(kline.get("source") or "日K"),
        price_timestamp=str((quote or {}).get("timestamp") or "") or None,
    )
    technical["quote_source"] = (quote or {}).get("source")
    technical["is_stale_quote"] = bool((quote or {}).get("is_stale"))
    technical["as_of"] = technical["as_of"]
    technical["generated_at"] = now_cn().isoformat(timespec="seconds")
    with _cache_lock:
        _cache[code] = (time.monotonic(), technical)
    return dict(technical)
