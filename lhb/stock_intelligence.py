"""持仓概念与官方公告聚合。

概念和业务说明来自东方财富公开接口，公告原文链接来自巨潮资讯网。
本模块只读公开信息，不生成摘要，也不把概念说明当作实时新闻。
"""

from __future__ import annotations

import copy
import gzip
import json
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Callable

from . import config, portfolio, quotes


SOURCE = "东方财富概念与 F10 + 巨潮资讯网公司公告"
DISCLAIMER = (
    "概念分类和业务说明可能随数据源调整；公告标题、披露时间和 PDF 原文链接"
    "直接取自巨潮资讯网，不构成投资建议。"
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
    ),
    "Accept": "application/json,text/plain,*/*",
}
_CONCEPT_TTL = 5 * 60
_ANNOUNCEMENT_TTL = 5 * 60
_PROFILE_TTL = 6 * 60 * 60
_CACHE: dict[tuple[str, str], tuple[float, Any]] = {}
_CACHE_LOCK = threading.Lock()
_PDF_PATH_RE = re.compile(r"^finalpage/\d{4}-\d{2}-\d{2}/\d+\.pdf$", re.IGNORECASE)
_NON_CONCEPT_TERMS = {
    "融资融券",
    "机构重仓",
    "基金重仓",
    "基金增仓",
    "基金减仓",
    "社保重仓",
    "QFII重仓",
    "深股通",
    "沪股通",
    "陆股通",
    "MSCI中国",
    "富时罗素",
    "标准普尔",
    "HS300_",
    "上证50_",
    "上证180_",
    "中证500",
    "央视50_",
    "茅指数",
    "创业板综",
    "深成500",
    "深证100R",
    "东方财富热股",
    "昨日涨停",
    "昨日连板",
    "昨日触板",
    "昨日高振幅",
    "昨日涨停_含一字",
    "昨日连板_含一字",
    "昨日触板_含一字",
    "高市盈率",
    "低市盈率",
    "高市净率",
    "低市净率",
    "破净股",
    "微盘股",
    "中盘股",
    "中盘成长",
    "大盘股",
    "大盘成长",
    "小盘股",
    "小盘成长",
    "百元股",
    "低价股",
    "权重股",
    "行业龙头",
    "趋势股",
    "消费风格",
    "成长风格",
    "价值风格",
    "题材股",
    "超跌股",
    "连续亏损",
    "股东户数减少",
    "股东户数增加",
    "券商金股",
    "养老金",
    "社保基金",
    "QFII",
    "预盈预增",
    "预亏预减",
    "年报预增",
    "年报预减",
    "扭亏为盈",
    "ST股",
    "疑似减持受限",
    "疑似增持",
}
_INDUSTRY_TERMS = {
    "计算机",
    "软件开发",
    "垂直应用软件",
    "食品饮料",
    "酿酒行业",
    "白酒Ⅱ",
    "白酒Ⅲ",
    "光学光电子",
    "面板",
    "电子",
}


class IntelligenceError(Exception):
    """外部公开数据源不可用或返回格式异常。"""


def clear_cache() -> None:
    with _CACHE_LOCK:
        _CACHE.clear()


def _cached(key: tuple[str, str], ttl: int, loader: Callable[[], Any]) -> Any:
    now = time.monotonic()
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and now - hit[0] < ttl:
            return copy.deepcopy(hit[1])
    value = loader()
    with _CACHE_LOCK:
        _CACHE[key] = (time.monotonic(), copy.deepcopy(value))
    return copy.deepcopy(value)


def _request_json(
    url: str,
    *,
    form: dict[str, str] | None = None,
    referer: str,
    timeout: float = 8.0,
) -> Any:
    headers = {**_HEADERS, "Referer": referer}
    data = None
    if form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            if str(response.headers.get("Content-Encoding") or "").lower() == "gzip":
                raw = gzip.decompress(raw)
    except Exception as exc:  # noqa: BLE001
        raise IntelligenceError("公开数据源暂时不可用") from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise IntelligenceError("公开数据源返回格式异常") from exc


def _clean_text(value: Any, *, limit: int | None = None) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if text in {"", "-", "--"}:
        return ""
    if limit and len(text) > limit:
        return text[:limit].rstrip() + "…"
    return text


def _split_concepts(value: Any) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for part in re.split(r"[,，;；]", str(value or "")):
        text = _clean_text(part)
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


def _is_concept_label(value: Any) -> bool:
    text = _clean_text(value)
    if not text or text in _NON_CONCEPT_TERMS or text in _INDUSTRY_TERMS:
        return False
    if text.endswith(("板块", "Ⅱ", "Ⅲ")):
        return False
    return True


