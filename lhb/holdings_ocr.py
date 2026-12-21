"""Screenshot -> holdings candidates using the local Windows OCR engine.

The image stays on the local machine. OCR is performed by Windows.Media.Ocr
through Windows PowerShell, then the returned word boxes are grouped into
rows/cells to pick out stock codes, quantities, and cost columns.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from . import quotes


class HoldingsOcrError(RuntimeError):
    """Screenshot OCR failed or is unavailable."""


MAX_IMAGE_BYTES = 15_000_000
MAX_CANDIDATES = 60

_PS_SCRIPT = r"""param(
    [Parameter(Mandatory = $true)][string]$ImagePath,
    [Parameter(Mandatory = $true)][string]$OutputPath
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]

$asTaskGeneric = (
    [System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object {
            $_.Name -eq "AsTask" -and
            $_.GetParameters().Count -eq 1 -and
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
        }
)[0]

function Await-Operation($operation, [Type]$resultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($resultType)
    $netTask = $asTask.Invoke($null, @($operation))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

$netStream = [System.IO.File]::OpenRead($ImagePath)
$stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($netStream)
$decoder = Await-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$languages = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
$language = $languages | Where-Object { $_.LanguageTag -like "zh-Hans*" } | Select-Object -First 1
if (-not $language) { $language = $languages | Select-Object -First 1 }
if (-not $language) { throw "Windows OCR has no available language pack" }
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language)
if (-not $engine) { throw "Windows OCR engine initialization failed" }
$result = Await-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])

