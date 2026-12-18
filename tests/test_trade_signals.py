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


if __name__ == "__main__":
    unittest.main()
