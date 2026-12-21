from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import trade_signals


def make_quote(
    *,
    name: str,
    price: float,
    prev_close: float,
    high: float,
    average: float,
    change_pct: float,
    amount: float,
    high_gain: float | None = None,
) -> dict:
    return {
        "code": "",
        "name": name,
        "price": price,
        "prev_close": prev_close,
        "high": high,
        "average_price": average,
        "change_pct": change_pct,
        "amount": amount,
        "volume_ratio": 1.2,
        "turnover": 10.0,
        "limit_up": None,
        "timestamp": "2026-12-17 14:30:00",
        "is_stale": False,
        "high_gain": high_gain,
    }


class TradeSignalTests(unittest.TestCase):
    def build(self, quotes: dict, flows: dict):
        def fake_flow(code, *, quote=None):
            return {"main_net": flows[code]}

        with patch.object(trade_signals.quotes, "fetch_quotes", return_value=quotes):
            with patch.object(
                trade_signals.fundflow,
                "fetch_intraday_fund_flow",
                side_effect=fake_flow,
            ):
                return trade_signals.build_signals(
                    list(quotes),
                    {},
                    generated_at="2026-12-17T14:30:00+08:00",
                )

    def test_separates_confirmed_sell_and_buy(self):
        quotes = {
            "300001": make_quote(
                name="强势买入",
                price=11.0,
                prev_close=10.0,
                high=11.0,
                average=10.5,
                change_pct=10.0,
                amount=200_000_000,
            ),
            "300002": make_quote(
                name="冲高卖出",
                price=10.3,
                prev_close=10.0,
                high=11.0,
                average=10.9,
                change_pct=3.0,
                amount=100_000_000,
            ),
            "300003": make_quote(
                name="回落但流入",
                price=10.3,
                prev_close=10.0,
                high=11.0,
                average=10.9,
                change_pct=3.0,
                amount=100_000_000,
            ),
            "300004": make_quote(
                name="强势但流出",
                price=11.0,
                prev_close=10.0,
                high=11.0,
                average=10.5,
                change_pct=10.0,
                amount=200_000_000,
            ),
        }
        flows = {"300001": 4_000_000, "300002": -2_000_000, "300003": 2_000_000, "300004": -2_000_000}
        payload = self.build(quotes, flows)
        self.assertEqual([item["code"] for item in payload["buy"]["items"]], ["300001"])
        self.assertEqual([item["code"] for item in payload["sell"]["items"]], ["300002"])
        self.assertEqual(payload["sell"]["candidate_count"], 2)
        self.assertEqual(payload["buy"]["candidate_count"], 2)
        self.assertAlmostEqual(payload["sell"]["items"][0]["main_net_ratio"], -2.0, places=2)
        self.assertFalse(payload["partial"])

    def test_buy_requires_price_near_high(self):
        quotes = {
            "300001": make_quote(
                name="冲高回落",
                price=10.7,
                prev_close=10.0,
                high=11.0,
                average=10.2,
                change_pct=7.0,
                amount=200_000_000,
            )
        }
        payload = self.build(quotes, {"300001": 1_000_000})
        self.assertEqual(payload["buy"]["count"], 0)

    def test_evaluate_position_requires_flow_confirmation(self):
        sell_quote = make_quote(
            name="冲高卖出",
            price=10.3,
            prev_close=10.0,
            high=11.0,
            average=10.9,
            change_pct=3.0,
            amount=100_000_000,
        )
        structure_only = trade_signals.evaluate_position(sell_quote)
        self.assertEqual(structure_only["structure"], "sell")
        self.assertIsNone(structure_only["signal"])
        confirmed = trade_signals.evaluate_position(sell_quote, -2_000_000)
        self.assertEqual(confirmed["signal"], "sell")
        rejected = trade_signals.evaluate_position(sell_quote, 2_000_000)
        self.assertIsNone(rejected["signal"])


