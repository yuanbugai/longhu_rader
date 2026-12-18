from __future__ import annotations

import unittest

from lhb import holdings_ocr


def word(text: str, x: float, y: float, width: float = 80, height: float = 22) -> dict:
    return {"text": text, "x": x, "y": y, "width": width, "height": height}


def payload(*rows: list[dict]) -> dict:
    return {
        "language": "zh-Hans-CN",
        "width": 1000,
        "height": 400,
        "lines": [{"text": " ".join(item["text"] for item in row), "words": row} for row in rows],
    }


class HoldingsOcrParserTests(unittest.TestCase):
    def test_extracts_holding_row_with_header_columns(self):
        data = payload(
            [
                word("股票名称", 0, 20, 90),
                word("持仓数量", 190, 20, 80),
                word("成本价", 330, 20, 50),
                word("现价", 435, 20, 35),
            ],
            [
                word("慧博云通", 0, 90, 90, 20),
                word("301316", 100, 90, 60, 20),
                word("500", 210, 90, 30, 20),
                word("62.000", 330, 90, 60, 20),
                word("59.59", 440, 90, 40, 20),
            ],
        )
        result = holdings_ocr.parse_ocr_payload(data)
        self.assertEqual(len(result["candidates"]), 1)
        candidate = result["candidates"][0]
        self.assertEqual(candidate["code"], "301316")
        self.assertEqual(candidate["quantity"], 500)
        self.assertAlmostEqual(candidate["cost"], 62.0)
        self.assertEqual(candidate["quantity_source"], "header")
        self.assertEqual(candidate["cost_source"], "header")
        self.assertIn("cost", result["header_fields"])

    def test_falls_back_without_headers(self):
        data = payload(
            [
                word("二六三", 0, 90, 60, 20),
                word("002467", 80, 90, 60, 20),
                word("1000", 180, 90, 40, 20),
                word("6.900", 260, 90, 50, 20),
                word("7.45", 350, 90, 35, 20),
            ],
        )
        result = holdings_ocr.parse_ocr_payload(data)
        self.assertEqual(len(result["candidates"]), 1)
        candidate = result["candidates"][0]
        self.assertEqual(candidate["code"], "002467")
        self.assertEqual(candidate["quantity"], 1000)
        self.assertAlmostEqual(candidate["cost"], 6.9)
        self.assertEqual(candidate["quantity_source"], "heuristic")
        self.assertEqual(candidate["cost_source"], "heuristic")

    def test_ignores_rows_without_stock_code(self):
        data = payload(
            [word("我的持仓", 0, 10, 100)],
            [word("总资产", 0, 80, 80), word("123456", 120, 80, 80)],
        )
        result = holdings_ocr.parse_ocr_payload(data)
        self.assertEqual(result["candidates"], [])

    def test_name_only_layout_uses_header_columns(self):
        data = payload(
            [
                word("市值", 0, 20, 40),
                word("持仓/可用", 190, 20, 90),
                word("成本/现价", 330, 20, 90),
                word("个股仓位", 500, 20, 80),
            ],
            [
                word("科半导体", 0, 90, 90, 24),
                word("5000", 200, 90, 40, 20),
                word("0.837", 330, 90, 50, 20),
                word("9.8%", 510, 90, 40, 20),
            ],
            [
                word("4,135.00", 0, 120, 90, 20),
                word("0", 210, 120, 10, 20),
                word("0.827", 330, 120, 50, 20),
            ],
            [
                word("首开股份", 0, 190, 90, 24),
                word("500", 200, 190, 40, 20),
                word("3.408", 330, 190, 50, 20),
            ],
            [
                word("张家界", 0, 260, 60, 24),
                word("0", 205, 260, 10, 20),
                word("6.119", 330, 260, 50, 20),
            ],
        )
        result = holdings_ocr.parse_ocr_payload(data)
        self.assertEqual(result["layout"], "name")
        self.assertIn("quantity", result["header_fields"])
        self.assertIn("cost", result["header_fields"])
        names = [item["name"] for item in result["candidates"]]
        self.assertEqual(names, ["科半导体", "首开股份"])
        first = result["candidates"][0]
        self.assertEqual(first["quantity"], 5000)
        self.assertAlmostEqual(first["cost"], 0.837)
        self.assertAlmostEqual(first["current_price"], 0.827)
        self.assertEqual(first["code"], "")
        second = result["candidates"][1]
        self.assertEqual(second["quantity"], 500)
        self.assertAlmostEqual(second["cost"], 3.408)


if __name__ == "__main__":
    unittest.main()