def parse_concept_payload(payload: Any, code: str) -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not data:
        raise IntelligenceError("未找到股票概念信息")
    return {
        "code": str(data.get("f57") or code),
        "name": _clean_text(data.get("f58")) or code,
        "industry": _clean_text(data.get("f127")),
        "region": _clean_text(data.get("f128")),
        "concepts": _split_concepts(data.get("f129")),
    }


def parse_concept_board_payload(
    payload: Any, code: str, *, name: str = ""
) -> dict[str, Any]:
    result = payload.get("result") if isinstance(payload, dict) else None
    rows = result.get("data") if isinstance(result, dict) else None
    if not isinstance(rows, list):
        raise IntelligenceError("概念分类返回格式异常")
    concepts: list[str] = []
    industry = ""
    region = ""
    for row in rows:
        if not isinstance(row, dict):
            continue
        label = _clean_text(row.get("BOARD_NAME"))
        if not label or label in concepts:
            continue
        if not region and label.endswith("板块"):
            region = label
            continue
        if not industry and label in _INDUSTRY_TERMS:
            industry = label
        if _is_concept_label(label):
            concepts.append(label)
    if not concepts and not industry:
        raise IntelligenceError("未找到股票概念信息")
    return {
        "code": code,
        "name": _clean_text(name) or code,
        "industry": industry,
        "region": region,
        "concepts": concepts,
    }


def fetch_concept_info(code: str) -> dict[str, Any]:
    def load() -> dict[str, Any]:
        url = (
            "https://datacenter.eastmoney.com/securities/api/data/v1/get?"
            + urllib.parse.urlencode(
                {
                    "reportName": "RPT_F10_CORETHEME_BOARDTYPE",
                    "columns": "SECUCODE,SECURITY_CODE,BOARD_NAME,BOARD_CODE,IS_PRECISE",
                    "filter": f'(SECURITY_CODE="{code}")',
                    "pageNumber": "1",
                    "pageSize": "100",
                }
            )
        )
        payload = _request_json(
            url, referer="https://emweb.securities.eastmoney.com/", timeout=9.0
        )
        return parse_concept_board_payload(payload, code)

    return _cached(("concept", code), _CONCEPT_TTL, load)


