from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lhb import config, portfolio


def quote_for(
    code: str,
    *,
    name: str,
    price: float,
    prev_close: float,
    high: float,
    average: float,
    change_pct: float,
    amount: float,
) -> dict:
    return {
        "code": code,
        "name": name,
        "price": price,
        "prev_close": prev_close,
        "high": high,
        "low": prev_close,
        "average_price": average,
        "change_pct": change_pct,
        "amount": amount,
        "limit_up": None,
        "volume_ratio": 1.2,
        "turnover": 8.0,
        "timestamp": "2026-12-17 14:30:00",
        "is_stale": False,
    }


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "holdings.json"
        patcher = patch.object(config, "HOLDINGS_PATH", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_name_only_holding_is_supported(self):
        created = portfolio.upsert_holding("002583", name="海能达")
        self.assertTrue(created["created"])
        stored = portfolio.list_holdings()[0]
        self.assertEqual(stored["code"], "002583")
        self.assertEqual(stored["name"], "海能达")
        self.assertIsNone(stored["quantity"])
        self.assertIsNone(stored["cost"])
        quote_map = {
            "002583": quote_for(
                "002583",
                name="海能达",
                price=11.28,
                prev_close=10.25,
                high=11.28,
                average=11.0,
                change_pct=10.05,
                amount=185_000_000,
            )
        }
        with patch.object(portfolio.quotes, "fetch_quotes", return_value=quote_map):
            with patch.object(portfolio.fundflow, "fetch_intraday_fund_flow", return_value={"main_net": 20_000_000}):
                with patch.object(portfolio.technical, "fetch_technical", return_value=None):
                    payload = portfolio.analyze_holdings()
        item = payload["items"][0]
        self.assertEqual(item["name"], "海能达")
        self.assertIsNone(item["quantity"])
        self.assertIsNone(item["market_value"])
        self.assertIsNone(item["pnl"])
        self.assertIn("review", item)

    def test_technical_summary_exposes_five_and_ten_day_averages(self):
        summary = portfolio._technical_summary(
            {
                "macd": {},
                "moving_averages": [
                    {"period": 5, "value": 10.2, "position": "above"},
                    {"period": 10, "value": 10.5, "position": "below"},
                    {"period": 20, "value": 10.8, "position": "below"},
                ],
            }
        )
        self.assertEqual(
            summary["moving_averages"],
            [
                {"period": 5, "value": 10.2, "position": "above"},
                {"period": 10, "value": 10.5, "position": "below"},
            ],
        )

    def test_search_stocks_parses_tencent_stock_results(self):
        response = (
            'v_hint="sz~002583~\\u6d77\\u80fd\\u8fbe~hnd~GP-A^'
            'jj~002583~\\u6df1\\u8bc1\\u7ea2\\u5229~szh~JJ"'
        )
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return response.encode("ascii")

        with patch("lhb.portfolio.urllib.request.urlopen", return_value=FakeResponse()):
            result = portfolio.search_stocks("海能达")
        self.assertEqual(result["items"], [{
            "code": "002583",
            "name": "海能达",
            "market": "sz",
            "type": "GP-A",
            "pinyin": "hnd",
        }])

    def test_add_edit_delete_and_validation(self):
        self.assertEqual(portfolio.list_holdings(), [])
        created = portfolio.upsert_holding("300001", 1000, 10.5)
        self.assertTrue(created["created"])
        self.assertEqual(portfolio.list_holdings()[0]["quantity"], 1000)
        updated = portfolio.upsert_holding("300001", "2000", "10.25")
        self.assertFalse(updated["created"])
        stored = portfolio.list_holdings()
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0]["quantity"], 2000)
        self.assertEqual(stored[0]["cost"], 10.25)
        with self.assertRaises(portfolio.PortfolioError):
            portfolio.upsert_holding("300001", 0, 10)
        with self.assertRaises(portfolio.PortfolioError):
            portfolio.upsert_holding("ABC", 100, 10)
        self.assertTrue(portfolio.delete_holding("300001"))
        self.assertEqual(portfolio.list_holdings(), [])
        self.assertFalse(portfolio.delete_holding("300001"))

    def test_analysis_computes_pnl_weights_and_signals(self):
        portfolio.upsert_holding("300001", 1000, 10.0)
        portfolio.upsert_holding("300002", 1000, 10.5)
        quote_map = {
            "300001": quote_for(
                "300001",
                name="强势买入",
                price=11.0,
                prev_close=10.0,
                high=11.0,
                average=10.5,
                change_pct=10.0,
                amount=200_000_000,
            ),
            "300002": quote_for(
                "300002",
                name="冲高卖出",
                price=10.3,
                prev_close=10.0,
                high=11.0,
                average=10.9,
                change_pct=3.0,
                amount=100_000_000,
            ),
        }
        flows = {"300001": 4_000_000, "300002": -2_000_000}

        def fake_flow(code, *, quote=None):
            return {"main_net": flows[code]}

        def fake_technical(code, *, name=""):
            if code == "300001":
                return {
                    "as_of": "2026-12-17",
                    "ma_alignment": "多头排列",
                    "macd": {"signal": "金叉", "signal_key": "buy", "hist": 0.12},
                    "moving_averages": [
                        {"period": 20, "value": 10.2, "position": "above", "distance_pct": 7.8}
                    ],
                }
            return {
                "as_of": "2026-12-17",
                "ma_alignment": "空头排列",
                "macd": {"signal": "死叉", "signal_key": "sell", "hist": -0.08},
                "moving_averages": [
                    {"period": 20, "value": 11.5, "position": "below", "distance_pct": -10.4}
                ],
            }

        with patch.object(portfolio.quotes, "fetch_quotes", return_value=quote_map):
            with patch.object(portfolio.fundflow, "fetch_intraday_fund_flow", side_effect=fake_flow):
                with patch.object(portfolio.technical, "fetch_technical", side_effect=fake_technical):
                    payload = portfolio.analyze_holdings()

        summary = payload["summary"]
        self.assertEqual(summary["count"], 2)
        self.assertAlmostEqual(summary["market_value"], 21300.0)
        self.assertAlmostEqual(summary["cost"], 20500.0)
        self.assertAlmostEqual(summary["pnl"], 800.0)
        self.assertAlmostEqual(summary["today_pnl"], 1300.0)
        self.assertAlmostEqual(summary["today_pct"], 6.5)
        self.assertEqual(payload["priced_count"], 2)
        self.assertEqual(payload["unpriced_count"], 0)
        by_code = {item["code"]: item for item in payload["items"]}
        self.assertEqual(by_code["300001"]["signal"], "buy")
        self.assertEqual(by_code["300002"]["signal"], "sell")
        self.assertEqual(by_code["300001"]["review"]["key"], "hold")
        self.assertEqual(by_code["300002"]["review"]["key"], "exit")
        self.assertEqual(summary["review_counts"], {"hold": 1, "watch": 0, "caution": 0, "exit": 1})
        self.assertIn("300001", by_code)
        self.assertAlmostEqual(by_code["300001"]["weight_pct"], 11000 / 21300 * 100, places=2)

    def test_can_store_holding_without_cost(self):
        created = portfolio.upsert_holding("300003", 500)
        self.assertTrue(created["created"])
        self.assertIsNone(portfolio.list_holdings()[0]["cost"])
        quote_map = {
            "300003": quote_for(
                "300003",
                name="无成本持仓",
                price=10.0,
                prev_close=9.8,
                high=10.1,
                average=9.9,
                change_pct=2.04,
                amount=50_000_000,
            )
        }
        with patch.object(portfolio.quotes, "fetch_quotes", return_value=quote_map):
            with patch.object(
                portfolio.fundflow,
                "fetch_intraday_fund_flow",
                return_value={"main_net": 1_000_000},
            ):
                with patch.object(
                    portfolio.technical,
                    "fetch_technical",
                    return_value={
                        "as_of": "2026-12-17",
                        "ma_alignment": "均线交织",
                        "macd": {"signal": "偏多", "signal_key": "watch", "hist": 0.01},
                        "moving_averages": [
                            {"period": 20, "value": 9.8, "position": "above", "distance_pct": 2.0}
                        ],
                    },
                ):
                    payload = portfolio.analyze_holdings()
        item = payload["items"][0]
        self.assertIsNone(item["cost"])
        self.assertIsNone(item["pnl"])
        self.assertEqual(item["market_value"], 5000.0)
        self.assertIn("review", item)

    def test_missing_quote_falls_back_to_cost(self):
        portfolio.upsert_holding("300001", 100, 12.0)
        with patch.object(portfolio.quotes, "fetch_quotes", return_value={}):
            payload = portfolio.analyze_holdings()
        item = payload["items"][0]
        self.assertFalse(item["quote_available"])
        self.assertEqual(item["market_value"], 1200.0)
        self.assertEqual(item["pnl"], 0.0)
        self.assertIsNone(item["pnl_pct"])
        self.assertEqual(payload["summary"]["market_value"], 1200.0)
        self.assertEqual(payload["unpriced_count"], 1)
        self.assertTrue(payload["quote_error"])

    def test_bulk_import_merge_and_replace(self):
        portfolio.upsert_holding("300001", 100, 10.0)
        merged = portfolio.upsert_many(
            [
                {"code": "300001", "quantity": 200, "cost": 10.5},
                {"code": "300002", "quantity": 1000, "cost": 5.0},
            ],
            replace=False,
        )
        self.assertEqual(merged["created"], 1)
        self.assertEqual(merged["updated"], 1)
        self.assertEqual(merged["deleted"], 0)
        self.assertEqual(merged["count"], 2)
        stored = {item["code"]: item for item in portfolio.list_holdings()}
        self.assertEqual(stored["300001"]["quantity"], 200)
        self.assertEqual(stored["300002"]["quantity"], 1000)
        replaced = portfolio.upsert_many(
            [{"code": "600376", "quantity": 2000, "cost": 3.6}], replace=True
        )
        self.assertEqual(replaced["created"], 1)
        self.assertEqual(replaced["deleted"], 2)
        self.assertEqual([item["code"] for item in portfolio.list_holdings()], ["600376"])
        with self.assertRaises(portfolio.PortfolioError):
            portfolio.upsert_many(
                [
                    {"code": "600376", "quantity": 100, "cost": 3.5},
                    {"code": "600376", "quantity": 200, "cost": 3.6},
                ]
            )


if __name__ == "__main__":
    unittest.main()
