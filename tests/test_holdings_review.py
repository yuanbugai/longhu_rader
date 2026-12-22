from __future__ import annotations

import unittest

from lhb import holdings_review


class HoldingsReviewTests(unittest.TestCase):
    def test_sell_signal_and_bearish_technical_lead_to_exit(self):
        item = {
            "signal": "sell",
            "structure": "sell",
            "main_net": -20_000_000,
            "main_net_ratio": -4.5,
            "change_pct": -6.2,
        }
        technical = {
            "ma_alignment": "空头排列",
            "macd_signal": "死叉",
            "macd_signal_key": "sell",
            "ma20_position": "below",
            "ma20_distance_pct": -8.0,
        }
        review = holdings_review.evaluate_holding(item, technical)
        self.assertEqual(review["key"], "exit")
        self.assertEqual(review["label"], "考虑退出")
        self.assertLess(review["score"], 32)
        texts = " ".join(reason["text"] for reason in review["reasons"])
        self.assertIn("卖出提示", texts)
        self.assertIn("均线空头排列", texts)
        self.assertIn("MACD 死叉", texts)

    def test_buy_signal_and_bullish_technical_support_hold(self):
        item = {
            "signal": "buy",
            "structure": "buy",
            "main_net": 15_000_000,
            "main_net_ratio": 3.2,
            "change_pct": 8.1,
        }
        technical = {
            "ma_alignment": "多头排列",
            "macd_signal": "金叉",
            "macd_signal_key": "buy",
            "ma20_position": "above",
            "ma20_distance_pct": 5.0,
        }
        review = holdings_review.evaluate_holding(item, technical)
        self.assertEqual(review["key"], "hold")
        self.assertEqual(review["label"], "继续持有")
        self.assertGreaterEqual(review["score"], 62)

    def test_missing_signals_fall_back_to_watch(self):
        review = holdings_review.evaluate_holding({"change_pct": 0.5}, None)
        self.assertEqual(review["key"], "watch")
        self.assertEqual(review["label"], "持有观察")
        self.assertFalse(review["technical_available"])
        self.assertTrue(review["summary"])


if __name__ == "__main__":
    unittest.main()