$lines = @()
foreach ($line in $result.Lines) {
    $words = @()
    foreach ($word in $line.Words) {
        $rect = $word.BoundingRect
        $words += [pscustomobject]@{
            text = $word.Text
            x = [double]$rect.X
            y = [double]$rect.Y
            width = [double]$rect.Width
            height = [double]$rect.Height
        }
    }
    $lines += [pscustomobject]@{
        text = $line.Text
        words = $words
    }
}
$payload = [pscustomobject]@{
    language = $language.LanguageTag
    width = $decoder.PixelWidth
    height = $decoder.PixelHeight
    lines = $lines
}
$json = $payload | ConvertTo-Json -Depth 6 -Compress
[System.IO.File]::WriteAllText($OutputPath, $json, [System.Text.UTF8Encoding]::new($false))
$stream.Dispose()
$netStream.Dispose()
$bitmap.Dispose()
"""


def _normalize(text: Any) -> str:
    normalized = unicodedata.normalize("NFKC", str(text or "")).strip()
    for dot in ("·", "•", "‧", "∙", "⋅"):
        normalized = normalized.replace(dot, ".")
    return normalized


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _opt_float(value: Any) -> float | None:
    if value is None or value == "" or value == "-":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _payload_words(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for line in lines:
        for word in line.get("words") or []:
            text = _normalize(word.get("text"))
            if not text:
                continue
            try:
                x = float(word.get("x") or 0)
                y = float(word.get("y") or 0)
                width = float(word.get("width") or 0)
                height = float(word.get("height") or 0)
            except (TypeError, ValueError):
                continue
            if width <= 0 or height <= 0:
                continue
            words.append(
                {
                    "text": text,
                    "x": x,
                    "y": y,
                    "width": width,
                    "height": height,
                    "cx": x + width / 2.0,
                    "cy": y + height / 2.0,
                }
            )
    words.sort(key=lambda item: (item["cy"], item["x"]))
    return words


def _word_rows(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    words = _payload_words(lines)
    rows: list[dict[str, Any]] = []
    for word in words:
        if rows:
            row = rows[-1]
            threshold = max(8.0, _median(row["heights"]) * 0.75)
            if abs(word["cy"] - row["cy"]) <= threshold:
                row["words"].append(word)
                row["heights"].append(word["height"])
                row["cy"] = _median([item["cy"] for item in row["words"]])
                continue
        rows.append({"words": [word], "heights": [word["height"]], "cy": word["cy"]})
    for row in rows:
        row["words"].sort(key=lambda item: item["x"])
        row["height"] = _median(row["heights"])
    return rows


def _group_cells(words: list[dict[str, Any]], row_height: float) -> list[dict[str, Any]]:
    ordered = sorted(words, key=lambda item: item["x"])
    if not ordered:
        return []
    gap_threshold = max(6.0, row_height * 0.7)
    cells: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for word in ordered:
        if current:
            previous = current[-1]
            if word["x"] - (previous["x"] + previous["width"]) > gap_threshold:
                cells.append(current)
                current = []
        current.append(word)
    if current:
        cells.append(current)
    result: list[dict[str, Any]] = []
    for group in cells:
        left = group[0]["x"]
        right = max(item["x"] + item["width"] for item in group)
        result.append(
            {
                "text": _normalize("".join(item["text"] for item in group)),
                "x0": left,
                "x1": right,
                "cx": (left + right) / 2.0,
            }
        )
    return result


_HEADER_FIELDS = (
    ("market_value", ("总市值", "流通市值", "市值")),
    ("pnl", ("盈亏", "浮盈", "收益")),
    ("price", ("现价", "市价", "最新价", "最新")),
    ("cost", ("成本",)),
    ("available", ("可用", "可卖")),
    ("quantity", ("持仓数量", "持仓", "数量", "股数", "持股")),
    ("stock", ("股票", "名称", "证券")),
    ("pct", ("涨跌幅", "涨幅", "跌幅", "涨跌")),
)


def _header_field(text: str) -> str | None:
    compact = re.sub(r"\s+", "", _normalize(text))
    if "持仓/可用" in compact:
        return "quantity"
    if "成本/现价" in compact:
        return "cost"
    for field, keywords in _HEADER_FIELDS:
        if any(keyword in compact for keyword in keywords):
            return field
    return None


_NUMBER_PART_RE = re.compile(r"^[+\-]?[\d,]+(?:\.\d+)?%?$")
_NUMBER_PARTS = {".", ",", "%", "+", "-"}


def _is_number_word(text: str) -> bool:
    return bool(_NUMBER_PART_RE.fullmatch(text)) or text in _NUMBER_PARTS


def _numeric_tokens(words: list[dict[str, Any]], row_height: float) -> list[dict[str, Any]]:
    ordered = sorted(words, key=lambda item: item["x"])
    gap_threshold = max(3.0, row_height * 0.35)
    groups: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for word in ordered:
        if not _is_number_word(word["text"]):
            if current:
                groups.append(current)
                current = []
            continue
        if current:
            previous = current[-1]
            if word["x"] - (previous["x"] + previous["width"]) > gap_threshold:
                groups.append(current)
                current = []
        current.append(word)
    if current:
        groups.append(current)
    tokens: list[dict[str, Any]] = []
    for group in groups:
        raw = _normalize("".join(item["text"] for item in group)).replace(" ", "")
        if not re.search(r"\d", raw):
            continue
        percent = raw.endswith("%")
        core = raw[:-1] if percent else raw
        comma_decimal = None
        if not percent and re.fullmatch(r"[+\-]?\d+,\d{2,6}", core):
            try:
                comma_decimal = float(core.replace(",", "."))
            except ValueError:
                comma_decimal = None
        core = core.replace(",", "")
        try:
            value = float(core)
        except ValueError:
            continue
        if not math.isfinite(value):
            continue
        left = min(item["x"] for item in group)
        right = max(item["x"] + item["width"] for item in group)
        tokens.append(
            {
                "raw": raw,
                "value": value,
                "comma_decimal": comma_decimal,
                "percent": percent,
                "is_integer": "." not in core,
                "x0": left,
                "x1": right,
                "cx": (left + right) / 2.0,
                "cy": _median([item["cy"] for item in group]),
            }
        )
    return tokens


def _token_value(token: dict[str, Any], field: str) -> float:
    if field in ("cost", "price") and token.get("comma_decimal") is not None:
        return float(token["comma_decimal"])
    return float(token["value"])


_CODE_RE = re.compile(r"(?<!\d)(\d{6})(?!\d)")
_CODE_PREFIXES = (
    "000", "001", "002", "003",
    "300", "301",
    "600", "601", "603", "605", "688", "689",
    "430", "831", "832", "833", "834", "835", "836", "837", "838", "839",
    "870", "871", "872", "873", "920",
    "500", "501", "502", "506", "508", "510", "511", "512", "513", "515", "516",
    "517", "518", "520", "560", "561", "562", "563", "588",
    "150", "159", "160", "161", "162", "163", "164", "165", "166", "167", "168", "169",
    "180", "184", "185", "186", "187",
)


def _find_code(words: list[dict[str, Any]]) -> dict[str, Any] | None:
    for word in sorted(words, key=lambda item: item["x"]):
        text = _normalize(word["text"])
        if not _CODE_RE.search(text):
            continue
        if re.search(r"\.\d", text):
            continue
        if not re.search(r"[\u4e00-\u9fffA-Za-z]", text) and not re.fullmatch(r"\d{6}", text):
            continue
        match = _CODE_RE.search(text)
        if not match:
            continue
        if not match.group(1).startswith(_CODE_PREFIXES):
            continue
        return {"code": match.group(1), "word": word}
    return None


def _field_distance(center: float, ranges: list[tuple[float, float]]) -> float:
    best = float("inf")
    for left, right in ranges:
        if left <= center <= right:
            return 0.0
        best = min(best, abs(center - left), abs(center - right))
    return best


def _choose_token(
    tokens: list[dict[str, Any]],
    field: str,
    header_ranges: dict[str, list[tuple[float, float]]],
    *,
    exclude: set[int],
    accept,
    distance_limit: float,
) -> tuple[dict[str, Any] | None, bool]:
    ranges = header_ranges.get(field) or []
    if ranges:
        best: tuple[float, dict[str, Any]] | None = None
        for token in tokens:
            if id(token) in exclude or token["percent"]:
                continue
            if not accept(token):
                continue
            distance = _field_distance(token["cx"], ranges)
            if distance > distance_limit:
                continue
            if best is None or distance < best[0]:
                best = (distance, token)
        if best is not None:
            return best[1], True
    return None, False


def _mapped_header_cells(row: dict[str, Any]) -> list[tuple[dict[str, Any], str]]:
    cells = _group_cells(row["words"], row["height"])
    mapped = [(cell, _header_field(cell["text"])) for cell in cells]
    return [(cell, field) for cell, field in mapped if field]


def _header_ranges(mapped: list[tuple[dict[str, Any], str]]) -> dict[str, list[tuple[float, float]]]:
    ranges: dict[str, list[tuple[float, float]]] = {}
    for cell, field in mapped:
        ranges.setdefault(field, []).append((cell["x0"], cell["x1"]))
    return ranges


def _name_from_row(row: dict[str, Any], name_limit: float) -> str:
    parts: list[str] = []
    for word in row["words"]:
        if word["x"] >= name_limit:
            break
        text = _normalize(word["text"])
        if re.search(r"[\u4e00-\u9fffA-Za-z]", text):
            parts.append(text)
    name = "".join(parts).strip()
    meaningful = sum(1 for char in name if re.match(r"[\u4e00-\u9fffA-Za-z]", char))
    return name if meaningful >= 2 else ""


def _parse_name_layout(
    rows: list[dict[str, Any]],
    lines: list[dict[str, Any]],
    payload: dict[str, Any],
) -> dict[str, Any]:
    header_row: dict[str, Any] | None = None
    header_mapped: list[tuple[dict[str, Any], str]] = []
    for row in rows:
        mapped = _mapped_header_cells(row)
        fields = {field for _cell, field in mapped}
        if "quantity" in fields and "cost" in fields:
            header_row = row
            header_mapped = mapped
            break
    if header_row is None:
        return {
            "language": payload.get("language") or "",
            "width": payload.get("width"),
            "height": payload.get("height"),
            "lines": [str(line.get("text") or "") for line in lines if line.get("text")],
            "candidates": [],
            "header_fields": [],
            "layout": "name",
        }
    header_ranges = _header_ranges(header_mapped)
    quantity_ranges = header_ranges.get("quantity") or []
    name_limit = min((left for left, _right in quantity_ranges), default=0.0)
    data_rows = [
        row
        for row in rows
        if row["cy"] > header_row["cy"] + max(header_row["height"] * 0.5, 1.0)
    ]
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, row in enumerate(data_rows):
        name = _name_from_row(row, name_limit)
        if not name or not re.search(r"[\u4e00-\u9fff]", name):
            continue
        tokens = _numeric_tokens(row["words"], row["height"])
        distance_limit = max(60.0, row["height"] * 3.0)
        quantity_token, quantity_from_header = _choose_token(
            tokens,
            "quantity",
            header_ranges,
            exclude=set(),
            accept=lambda token: token["value"] > 0 and abs(token["value"] - round(token["value"])) < 1e-6,
            distance_limit=distance_limit,
        )
        if quantity_token is None:
            continue
        quantity = round(quantity_token["value"])
        if quantity <= 0:
            continue
        if name in seen:
            continue
        seen.add(name)
        cost_token, cost_from_header = _choose_token(
            tokens,
            "cost",
            header_ranges,
            exclude=set(),
            accept=lambda token: token["value"] > 0,
            distance_limit=distance_limit,
        )
        cost = round(_token_value(cost_token, "cost"), 4) if cost_token else None
        if cost is not None and cost <= 0:
            cost = None
        current_price = None
        for following in data_rows[index + 1 :]:
            if _name_from_row(following, name_limit):
                break
            following_tokens = _numeric_tokens(following["words"], following["height"])
            price_token, _price_from_header = _choose_token(
                following_tokens,
                "cost",
                header_ranges,
                exclude=set(),
                accept=lambda token: token["value"] > 0,
                distance_limit=max(60.0, following["height"] * 3.0),
            )
            if price_token is not None:
                current_price = round(_token_value(price_token, "cost"), 4)
                if current_price <= 0:
                    current_price = None
                break
        candidates.append(
            {
                "code": "",
                "name": name,
                "ocr_name": name,
                "quantity": quantity,
                "cost": cost,
                "current_price": current_price,
                "quantity_source": "header" if quantity_from_header else None,
                "cost_source": "header" if cost_from_header else None,
                "raw_text": " ".join(item["text"] for item in row["words"]),
            }
        )
        if len(candidates) >= MAX_CANDIDATES:
            break
    return {
        "language": payload.get("language") or "",
        "width": payload.get("width"),
        "height": payload.get("height"),
        "lines": [str(line.get("text") or "") for line in lines if line.get("text")],
        "candidates": candidates,
        "header_fields": sorted(header_ranges),
        "layout": "name",
    }


def _parse_market_value_layout(
    lines: list[dict[str, Any]],
    header_ranges: dict[str, list[tuple[float, float]]],
    header_bottom: float,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    """Handle condensed brokerage lists that show code + market value only.

    Some apps (e.g. 长江证券) render each holding as a stacked block: the stock
    name above, the 6-digit code on the right, and the market value below. There
    is no quantity or cost column, so quantity is estimated later from the live
    quote and cost is left for the user to fill in.
    """
    stock_ranges = header_ranges.get("stock") or []
    value_ranges = header_ranges.get("market_value") or []
    if not stock_ranges or not value_ranges:
        return None
    stock_left = min(left for left, _right in stock_ranges)
    stock_right = max(right for _left, right in stock_ranges)
    words = _payload_words(lines)
    anchors: list[tuple[str, dict[str, Any]]] = []
    for word in words:
        if word["cy"] <= header_bottom:
            continue
        found = _find_code([word])
        if not found:
            continue
        tolerance = max(60.0, word["height"] * 3.0)
        if not any(left - tolerance <= word["cx"] <= right + tolerance for left, right in stock_ranges):
            continue
        anchors.append((found["code"], word))
    anchors.sort(key=lambda item: item[1]["cy"])
    candidates: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for code, code_word in anchors:
        if code in seen_codes:
            continue
        height = max(code_word["height"], 12.0)
        cy = code_word["cy"]
        left_limit = min(stock_left, code_word["x"])
        name_words = [
            word
            for word in words
            if word["x"] + word["width"] <= left_limit
            and cy - 1.6 * height <= word["cy"] <= cy + 0.3 * height
            and re.search(r"[\u4e00-\u9fffA-Za-z]", word["text"])
        ]
        name_words.sort(key=lambda item: item["x"])
        clusters: list[list[dict[str, Any]]] = []
        current: list[dict[str, Any]] = []
        right_edge: float | None = None
        for word in name_words:
            if current and right_edge is not None and word["x"] - right_edge > 2.5 * height:
                clusters.append(current)
                current = []
                right_edge = None
            current.append(word)
            right_edge = max(right_edge or 0.0, word["x"] + word["width"])
        if current:
            clusters.append(current)
        name = ""
        best_score = 0
        for cluster in clusters:
            text = "".join(item["text"] for item in cluster).strip()
            score = sum(1 for char in text if re.match(r"[\u4e00-\u9fff]", char))
            if score > best_score:
                name = text
                best_score = score
        if not name or best_score < 2:
            continue
        value_words = [
            word
            for word in words
            if word["x"] + word["width"] <= left_limit
            and cy + 0.15 * height <= word["cy"] <= cy + 2.2 * height
            and _is_number_word(word["text"])
        ]
        tokens = _numeric_tokens(value_words, height)
        value_token, _from_header = _choose_token(
            tokens,
            "market_value",
            header_ranges,
            exclude=set(),
            accept=lambda token: token["value"] > 0,
            distance_limit=max(80.0, height * 8.0),
        )
        if value_token is None:
            continue
        market_value = round(float(value_token["value"]), 4)
        if market_value <= 0:
            continue
        seen_codes.add(code)
        candidates.append(
            {
                "code": code,
                "name": name,
                "ocr_name": name,
                "quantity": None,
                "cost": None,
                "current_price": None,
                "market_value": market_value,
                "quantity_source": None,
                "cost_source": None,
                "raw_text": f"{name} {code} {market_value:.2f}",
            }
        )
        if len(candidates) >= MAX_CANDIDATES:
            break
    return {
        "language": payload.get("language") or "",
        "width": payload.get("width"),
        "height": payload.get("height"),
        "lines": [str(line.get("text") or "") for line in lines if line.get("text")],
        "candidates": candidates,
        "header_fields": sorted(header_ranges),
        "layout": "market_value",
    }


def parse_ocr_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Parse Windows OCR word boxes into editable holdings candidates."""
    lines = payload.get("lines") if isinstance(payload.get("lines"), list) else []
    rows = _word_rows(lines)
    codes_by_row: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for row in rows:
        found = _find_code(row["words"])
        if found:
            codes_by_row.append((row, found))
    if not codes_by_row:
        return _parse_name_layout(rows, lines, payload)
    first_data_y = min(row["cy"] for row, _found in codes_by_row)
    header_rows = []
    for row in rows:
        if row["cy"] >= first_data_y:
            continue
        if _find_code(row["words"]):
            continue
        cells = _group_cells(row["words"], row["height"])
        mapped = [(cell, _header_field(cell["text"])) for cell in cells]
        mapped = [(cell, field) for cell, field in mapped if field]
        fields = {field for _cell, field in mapped}
        if len(fields) >= 2 and ("stock" in fields or "cost" in fields):
            header_rows.append((row, mapped))
    header_ranges: dict[str, list[tuple[float, float]]] = {}
    for _row, mapped in header_rows:
        for cell, field in mapped:
            header_ranges.setdefault(field, []).append((cell["x0"], cell["x1"]))
    if (
        header_ranges.get("stock")
        and header_ranges.get("market_value")
        and not header_ranges.get("quantity")
        and not header_ranges.get("cost")
    ):
        header_bottom = max(
            (row["cy"] + row["height"] / 2.0 for row, _mapped in header_rows),
            default=0.0,
        )
        condensed = _parse_market_value_layout(lines, header_ranges, header_bottom, payload)
        if condensed is not None:
            return condensed

    candidates: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for row, found in codes_by_row:
        code = found["code"]
        if code in seen_codes:
            continue
        if not any(re.search(r"[\u4e00-\u9fff]", item["text"]) for item in row["words"]):
            continue
        seen_codes.add(code)
        code_word = found["word"]
        tokens = _numeric_tokens(row["words"], row["height"])
        excluded = set()
        for index, token in enumerate(tokens):
            if token["x0"] <= code_word["x"] + code_word["width"] and token["x1"] >= code_word["x"]:
                excluded.add(id(token))
        distance_limit = max(60.0, row["height"] * 3.0)
        quantity_token, quantity_from_header = _choose_token(
            tokens,
            "quantity",
            header_ranges,
            exclude=excluded,
            accept=lambda token: token["value"] > 0 and abs(token["value"] - round(token["value"])) < 1e-6,
            distance_limit=distance_limit,
        )
        cost_token, cost_from_header = _choose_token(
            tokens,
            "cost",
            header_ranges,
            exclude=excluded,
            accept=lambda token: token["value"] > 0,
            distance_limit=distance_limit,
        )
        if quantity_token is None:
            pool = [token for token in tokens if id(token) not in excluded and not token["percent"]]
            integer_pool = [
                token
                for token in pool
                if token["is_integer"] and token["value"] > 0
            ]
            quantity_token = (integer_pool or [])[0] if integer_pool else None
        if cost_token is None:
            pool = [token for token in tokens if id(token) not in excluded and not token["percent"]]
            pool = [
                token
                for token in pool
                if (not token["is_integer"] or token.get("comma_decimal") is not None)
                and token["value"] > 0
            ]
            if quantity_token is not None:
                after = [token for token in pool if token["cx"] > quantity_token["cx"]]
                pool = after or pool
            cost_token = pool[0] if pool else None
        quantity = round(quantity_token["value"]) if quantity_token else None
        cost = round(_token_value(cost_token, "cost"), 4) if cost_token else None
        if quantity is not None and quantity <= 0:
            quantity = None
        if cost is not None and cost <= 0:
            cost = None
        if quantity is None and cost is None:
            continue
        candidates.append(
            {
                "code": code,
                "quantity": quantity,
                "cost": cost,
                "quantity_source": "header" if quantity_from_header else ("heuristic" if quantity is not None else None),
                "cost_source": "header" if cost_from_header else ("heuristic" if cost is not None else None),
                "raw_text": " ".join(item["text"] for item in row["words"]),
            }
        )
        if len(candidates) >= MAX_CANDIDATES:
            break
    return {
        "language": payload.get("language") or "",
        "width": payload.get("width"),
        "height": payload.get("height"),
        "lines": [str(line.get("text") or "") for line in lines if line.get("text")],
        "candidates": candidates,
        "header_fields": sorted(header_ranges),
    }


_HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


def _http_bytes(url: str, *, referer: str, timeout: float = 8.0) -> bytes:
    request = urllib.request.Request(url, headers={**_HTTP_HEADERS, "Referer": referer})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _compact_name(name: Any) -> str:
    return re.sub(r"\s+", "", _normalize(name)).upper()


def _tencent_name_results(name: str) -> list[dict[str, Any]]:
    query = urllib.parse.quote(name)
    raw = _http_bytes(
        f"https://smartbox.gtimg.cn/s3/?v=2&q={query}&t=all&c=1",
        referer="https://gu.qq.com/",
    )
    text = raw.decode("utf-8", errors="replace")
    start = text.find('"')
    end = text.rfind('"')
    if start < 0 or end <= start + 1:
        return []
    inner = text[start + 1 : end]
    if not inner or inner == "N":
        return []
    try:
        payload = json.loads(f'"{inner}"')
    except ValueError:
        payload = inner
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for chunk in str(payload).split("^"):
        parts = chunk.split("~")
        if len(parts) < 3:
            continue
        market, code, display_name = parts[0], parts[1], parts[2]
        if market not in {"sh", "sz", "bj"} or not re.fullmatch(r"\d{6}", code):
            continue
        if code in seen:
            continue
        seen.add(code)
        results.append({"code": code, "name": display_name, "market": market, "source": "tencent"})
    return results