def parse_profile_payload(payload: Any, code: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise IntelligenceError("业务说明返回格式异常")
    stock_name = ""
    boards: list[str] = []
    for item in payload.get("ssbk") or []:
        if not isinstance(item, dict):
            continue
        stock_name = stock_name or _clean_text(item.get("SECURITY_NAME_ABBR"))
        board_name = _clean_text(item.get("BOARD_NAME"))
        if board_name and board_name not in boards:
            boards.append(board_name)
    points: list[dict[str, str]] = []
    for item in payload.get("hxtc") or []:
        if not isinstance(item, dict):
            continue
        if not stock_name:
            stock_name = _clean_text(item.get("SECURITY_NAME_ABBR"))
        category = _clean_text(item.get("KEY_CLASSIF"))
        content = _clean_text(item.get("MAINPOINT_CONTENT"), limit=360)
        if category not in {"主营业务", "核心竞争力"} or not content:
            continue
        points.append(
            {
                "category": category,
                "title": _clean_text(item.get("KEYWORD")) or category,
                "content": content,
            }
        )
        if len(points) >= 6:
            break
    if not boards and not points:
        raise IntelligenceError("未找到业务说明")
    return {"code": code, "name": stock_name, "boards": boards, "points": points}


def fetch_profile(code: str) -> dict[str, Any]:
    def load() -> dict[str, Any]:
        prefix = quotes.market_prefix(code).upper()
        url = (
            "https://emweb.securities.eastmoney.com/PC_HSF10/"
            "CoreConception/PageAjax?"
            + urllib.parse.urlencode({"code": f"{prefix}{code}"})
        )
        payload = _request_json(
            url, referer="https://emweb.securities.eastmoney.com/", timeout=9.0
        )
        return parse_profile_payload(payload, code)

    return _cached(("profile", code), _PROFILE_TTL, load)


def _cninfo_column(code: str) -> str:
    prefix = quotes.market_prefix(code)
    if prefix == "sh":
        return "sse"
    if prefix == "bj":
        return "bj"
    return "szse"


def _cninfo_org_id(code: str) -> str:
    def load() -> str:
        payload = _request_json(
            "https://www.cninfo.com.cn/new/information/topSearch/query",
            form={"keyWord": code, "maxSecNum": "10", "maxNum": "10"},
            referer="https://www.cninfo.com.cn/",
        )
        rows = payload if isinstance(payload, list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if str(row.get("code") or "") == code and row.get("orgId"):
                return str(row["orgId"])
        raise IntelligenceError("巨潮资讯网未找到公司披露主体")

    return _cached(("cninfo_org", code), _PROFILE_TTL, load)


def _announcement_date(value: Any) -> str:
    try:
        stamp = float(value) / 1000.0
        return datetime.fromtimestamp(stamp, config.CN_TZ).date().isoformat()
    except (TypeError, ValueError, OSError):
        return ""


def _official_pdf_url(path: Any) -> str:
    raw = str(path or "").strip().lstrip("/")
    if not _PDF_PATH_RE.fullmatch(raw):
        return ""
    return f"https://static.cninfo.com.cn/{raw}"


def parse_announcement_payload(payload: Any, code: str) -> list[dict[str, str]]:
    rows = payload.get("announcements") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        return []
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        url = _official_pdf_url(row.get("adjunctUrl"))
        title = _clean_text(row.get("announcementTitle"))
        if not url or not title:
            continue
        key = url
        if key in seen:
            continue
        seen.add(key)
        result.append(
            {
                "id": key,
                "title": title,
                "date": _announcement_date(row.get("announcementTime")),
                "url": url,
            }
        )
        if len(result) >= 6:
            break
    return result


def fetch_announcements(code: str) -> dict[str, Any]:
    def load() -> dict[str, Any]:
        org_id = _cninfo_org_id(code)
        payload = _request_json(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query",
            form={
                "stock": f"{code},{org_id}",
                "column": _cninfo_column(code),
                "tabName": "fulltext",
                "pageNum": "1",
                "pageSize": "6",
                "isHLtitle": "true",
            },
            referer="https://www.cninfo.com.cn/",
            timeout=10.0,
        )
        return {
            "code": code,
            "org_id": org_id,
            "items": parse_announcement_payload(payload, code),
        }

    return _cached(("announcements", code), _ANNOUNCEMENT_TTL, load)


def _optional(label: str, loader: Callable[[], Any]) -> tuple[Any, str]:
    try:
        return loader(), ""
    except Exception:  # noqa: BLE001
        return None, f"{label}暂时不可用"


def _holding_item(code: str) -> dict[str, Any]:
    concept, concept_error = _optional("概念信息", lambda: fetch_concept_info(code))
    profile, profile_error = _optional("业务说明", lambda: fetch_profile(code))
    announcement, announcement_error = _optional(
        "公司公告", lambda: fetch_announcements(code)
    )
    errors = [
        message
        for message in (concept_error, profile_error, announcement_error)
        if message
    ]
    return {
        "code": code,
        "name": (profile or {}).get("name")
        or (concept or {}).get("name")
        or code,
        "industry": (concept or {}).get("industry") or "",
        "region": (concept or {}).get("region") or "",
        "concepts": (concept or {}).get("concepts") or [],
        "announcements": (announcement or {}).get("items") or [],
        "errors": errors,
    }


def build_holdings_intelligence() -> dict[str, Any]:
    holdings = portfolio.list_holdings()
    codes = [str(item["code"]) for item in holdings]
    if not codes:
        items: list[dict[str, Any]] = []
    else:
        with ThreadPoolExecutor(max_workers=min(6, len(codes))) as pool:
            items = list(pool.map(_holding_item, codes))
    return {
        "generated_at": config.iso_now(),
        "items": items,
        "partial": any(item["errors"] for item in items),
        "source": SOURCE,
        "disclaimer": DISCLAIMER,
    }


def build_stock_intelligence(code: str) -> dict[str, Any]:
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise IntelligenceError("股票代码应为 6 位数字")
    with ThreadPoolExecutor(max_workers=3) as pool:
        concept_future = pool.submit(_optional, "概念信息", lambda: fetch_concept_info(code))
        announcement_future = pool.submit(
            _optional, "公司公告", lambda: fetch_announcements(code)
        )
        profile_future = pool.submit(_optional, "业务说明", lambda: fetch_profile(code))
        concept, concept_error = concept_future.result()
        announcement, announcement_error = announcement_future.result()
        profile, profile_error = profile_future.result()
    errors = [
        message
        for message in (concept_error, announcement_error, profile_error)
        if message
    ]
    return {
        "generated_at": config.iso_now(),
        "code": code,
        "name": (profile or {}).get("name")
        or (concept or {}).get("name")
        or code,
        "industry": (concept or {}).get("industry") or "",
        "region": (concept or {}).get("region") or "",
        "concepts": (concept or {}).get("concepts") or [],
        "boards": (profile or {}).get("boards") or [],
        "profile_points": (profile or {}).get("points") or [],
        "announcements": (announcement or {}).get("items") or [],
        "partial": bool(errors),
        "errors": errors,
        "source": SOURCE,
        "disclaimer": DISCLAIMER,
    }
