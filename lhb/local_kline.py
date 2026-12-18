"""Local daily K-line fallback for the technical-indicator panel.

The research/probability worker already maintains daily K-lines for the
research pool and the current Longhu stock coverage. Reuse that local cache
instead of depending on an external K-line endpoint for every page view. The
worker's live-state file is preferred while it is being refreshed; the bundled
research files are the fallback.
"""

from __future__ import annotations

import csv
import gzip
import threading
import time
from pathlib import Path
from typing import Any

from . import config

_ROOT = config.APP_DIR / "research" / "probability"
_STATIC_PATHS = (
    _ROOT / "data" / "klines.csv.gz",
    _ROOT / "data" / "live_extra_klines.csv.gz",
)
_LIVE_PATH = _ROOT / "live_state" / "klines_live.csv.gz"
_LIVE_FRESH_SECONDS = 300.0
_MAX_BARS = 220
_catalog_cache: dict[str, tuple[tuple, dict[str, list[dict[str, Any]]]]] = {}
_catalog_lock = threading.Lock()


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _read_files(paths: tuple[Path, ...]) -> dict[str, list[dict[str, Any]]]:
    catalog: dict[str, list[dict[str, Any]]] = {}
    for path in paths:
        try:
            with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    code = str(row.get("code") or "").strip().zfill(6)
                    date = str(row.get("date") or "").strip()
                    close = _float(row.get("close"))
                    if not code or not date or close is None or close <= 0:
                        continue
                    catalog.setdefault(code, []).append(
                        {
                            "date": date,
                            "open": _float(row.get("open")),
                            "high": _float(row.get("high")),
                            "low": _float(row.get("low")),
                            "close": close,
                            "volume": _float(row.get("volume")),
                        }
                    )
        except Exception:  # noqa: BLE001
            continue
    for code, bars in list(catalog.items()):
        bars.sort(key=lambda item: item["date"])
        deduped: list[dict[str, Any]] = []
        for bar in bars:
            if deduped and deduped[-1]["date"] == bar["date"]:
                deduped[-1] = bar
            else:
                deduped.append(bar)
        catalog[code] = deduped[-_MAX_BARS:]
    return catalog


def _catalog(kind: str, paths: tuple[Path, ...]) -> dict[str, list[dict[str, Any]]]:
    existing = []
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            continue
        existing.append((str(path), stat.st_mtime_ns, stat.st_size))
    if not existing:
        return {}
    signature = tuple(existing)
    with _catalog_lock:
        cached = _catalog_cache.get(kind)
        if cached and cached[0] == signature:
            return cached[1]
        catalog = _read_files(paths)
        _catalog_cache[kind] = (signature, catalog)
        return catalog


def _live_fresh() -> bool:
    try:
        age = time.time() - _LIVE_PATH.stat().st_mtime
    except OSError:
        return False
    return 0 <= age <= _LIVE_FRESH_SECONDS


def _bars_for(
    code: str, kind: str, paths: tuple[Path, ...], source: str
) -> dict[str, Any] | None:
    bars = _catalog(kind, paths).get(code)
    if not bars:
        return None
    return {"bars": list(bars), "source": source}


def load_bars(
    code: str, *, require_fresh: bool = False, limit: int = 160
) -> dict[str, Any] | None:
    """Return daily bars for ``code`` or None.

    ``require_fresh=True`` is used before calling an external endpoint and only
    accepts the worker's fresh live-state. The fallback path accepts either the
    worker cache or the bundled research files.
    """
    code = str(code or "").strip().zfill(6)
    if not code.isdigit():
        return None
    if require_fresh:
        if not _live_fresh():
            return None
        result = _bars_for(code, "live", (_LIVE_PATH,), "本机实时K线缓存")
        if result:
            result["bars"] = result["bars"][-limit:]
            return result
        result = _bars_for(code, "static", _STATIC_PATHS, "本机研究K线缓存")
        if result:
            result["bars"] = result["bars"][-limit:]
        return result
    # Fallback after an external failure: prefer the more complete worker cache,
    # then the bundled research/coverage files.
    result = _bars_for(code, "live", (_LIVE_PATH,), "本机实时K线缓存")
    if result:
        result["bars"] = result["bars"][-limit:]
        return result
    result = _bars_for(code, "static", _STATIC_PATHS, "本机研究K线缓存")
    if result:
        result["bars"] = result["bars"][-limit:]
    return result


def reset_cache() -> None:
    """Test helper: drop all parsed K-line caches."""
    with _catalog_lock:
        _catalog_cache.clear()