def _fund_name_results(name: str) -> list[dict[str, Any]]:
    query = urllib.parse.quote(name)
    raw = _http_bytes(
        "https://fundsuggest.eastmoney.com/FundSearch/api/FundSearchAPI.ashx"
        f"?m=1&key={query}",
        referer="https://fund.eastmoney.com/",
    )
    payload = json.loads(raw.decode("utf-8", errors="replace"))
    data = payload.get("Datas") if isinstance(payload, dict) else None
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in data or []:
        if not isinstance(item, dict):
            continue
        code = str(item.get("CODE") or item.get("_id") or "").strip()
        display_name = str(item.get("NAME") or "").strip()
        if not re.fullmatch(r"\d{6}", code) or not display_name or code in seen:
            continue
        seen.add(code)
        results.append({"code": code, "name": display_name, "source": "eastmoney_fund"})
    return results


def _resolve_name(name: str, current_price: float | None) -> dict[str, Any] | None:
    compact = _compact_name(name)
    if not compact:
        return None
    try:
        tencent = _tencent_name_results(name)
    except Exception:  # noqa: BLE001
        tencent = []
    exact = [item for item in tencent if _compact_name(item["name"]) == compact]
    if len(exact) == 1:
        return exact[0]
    results = list(tencent)
    if not exact:
        try:
            results.extend(_fund_name_results(name))
        except Exception:  # noqa: BLE001
            pass
    unique: dict[str, dict[str, Any]] = {}
    for item in results:
        unique.setdefault(item["code"], item)
    results = list(unique.values())
    if exact:
        results = exact
    if not results:
        return None
    if current_price and current_price > 0:
        try:
            quote_map = quotes.fetch_quotes([item["code"] for item in results])
        except Exception:  # noqa: BLE001
            quote_map = {}
        matched: list[dict[str, Any]] = []
        for item in results:
            quote = quote_map.get(item["code"]) or {}
            price = _opt_float(quote.get("price"))
            if price is None:
                continue
            difference = abs(price - current_price)
            tolerance = max(0.01, current_price * 0.03)
            if difference <= tolerance:
                similarity = SequenceMatcher(None, compact, _compact_name(item["name"])).ratio()
                if similarity < 0.35:
                    continue
                matched.append(
                    {
                        **item,
                        "price": price,
                        "similarity": similarity,
                        "price_gap": round(difference, 4),
                    }
                )
        if matched:
            # 现价最接近者优先；价格相近时再比较名称相似度。
            matched.sort(key=lambda item: (item["price_gap"], -item["similarity"]))
            return matched[0]
    if len(results) == 1 and len(exact) == 1:
        return results[0]
    return None


