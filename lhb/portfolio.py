"""Local user holdings and portfolio analysis."""

from __future__ import annotations

import json
import math
import os
import re
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import config, fundflow, holdings_review, quotes, technical, trade_signals
from .config import now_cn


class PortfolioError(RuntimeError):
    """Holdings file or user input is invalid."""


MAX_HOLDINGS = 60
FLOW_WORKERS = 6
STORE_VERSION = 1
_store_lock = threading.RLock()
SEARCH_URL = "https://smartbox.gtimg.cn/s3/"
SEARCH_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://gu.qq.com/",
    "Accept": "*/*",
}
SOURCE = "腾讯证券实时行情 + 新浪财经资金流向 + 日K技术指标"
DISCLAIMER = (
    "持有判断由盘中形态、主力资金流与技术指标规则化生成，只用于研究参考，"
    "不构成投资建议。"
)


def _now() -> str:
    return now_cn().isoformat(timespec="seconds")


def _path() -> Path:
    return Path(config.HOLDINGS_PATH)


def _empty_store() -> dict[str, Any]:
    return {"version": STORE_VERSION, "updated_at": None, "holdings": []}


def _opt_float(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _validate_code(code: Any) -> str:
    text = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", text):
        raise PortfolioError("股票代码应为 6 位数字")
    return text


def _parse_quantity(value: Any) -> int | None:
    if value is None or value == "" or value == "-":
        return None
    if isinstance(value, bool):
        raise PortfolioError("持仓数量应为正整数")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise PortfolioError("持仓数量应为正整数") from exc
    if not math.isfinite(number) or number <= 0:
        raise PortfolioError("持仓数量应大于 0")
    if abs(number - round(number)) > 1e-6:
        raise PortfolioError("持仓数量应为整数股")
    quantity = int(round(number))
    if quantity > 10_000_000_000:
        raise PortfolioError("持仓数量过大")
    return quantity


def search_stocks(query: Any, limit: int = 10) -> dict[str, Any]:
    """Search A-share stocks by name, pinyin or code via Tencent Smartbox."""
    clean = str(query or "").strip()
    empty = {"query": clean, "items": []}
    if not clean:
        return empty
    if len(clean) > 24:
        clean = clean[:24]
    limit = max(1, min(20, int(limit or 10)))
    params = urllib.parse.urlencode({"v": "2", "q": clean, "t": "all"})
    request = urllib.request.Request(f"{SEARCH_URL}?{params}", headers=SEARCH_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=6.0) as response:
            raw = response.read().decode("ascii", errors="replace")
    except Exception as exc:  # noqa: BLE001
        raise PortfolioError("股票搜索暂时不可用，请稍后重试") from exc
    match = re.search(r'v_hint="([^"]*)"', raw)
    hint = match.group(1) if match else ""
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for part in hint.split("^"):
        fields = part.split("~")
        if len(fields) < 5:
            continue
        market, code, escaped_name, pinyin, kind = [field.strip() for field in fields[:5]]
        if market not in {"sh", "sz", "bj"} or not re.fullmatch(r"\d{6}", code):
            continue
        if not kind.startswith("GP-A") or code in seen:
            continue
        try:
            name = json.loads(f'"{escaped_name}"')
        except ValueError:
            name = escaped_name
        if not name:
            continue
        seen.add(code)
        items.append(
            {
                "code": code,
                "name": str(name),
                "market": market,
                "type": kind,
                "pinyin": pinyin.lower(),
            }
        )
        if len(items) >= limit:
            break
    return {"query": clean, "items": items}


def _parse_cost(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    if isinstance(value, bool):
        raise PortfolioError("成本价应为大于 0 的数字")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise PortfolioError("成本价应为大于 0 的数字") from exc
    if not math.isfinite(number) or number <= 0:
        raise PortfolioError("成本价应大于 0")
    cost = round(number, 4)
    if cost <= 0:
        raise PortfolioError("成本价应大于 0")
    if cost > 1_000_000:
        raise PortfolioError("成本价过大")
    return cost


def _normalize_entry(entry: Any) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise PortfolioError("持仓文件中有无效记录")
    try:
        code = _validate_code(entry.get("code"))
        quantity = _parse_quantity(entry.get("quantity"))
        cost = _parse_cost(entry.get("cost"))
    except PortfolioError as exc:
        raise PortfolioError(f"持仓文件中有无效记录：{exc}") from exc
    created_at = entry.get("created_at") if isinstance(entry.get("created_at"), str) else None
    updated_at = entry.get("updated_at") if isinstance(entry.get("updated_at"), str) else None
    name = entry.get("name").strip() if isinstance(entry.get("name"), str) and entry.get("name").strip() else None
    return {
        "code": code,
        "name": name,
        "quantity": quantity,
        "cost": cost,
        "created_at": created_at or updated_at or _now(),
        "updated_at": updated_at or created_at or _now(),
    }


def _load_store_unlocked() -> dict[str, Any]:
    path = _path()
    if not path.exists():
        return _empty_store()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PortfolioError("持仓文件无法读取，请检查 data/holdings.json") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("holdings"), list):
        raise PortfolioError("持仓文件格式异常，请检查 data/holdings.json")
    holdings = [_normalize_entry(entry) for entry in payload["holdings"]]
    if len(holdings) > MAX_HOLDINGS:
        raise PortfolioError(f"持仓文件中的记录超过 {MAX_HOLDINGS} 条")
    return {
        "version": STORE_VERSION,
        "updated_at": payload.get("updated_at") if isinstance(payload.get("updated_at"), str) else None,
        "holdings": holdings,
    }


def _write_store_unlocked(store: dict[str, Any]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(
        json.dumps(store, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temp_path, path)


def list_holdings() -> list[dict[str, Any]]:
    with _store_lock:
        store = _load_store_unlocked()
    return [dict(item) for item in sorted(store["holdings"], key=lambda item: item["code"])]


def upsert_holding(
    code: Any, quantity: Any = None, cost: Any = None, name: Any = None
) -> dict[str, Any]:
    clean_code = _validate_code(code)
    clean_cost = _parse_cost(cost)
    clean_name = str(name).strip() if name is not None and str(name).strip() else None
    stamp = _now()
    with _store_lock:
        store = _load_store_unlocked()
        existing = next((item for item in store["holdings"] if item["code"] == clean_code), None)
        clean_quantity = _parse_quantity(quantity)
        if existing is not None and clean_quantity is None:
            clean_quantity = existing.get("quantity")
        if existing is None:
            if len(store["holdings"]) >= MAX_HOLDINGS:
                raise PortfolioError(f"最多保存 {MAX_HOLDINGS} 条持仓")
            existing = {
                "code": clean_code,
                "name": clean_name,
                "quantity": clean_quantity,
                "cost": clean_cost,
                "created_at": stamp,
                "updated_at": stamp,
            }
            store["holdings"].append(existing)
            created = True
        else:
            if clean_name is not None:
                existing["name"] = clean_name
            if clean_quantity is not None:
                existing["quantity"] = clean_quantity
            if clean_cost is not None:
                existing["cost"] = clean_cost
            existing["updated_at"] = stamp
            created = False
        store["version"] = STORE_VERSION
        store["updated_at"] = stamp
        _write_store_unlocked(store)
    return {"created": created, "holding": dict(existing)}


def delete_holding(code: Any) -> bool:
    clean_code = _validate_code(code)
    with _store_lock:
        store = _load_store_unlocked()
        before = len(store["holdings"])
        store["holdings"] = [item for item in store["holdings"] if item["code"] != clean_code]
        if len(store["holdings"]) == before:
            return False
        store["updated_at"] = _now()
        _write_store_unlocked(store)
    return True


def upsert_many(items: Any, *, replace: bool = False) -> dict[str, Any]:
    if not isinstance(items, list) or not items:
        raise PortfolioError("没有可同步的持仓")
    if len(items) > MAX_HOLDINGS:
        raise PortfolioError(f"一次最多同步 {MAX_HOLDINGS} 条持仓")
    stamp = _now()
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise PortfolioError(f"第 {index} 条持仓格式不正确")
        try:
            code = _validate_code(item.get("code"))
            quantity = _parse_quantity(item.get("quantity"))
            cost = _parse_cost(item.get("cost"))
        except PortfolioError as exc:
            raise PortfolioError(f"第 {index} 条：{exc}") from exc
        if code in seen:
            raise PortfolioError(f"第 {index} 条：股票 {code} 重复")
        seen.add(code)
        raw_name = item.get("name")
        name = str(raw_name).strip() if isinstance(raw_name, str) and raw_name.strip() else None
        normalized.append({"code": code, "name": name, "quantity": quantity, "cost": cost})
    with _store_lock:
        store = _load_store_unlocked()
        existing = {item["code"]: item for item in store["holdings"]}
        if replace:
            retained = []
            created = 0
            updated = 0
            for entry in normalized:
                old = existing.get(entry["code"])
                if old is None:
                    created += 1
                    created_at = stamp
                else:
                    updated += 1
                    created_at = old.get("created_at") or stamp
                retained.append(
                    {
                        "code": entry["code"],
                        "name": entry["name"] if entry["name"] is not None else (old or {}).get("name"),
                        "quantity": entry["quantity"] if entry["quantity"] is not None else (old or {}).get("quantity"),
                        "cost": entry["cost"] if entry["cost"] is not None else (old or {}).get("cost"),
                        "created_at": created_at,
                        "updated_at": stamp,
                    }
                )
            deleted = len(set(existing) - seen)
            store["holdings"] = retained
        else:
            by_code = {entry["code"]: entry for entry in store["holdings"]}
            created = 0
            updated = 0
            for entry in normalized:
                old = by_code.get(entry["code"])
                if old is None:
                    created += 1
                    by_code[entry["code"]] = {
                        "code": entry["code"],
                        "name": entry["name"],
                        "quantity": entry["quantity"],
                        "cost": entry["cost"],
                        "created_at": stamp,
                        "updated_at": stamp,
                    }
                else:
                    updated += 1
                    if entry["name"] is not None:
                        old["name"] = entry["name"]
                    if entry["quantity"] is not None:
                        old["quantity"] = entry["quantity"]
                    if entry["cost"] is not None:
                        old["cost"] = entry["cost"]
                    old["updated_at"] = stamp
            store["holdings"] = list(by_code.values())
            deleted = 0
        store["version"] = STORE_VERSION
        store["updated_at"] = stamp
        _write_store_unlocked(store)
        total = len(store["holdings"])
    return {
        "created": created,
        "updated": updated,
        "deleted": deleted,
        "mode": "replace" if replace else "merge",
        "count": total,
    }


def _technical_summary(technical_data: dict[str, Any] | None) -> dict[str, Any] | None:
    if not technical_data:
        return None
    macd = technical_data.get("macd") or {}
    averages = [
        {
            "period": item.get("period"),
            "value": item.get("value"),
            "position": item.get("position"),
        }
        for item in technical_data.get("moving_averages") or []
        if item.get("period") in {5, 10}
    ]
    ma20 = next(
        (
            item
            for item in technical_data.get("moving_averages") or []
            if item.get("period") == 20
        ),
        None,
    )
    return {
        "as_of": technical_data.get("as_of"),
        "current_price": technical_data.get("current_price"),
        "is_stale_quote": bool(technical_data.get("is_stale_quote")),
        "ma_alignment": technical_data.get("ma_alignment"),
        "macd_signal": macd.get("signal"),
        "macd_signal_key": macd.get("signal_key"),
        "macd_hist": macd.get("hist"),
        "moving_averages": averages,
        "ma20": ma20.get("value") if ma20 else None,
        "ma20_position": ma20.get("position") if ma20 else None,
        "ma20_distance_pct": ma20.get("distance_pct") if ma20 else None,
    }


def _empty_analysis() -> dict[str, Any]:
    return {
        "generated_at": _now(),
        "items": [],
        "quote_count": 0,
        "priced_count": 0,
        "unpriced_count": 0,
        "quote_error": None,
        "flow_failure_count": 0,
        "technical_failure_count": 0,
        "summary": {
            "count": 0,
            "market_value": 0.0,
            "cost": 0.0,
            "pnl": 0.0,
            "pnl_pct": None,
            "today_pnl": 0.0,
            "today_pct": None,
            "winners": 0,
            "losers": 0,
            "flat": 0,
            "top1_weight_pct": 0.0,
            "top3_weight_pct": 0.0,
            "review_counts": {"hold": 0, "watch": 0, "caution": 0, "exit": 0},
        },
        "analysis": {
            "observations": ["还没有录入持仓，点击“添加持仓”开始记录。"],
            "largest": None,
            "best": None,
            "worst": None,
            "sell_names": [],
            "buy_names": [],
            "hold_names": [],
            "watch_names": [],
            "caution_names": [],
            "exit_names": [],
        },
        "source": SOURCE,
        "disclaimer": DISCLAIMER,
    }


def analyze_holdings() -> dict[str, Any]:
    holdings = list_holdings()
    if not holdings:
        return _empty_analysis()
    stamp = _now()
    codes = [item["code"] for item in holdings]
    quote_error: str | None = None
    try:
        quote_map = quotes.fetch_quotes(codes)
    except Exception as exc:  # noqa: BLE001
        quote_map = {}
        quote_error = str(exc) or "实时行情暂时不可用"
    if not quote_map and not quote_error:
        quote_error = "没有取到持仓的实时行情"

    quoted_codes = [
        code
        for code in codes
        if quote_map.get(code) and _opt_float(quote_map[code].get("price"))
    ]
    flow_days: dict[str, dict[str, Any]] = {}
    technical_map: dict[str, dict[str, Any]] = {}
    flow_failure_count = 0
    technical_failure_count = 0

    def load_flow(code: str) -> tuple[str, dict[str, Any] | None, str | None]:
        try:
            day = fundflow.fetch_intraday_fund_flow(code, quote=quote_map.get(code))
            return code, day, None
        except Exception as exc:  # noqa: BLE001
            return code, None, str(exc) or "资金流向暂不可用"

    def load_technical(code: str) -> tuple[str, dict[str, Any] | None, str | None]:
        try:
            name = str((quote_map.get(code) or {}).get("name") or code)
            return code, technical.fetch_technical(code, name=name), None
        except Exception as exc:  # noqa: BLE001
            return code, None, str(exc) or "技术指标暂不可用"

    if quoted_codes:
        with ThreadPoolExecutor(max_workers=min(FLOW_WORKERS, len(quoted_codes))) as pool:
            flow_futures = [pool.submit(load_flow, code) for code in quoted_codes]
            tech_futures = [pool.submit(load_technical, code) for code in quoted_codes]
            flow_results = [future.result() for future in flow_futures]
            tech_results = [future.result() for future in tech_futures]
        for code, day, error in flow_results:
            if error or not day:
                flow_failure_count += 1
                continue
            flow_days[code] = day
        for code, technical_data, error in tech_results:
            if error or not technical_data:
                technical_failure_count += 1
                continue
            technical_map[code] = technical_data

    items: list[dict[str, Any]] = []
    for entry in holdings:
        code = entry["code"]
        quantity = entry.get("quantity")
        cost = _opt_float(entry.get("cost"))
        quote = quote_map.get(code)
        price = _opt_float(quote.get("price")) if quote else None
        prev_close = _opt_float(quote.get("prev_close")) if quote else None
        low = _opt_float(quote.get("low")) if quote else None
        cost_value = (
            round(quantity * cost, 2)
            if quantity is not None and cost is not None
            else None
        )
        quote_available = bool(price and price > 0)
        if quantity is None:
            market_value = None
            pnl = None
            pnl_pct = None
            today_pnl = None
            today_pct = None
        elif quote_available:
            market_value = round(quantity * price, 2)
            pnl = round(market_value - cost_value, 2) if cost_value is not None else None
            pnl_pct = round(pnl / cost_value * 100.0, 2) if pnl is not None and cost_value else None
            today_pnl = round(quantity * (price - prev_close), 2) if prev_close else None
            today_pct = round((price / prev_close - 1.0) * 100.0, 2) if prev_close else None
        else:
            market_value = cost_value if cost_value is not None else 0.0
            pnl = 0.0 if cost_value is not None else None
            pnl_pct = None
            today_pnl = None
            today_pct = None

        day = flow_days.get(code)
        main_net = _opt_float(day.get("main_net")) if day else None
        evaluation = trade_signals.evaluate_position(quote, main_net) if quote_available else None
        metrics = evaluation.get("metrics") if evaluation else {}
        signal = evaluation.get("signal") if evaluation else None
        structure = evaluation.get("structure") if evaluation else None
        main_net_ratio = evaluation.get("main_net_ratio") if evaluation else None
        tech_summary = _technical_summary(technical_map.get(code))
        item = {
            "code": code,
            "name": str((quote or {}).get("name") or entry.get("name") or code),
            "quantity": quantity,
            "cost": cost,
            "cost_value": cost_value,
            "market_value": market_value,
            "price": round(price, 3) if price is not None else None,
            "prev_close": round(prev_close, 3) if prev_close is not None else None,
            "change_pct": round((price / prev_close - 1.0) * 100.0, 2)
            if price and prev_close
            else None,
            "high": round(metrics["high"], 3) if metrics else None,
            "low": round(low, 3) if low is not None else None,
            "average_price": round(metrics["average_price"], 3)
            if metrics and metrics.get("average_price") is not None
            else None,
            "high_gain_pct": round(metrics["high_gain_pct"], 2) if metrics else None,
            "pullback_pct": round(metrics["pullback_pct"], 2) if metrics else None,
            "below_average_pct": round(metrics["below_average_pct"], 2)
            if metrics and metrics.get("below_average_pct") is not None
            else None,
            "is_limit_up": bool(metrics.get("is_limit_up")) if metrics else False,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "today_pnl": today_pnl,
            "today_pct": today_pct,
            "weight_pct": 0.0,
            "quote_available": quote_available,
            "quote_stale": bool(quote and quote.get("is_stale")),
            "quote_timestamp": (quote or {}).get("timestamp") or "",
            "main_net": round(main_net, 2) if main_net is not None else None,
            "main_net_ratio": round(main_net_ratio, 3) if main_net_ratio is not None else None,
            "structure": structure,
            "signal": signal,
            "technical": tech_summary,
            "updated_at": entry.get("updated_at"),
        }
        item["review"] = holdings_review.evaluate_holding(item, tech_summary)
        items.append(item)

    total_market_value = round(sum(item["market_value"] or 0.0 for item in items), 2)
    total_cost = round(sum(item["cost_value"] or 0.0 for item in items), 2)
    total_pnl = round(sum(item["pnl"] or 0.0 for item in items), 2)
    total_pnl_pct = round(total_pnl / total_cost * 100.0, 2) if total_cost > 0 else None
    priced_items = [item for item in items if item["quote_available"]]
    today_pnl = round(sum(item["today_pnl"] for item in priced_items if item["today_pnl"] is not None), 2)
    today_base = sum(
        item["quantity"] * item["prev_close"]
        for item in priced_items
        if item["quantity"] is not None and item["prev_close"] is not None
    )
    today_pct = round(today_pnl / today_base * 100.0, 2) if today_base > 0 else None
    for item in items:
        item["weight_pct"] = round(item["market_value"] / total_market_value * 100.0, 2) if total_market_value and item["market_value"] is not None else 0.0
    winners = sum(1 for item in items if item["pnl"] is not None and item["pnl"] > 0.005)
    losers = sum(1 for item in items if item["pnl"] is not None and item["pnl"] < -0.005)
    flat = len(items) - winners - losers
    ranked = sorted(items, key=lambda item: item["weight_pct"], reverse=True)
    top1 = ranked[0] if ranked else None
    top3_weight = round(sum(item["weight_pct"] for item in ranked[:3]), 2)
    sell_items = [item for item in items if item["signal"] == "sell"]
    buy_items = [item for item in items if item["signal"] == "buy"]
    priced_pnl_items = [item for item in items if item["pnl_pct"] is not None]
    best = max(priced_pnl_items, key=lambda item: item["pnl_pct"], default=None)
    worst = min(priced_pnl_items, key=lambda item: item["pnl_pct"], default=None)
    review_counts = {
        key: sum(1 for item in items if item["review"]["key"] == key)
        for key in ("hold", "watch", "caution", "exit")
    }
    by_review = {
        key: [item for item in items if item["review"]["key"] == key]
        for key in ("hold", "watch", "caution", "exit")
    }
    items.sort(key=lambda item: (item["review"]["score"], -item["weight_pct"]))

    observations: list[str] = []
    unpriced_count = len(items) - len(priced_items)
    if quote_error:
        observations.append("实时行情暂时不可用，持有判断暂时只能参考日K技术指标。")
    elif unpriced_count:
        observations.append(f"{unpriced_count} 只持仓暂无实时行情，持有判断未包含盘中信号。")
    if flow_failure_count:
        observations.append(f"{flow_failure_count} 只持仓的主力资金流暂不可用，相关判断未体现资金流。")
    if technical_failure_count:
        observations.append(f"{technical_failure_count} 只持仓的技术指标暂不可用，持有判断主要参考盘中信号。")
    if items:
        observations.append(
            f"继续持有 {review_counts['hold']} 只、持有观察 {review_counts['watch']} 只、"
            f"谨慎持有 {review_counts['caution']} 只、考虑退出 {review_counts['exit']} 只。"
        )
        risk_items = [item for item in items if item["review"]["key"] in ("caution", "exit")]
        if risk_items:
            names = "、".join(
                f"{item['name']}（{item['review']['label']}）" for item in risk_items[:4]
            )
            observations.append(f"优先留意：{names}。")
        strong_items = by_review["hold"][:4]
        if strong_items:
            names = "、".join(item["name"] for item in strong_items)
            observations.append(f"信号偏强：{names}。")
        if sell_items:
            names = "、".join(item["name"] for item in sell_items[:4])
            observations.append(f"{names} 出现卖出提示：冲高回落且主力资金净流出。")

    return {
        "generated_at": stamp,
        "items": items,
        "quote_count": len(quote_map),
        "priced_count": len(priced_items),
        "unpriced_count": unpriced_count,
        "quote_error": quote_error,
        "flow_failure_count": flow_failure_count,
        "technical_failure_count": technical_failure_count,
        "summary": {
            "count": len(items),
            "market_value": total_market_value,
            "cost": total_cost,
            "pnl": total_pnl,
            "pnl_pct": total_pnl_pct,
            "today_pnl": today_pnl,
            "today_pct": today_pct,
            "winners": winners,
            "losers": losers,
            "flat": flat,
            "top1_weight_pct": round(top1["weight_pct"], 2) if top1 else 0.0,
            "top3_weight_pct": top3_weight,
            "review_counts": review_counts,
        },
        "analysis": {
            "observations": observations[:8],
            "largest": {"code": top1["code"], "name": top1["name"], "weight_pct": top1["weight_pct"]}
            if top1
            else None,
            "best": {"code": best["code"], "name": best["name"], "pnl_pct": best["pnl_pct"]} if best else None,
            "worst": {"code": worst["code"], "name": worst["name"], "pnl_pct": worst["pnl_pct"]}
            if worst
            else None,
            "sell_names": [item["name"] for item in sell_items],
            "buy_names": [item["name"] for item in buy_items],
            "hold_names": [item["name"] for item in by_review["hold"]],
            "watch_names": [item["name"] for item in by_review["watch"]],
            "caution_names": [item["name"] for item in by_review["caution"]],
            "exit_names": [item["name"] for item in by_review["exit"]],
        },
        "source": SOURCE,
        "disclaimer": DISCLAIMER,
    }
