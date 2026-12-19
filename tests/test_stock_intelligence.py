from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import stock_intelligence


class StockIntelligenceTests(unittest.TestCase):
    def setUp(self):
        stock_intelligence.clear_cache()

    def test_parse_concepts_deduplicates_and_keeps_source_order(self):
        payload = {
            "data": {
                "f57": "002261",
                "f58": "拓维信息",
                "f127": "软件开发",
                "f128": "湖南板块",
                "f129": "华为昇腾,DeepSeek概念,华为昇腾，鸿蒙概念",
            }
        }
        result = stock_intelligence.parse_concept_payload(payload, "002261")
        self.assertEqual(result["name"], "拓维信息")
        self.assertEqual(result["industry"], "软件开发")
        self.assertEqual(
            result["concepts"], ["华为昇腾", "DeepSeek概念", "鸿蒙概念"]
        )

    def test_parse_concept_boards_filters_industry_region_and_style_tags(self):
        payload = {
            "result": {
                "data": [
                    {"BOARD_NAME": "软件开发"},
                    {"BOARD_NAME": "湖南板块"},
                    {"BOARD_NAME": "融资融券"},
                    {"BOARD_NAME": "高市盈率"},
                    {"BOARD_NAME": "华为昇腾"},
                    {"BOARD_NAME": "DeepSeek概念"},
                    {"BOARD_NAME": "华为昇腾"},
                ]
            }
        }
        result = stock_intelligence.parse_concept_board_payload(payload, "002261")
        self.assertEqual(result["industry"], "软件开发")
        self.assertEqual(result["region"], "湖南板块")
        self.assertEqual(result["concepts"], ["华为昇腾", "DeepSeek概念"])

    def test_parse_concept_boards_filters_intraday_status_tags(self):
        payload = {
            "result": {
                "data": [
                    {"BOARD_NAME": "旅游酒店"},
                    {"BOARD_NAME": "文娱消费"},
                    {"BOARD_NAME": "昨日高振幅"},
                    {"BOARD_NAME": "昨日涨停_含一字"},
                ]
            }
        }
        result = stock_intelligence.parse_concept_board_payload(payload, "000888")
        self.assertEqual(result["concepts"], ["旅游酒店", "文娱消费"])

    def test_parse_profile_keeps_only_business_and_core_strength(self):
        payload = {
            "ssbk": [{"BOARD_NAME": "软件开发"}, {"BOARD_NAME": "软件开发"}],
            "hxtc": [
                {
                    "KEY_CLASSIF": "行业背景",
                    "KEYWORD": "行业趋势",
                    "MAINPOINT_CONTENT": "不应展示的行业背景",
                },
                {
                    "SECURITY_NAME_ABBR": "拓维信息",
                    "KEY_CLASSIF": "主营业务",
                    "KEYWORD": "智能计算",
                    "MAINPOINT_CONTENT": "依托鲲鹏与昇腾计算能力。",
                },
                {
                    "KEY_CLASSIF": "核心竞争力",
                    "KEYWORD": "生态合作",
                    "MAINPOINT_CONTENT": "与生态伙伴开展产品和项目合作。",
                },
            ],
        }
        result = stock_intelligence.parse_profile_payload(payload, "002261")
        self.assertEqual(result["name"], "拓维信息")
        self.assertEqual(result["boards"], ["软件开发"])
        self.assertEqual(
            [item["category"] for item in result["points"]],
            ["主营业务", "核心竞争力"],
        )
        self.assertEqual(result["points"][0]["title"], "智能计算")

    def test_parse_announcements_requires_official_https_pdf_path(self):
        payload = {
            "announcements": [
                {
                    "announcementId": "1",
                    "announcementTitle": "公司公告",
                    "announcementTime": 1796900666000,
                    "adjunctUrl": "finalpage/2026-12-10/1225719258.PDF",
                },
                {
                    "announcementId": "2",
                    "announcementTitle": "非法链接",
                    "announcementTime": 1796900666000,
                    "adjunctUrl": "https://evil.example/a.pdf",
                },
                {
                    "announcementId": "3",
                    "announcementTitle": "重复公告",
                    "announcementTime": 1796900666000,
                    "adjunctUrl": "finalpage/2026-12-10/1225719258.PDF",
                },
            ]
        }
        result = stock_intelligence.parse_announcement_payload(payload, "300059")
        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["url"],
            "https://static.cninfo.com.cn/finalpage/2026-12-10/1225719258.PDF",
        )
        self.assertEqual(result[0]["date"], "2026-12-10")

    def test_cninfo_query_uses_market_column_and_org_id(self):
        with patch.object(stock_intelligence, "_cninfo_org_id", return_value="gssh0600519"):
            with patch.object(
                stock_intelligence,
                "_request_json",
                return_value={"announcements": []},
            ) as request:
                result = stock_intelligence.fetch_announcements("600519")
        self.assertEqual(result["org_id"], "gssh0600519")
        kwargs = request.call_args.kwargs
        self.assertEqual(kwargs["form"]["stock"], "600519,gssh0600519")
        self.assertEqual(kwargs["form"]["column"], "sse")

    def test_concept_result_is_cached(self):
        with patch.object(
            stock_intelligence,
            "_request_json",
            return_value={
                "result": {
                    "data": [
                        {"BOARD_NAME": "软件开发"},
                        {"BOARD_NAME": "湖南板块"},
                        {"BOARD_NAME": "华为昇腾"},
                    ]
                }
            },
        ) as request:
            first = stock_intelligence.fetch_concept_info("002261")
            second = stock_intelligence.fetch_concept_info("002261")
        self.assertEqual(first, second)
        request.assert_called_once()

    def test_holdings_intelligence_isolates_single_stock_failures(self):
        with patch.object(
            stock_intelligence.portfolio,
            "list_holdings",
            return_value=[{"code": "002261"}],
        ):
            with patch.object(
                stock_intelligence,
                "fetch_concept_info",
                side_effect=stock_intelligence.IntelligenceError("概念不可用"),
            ):
                with patch.object(
                    stock_intelligence,
                    "fetch_profile",
                    return_value={
                        "code": "002261",
                        "name": "拓维信息",
                        "boards": [],
                        "points": [],
                    },
                ):
                    with patch.object(
                        stock_intelligence,
                        "fetch_announcements",
                        return_value={
                            "items": [
                                {
                                    "id": "1",
                                    "title": "公告",
                                    "date": "2026-12-19",
                                    "url": "https://static.cninfo.com.cn/finalpage/2026-12-19/1.PDF",
                                }
                            ]
                        },
                    ):
                        payload = stock_intelligence.build_holdings_intelligence()
        self.assertTrue(payload["partial"])
        self.assertEqual(payload["items"][0]["name"], "拓维信息")
        self.assertEqual(payload["items"][0]["concepts"], [])
        self.assertEqual(len(payload["items"][0]["announcements"]), 1)
        self.assertIn("概念信息暂时不可用", payload["items"][0]["errors"])

    def test_stock_detail_returns_available_sections_when_profile_fails(self):
        concept = {
            "code": "002261",
            "name": "拓维信息",
            "industry": "软件开发",
            "region": "湖南板块",
            "concepts": ["华为昇腾"],
        }
        with patch.object(stock_intelligence, "fetch_concept_info", return_value=concept):
            with patch.object(
                stock_intelligence,
                "fetch_announcements",
                return_value={"items": []},
            ):
                with patch.object(
                    stock_intelligence,
                    "fetch_profile",
                    side_effect=stock_intelligence.IntelligenceError("F10 不可用"),
                ):
                    payload = stock_intelligence.build_stock_intelligence("002261")
        self.assertEqual(payload["concepts"], ["华为昇腾"])
        self.assertEqual(payload["profile_points"], [])
        self.assertTrue(payload["partial"])
        self.assertIn("业务说明暂时不可用", payload["errors"])


if __name__ == "__main__":
    unittest.main()