def _resolve_candidate_names(candidates: list[dict[str, Any]]) -> int:
    unresolved = 0
    for item in candidates:
        if item.get("code"):
            continue
        ocr_name = str(item.get("ocr_name") or item.get("name") or "").strip()
        if not ocr_name:
            unresolved += 1
            continue
        resolved = _resolve_name(ocr_name, _opt_float(item.get("current_price")))
        if resolved:
            item["code"] = resolved["code"]
            item["name"] = resolved["name"]
            item["name_source"] = resolved["source"]
        else:
            item["name"] = item.get("name") or ocr_name
            unresolved += 1
    return unresolved


def _estimate_quantity(market_value: float, price: float | None) -> int | None:
    """Estimate share count from market value and the latest quote price."""
    if price is None or price <= 0 or market_value <= 0:
        return None
    raw = market_value / price
    if raw <= 0:
        return None
    lot = round(raw / 100.0) * 100
    if lot > 0 and abs(raw - lot) / raw <= 0.08:
        return int(lot)
    return max(1, int(round(raw)))


def _find_powershell() -> str:
    found = shutil.which("powershell.exe")
    if found:
        return found
    fallback = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if fallback.exists():
        return str(fallback)
    raise HoldingsOcrError("找不到 Windows PowerShell，无法调用系统 OCR")