class PreviousSignalTests(unittest.TestCase):
    def setUp(self):
        trade_signals.reset_previous_cache()

    def bars(self) -> dict[str, list[dict]]:
        def bar(date: str, high: float, low: float, close: float) -> dict:
            return {"date": date, "open": low, "high": high, "low": low, "close": close}

        return {
            "300001": [
                bar("2026-12-17", 10.2, 9.9, 10.0),
                bar("2026-12-18", 11.0, 10.6, 11.0),
                bar("2026-12-21", 11.5, 11.0, 11.2),
            ],
            "300002": [
                bar("2026-12-17", 10.2, 9.9, 10.0),
                bar("2026-12-18", 11.0, 9.5, 10.2),
                bar("2026-12-21", 10.3, 10.0, 10.1),
            ],
            "300003": [
                bar("2026-12-17", 10.2, 9.9, 10.0),
                bar("2026-12-18", 11.0, 10.6, 11.0),
                bar("2026-12-21", 11.1, 10.8, 11.0),
            ],
        }

    def flows(self) -> dict[str, dict]:
        def day(main_net: float, amount: float) -> dict:
            return {
                "days": [
                    {
                        "date": "2026-12-18",
                        "main_net": main_net,
                        "total_inflow": amount / 2.0,
                        "total_outflow": amount / 2.0,
                    }
                ]
            }

        return {
            "300001": day(4_000_000, 200_000_000),
            "300002": day(-2_000_000, 100_000_000),
            "300003": day(-3_000_000, 200_000_000),
        }

    def test_builds_previous_day_buy_and_sell_windows(self):
        flows = self.flows()
        with patch.object(
            trade_signals.fundflow,
            "fetch_fund_flow",
            side_effect=lambda code, days=8: flows[code],
        ):
            payload = trade_signals.build_previous_signals(
                ["300001", "300002", "300003"],
                {"300001": "前日买入", "300002": "前日卖出", "300003": "流入不足"},
                bars_by_code=self.bars(),
                today="2026-12-21",
                generated_at="2026-12-21T14:00:00+08:00",
                use_cache=False,
            )
        self.assertEqual(payload["date"], "2026-12-18")
        self.assertEqual([item["code"] for item in payload["buy"]["items"]], ["300001"])
        self.assertEqual([item["code"] for item in payload["sell"]["items"]], ["300002"])
        self.assertEqual(payload["buy"]["candidate_count"], 2)
        self.assertEqual(payload["sell"]["candidate_count"], 1)
        self.assertAlmostEqual(payload["buy"]["items"][0]["main_net_ratio"], 2.0, places=2)
        self.assertAlmostEqual(payload["sell"]["items"][0]["main_net_ratio"], -2.0, places=2)
        self.assertAlmostEqual(payload["sell"]["items"][0]["price"], 10.2)
        self.assertFalse(payload["partial"])
        self.assertIn("前一日", payload["note"])

    def test_previous_day_payload_is_cached(self):
        flows = self.flows()
        calls = []

        def fake_flow(code, days=8):
            calls.append(code)
            return flows[code]

        with patch.object(trade_signals.fundflow, "fetch_fund_flow", side_effect=fake_flow):
            first = trade_signals.build_previous_signals(
                ["300001", "300002", "300003"],
                {},
                bars_by_code=self.bars(),
                today="2026-12-21",
                generated_at="2026-12-21T14:00:00+08:00",
            )
            second = trade_signals.build_previous_signals(
                ["300001", "300002", "300003"],
                {},
                bars_by_code=self.bars(),
                today="2026-12-21",
                generated_at="2026-12-21T14:01:00+08:00",
            )
        self.assertIs(first, second)
        self.assertEqual(sorted(calls), ["300001", "300002", "300003"])

    def test_with_today_performance_adds_today_move_without_mutating_cache(self):
        flows = self.flows()
        with patch.object(
            trade_signals.fundflow,
            "fetch_fund_flow",
            side_effect=lambda code, days=8: flows[code],
        ):
            payload = trade_signals.build_previous_signals(
                ["300001", "300002"],
                {},
                bars_by_code=self.bars(),
                today="2026-12-21",
                generated_at="2026-12-21T14:00:00+08:00",
                use_cache=False,
            )
        enriched = trade_signals.with_today_performance(
            payload,
            {"300001": {"price": 11.5, "change_pct": 4.55}},
            bars_by_code=self.bars(),
        )
        buy_item = enriched["buy"]["items"][0]
        self.assertEqual(buy_item["today_price"], 11.5)
        self.assertEqual(buy_item["today_change_pct"], 4.55)
        sell_item = enriched["sell"]["items"][0]
        self.assertEqual(sell_item["today_price"], 10.1)
        self.assertAlmostEqual(sell_item["today_change_pct"], -0.98, places=2)
        self.assertNotIn("today_change_pct", payload["buy"]["items"][0])


if __name__ == "__main__":
    unittest.main()