def _image_suffix(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"BM"):
        return ".bmp"
    raise HoldingsOcrError("截图格式仅支持 PNG、JPEG 或 BMP")


def recognize_image(image_bytes: bytes) -> dict[str, Any]:
    if not image_bytes:
        raise HoldingsOcrError("没有收到截图文件")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HoldingsOcrError("截图文件过大，请压缩到 15MB 以内")
    if os.name != "nt":
        raise HoldingsOcrError("截图自动识别目前只支持 Windows 10/11 自带的 OCR 引擎")
    suffix = _image_suffix(image_bytes)
    powershell = _find_powershell()
    with tempfile.TemporaryDirectory(prefix="lhb-ocr-") as temp_dir:
        temp = Path(temp_dir)
        image_path = temp / ("upload" + suffix)
        script_path = temp / "ocr.ps1"
        output_path = temp / "result.json"
        image_path.write_bytes(image_bytes)
        script_path.write_text(_PS_SCRIPT, encoding="ascii")
        try:
            completed = subprocess.run(
                [
                    powershell,
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(script_path),
                    "-ImagePath",
                    str(image_path),
                    "-OutputPath",
                    str(output_path),
                ],
                capture_output=True,
                timeout=60,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            raise HoldingsOcrError("Windows OCR 识别超时，请稍后重试") from exc
        except OSError as exc:
            raise HoldingsOcrError("无法启动 Windows OCR 引擎") from exc
        if completed.returncode != 0:
            stderr = completed.stderr.decode("utf-8", errors="replace")
            if "language pack" in stderr.lower():
                raise HoldingsOcrError("系统没有可用的 OCR 语言包，请在 Windows 设置中安装中文语言包")
            raise HoldingsOcrError("Windows OCR 识别失败，请重新截图后再试")
        if not output_path.exists():
            raise HoldingsOcrError("Windows OCR 没有返回识别结果")
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise HoldingsOcrError("Windows OCR 返回结果格式异常") from exc
        parser = parse_ocr_payload(raw_payload)
        parser["engine"] = "windows_ocr"
        parser["warnings"] = []
        language = str(parser.get("language") or "")
        if language and not language.lower().startswith("zh"):
            parser["warnings"].append("系统 OCR 未安装中文识别语言，中文名称可能无法识别。")
        candidates = parser.get("candidates") or []
        if parser.get("layout") in ("name", "market_value") and candidates:
            unresolved = _resolve_candidate_names(candidates)
            if unresolved:
                parser["warnings"].append(
                    f"{unresolved} 只股票未能自动匹配代码，请手动填写股票代码后再同步。"
                )
        codes = [item["code"] for item in candidates if item.get("code")]
        if codes:
            try:
                quote_map = quotes.fetch_quotes(codes)
            except Exception:  # noqa: BLE001
                quote_map = {}
            for item in candidates:
                quote = quote_map.get(item.get("code")) or {}
                if quote:
                    item["name"] = str(quote.get("name") or item.get("name") or "")
                    item["current_price"] = quote.get("price")
        for item in candidates:
            if item.get("market_value") is None or item.get("quantity") is not None:
                continue
            estimated = _estimate_quantity(
                float(item["market_value"]),
                _opt_float(item.get("current_price")),
            )
            if estimated:
                item["quantity"] = estimated
                item["quantity_source"] = "market_value"
        if parser.get("layout") == "market_value":
            parser["warnings"].append(
                "截图只显示市值和证券代码，持仓数量已按“市值÷现价”估算，成本价请手动填写。"
            )
        missing = sum(1 for item in candidates if not item.get("code"))
        if missing:
            parser["warnings"].append(f"有 {missing} 行缺少股票代码，需要在核对表里补齐。")
        return parser
