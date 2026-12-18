from __future__ import annotations

import unittest

from lhb.analytics import compute_position_metrics


def event(trade_date, buy, sell, close, **extra):
    return {
        "trade_date": trade_date,
        "buy_amt": buy,
        "sell_amt": sell,
        "close": close,
        **extra,
    }


class CostModelTests(unittest.TestCase):
    def test_matches_conversation_example(self):
        """中京电子 · 国新证券北京分公司，2026-11-19 ~ 2026-12-16。"""

        events = [
            event("2026-11-19", 76978793, 0, 12.17),
            event("2026-11-20", 77003706, 24925572, 13.39),
            event("2026-11-23", 2892, 65271176, 14.73),
            event("2026-12-10", 75558170, 6660, 16.82),
            event("2026-12-16", 81175123, 9390, 15.65),
        ]
        metrics = compute_position_metrics(events, 15.65)
        self.assertAlmostEqual(metrics["net_weighted_cost"], 14.5745607, places=5)
        self.assertAlmostEqual(metrics["buy_weighted_cost"], 14.5122693, places=5)
        self.assertAlmostEqual(metrics["fifo_cost"], 15.1422127, places=5)
        self.assertEqual(metrics["status"], "holding")
        self.assertGreater(metrics["fifo_remaining_qty"], 0)
        self.assertAlmostEqual(metrics["fifo_pnl_pct"], 3.353455, places=4)

    def test_fifo_sells_old_lots_before_todays_buy(self):
        events = [
            event("2026-12-01", 10000, 0, 10),
            event("2026-12-02", 6000, 5000, 12),
        ]
        metrics = compute_position_metrics(events, 12)
        # 12/2 先卖出 5000/12 股旧仓，再买入 500 股；
        # 剩余 (583.333@10 + 500@12) / 1083.333 = 10.9230769。
        self.assertAlmostEqual(metrics["fifo_cost"], 10.923076923, places=6)
        self.assertAlmostEqual(metrics["fifo_remaining_qty"], 1083.3333333, places=5)
        self.assertEqual(metrics["uncovered_sell_amt"], 0)
        self.assertEqual(metrics["status"], "holding")

    def test_uncovered_sell_is_flagged(self):
        events = [
            event("2026-12-01", 1000, 0, 10),
            event("2026-12-02", 0, 3000, 12),
        ]
        metrics = compute_position_metrics(events, 12)
        self.assertEqual(metrics["status"], "closed")
        self.assertIsNone(metrics["fifo_cost"])
        self.assertAlmostEqual(metrics["uncovered_sell_amt"], 1800.0, places=4)
        self.assertEqual(metrics["fifo_remaining_qty"], 0)

    def test_sell_only_has_no_buy_status(self):
        metrics = compute_position_metrics([event("2026-12-02", 0, 3000, 12)], 12)
        self.assertEqual(metrics["status"], "no_buy")
        self.assertIsNone(metrics["fifo_cost"])
        self.assertIsNone(metrics["net_weighted_cost"])
        self.assertEqual(metrics["status_label"], "区间内无买入")

    def test_net_weighted_invalid_when_net_sell(self):
        metrics = compute_position_metrics(
            [
                event("2026-12-01", 1000, 0, 10),
                event("2026-12-02", 0, 2000, 12),
            ],
            12,
        )
        self.assertIsNone(metrics["net_weighted_cost"])
        self.assertAlmostEqual(metrics["buy_weighted_cost"], 10.0)

    def test_missing_price_is_handled(self):
        metrics = compute_position_metrics([event("2026-12-01", 1000, 0, 0)], 10)
        self.assertEqual(metrics["status"], "no_price")
        self.assertIsNone(metrics["buy_weighted_cost"])

    def test_ordering_is_independent_of_input_order(self):
        events = [
            event("2026-12-02", 6000, 5000, 12),
            event("2026-12-01", 10000, 0, 10),
        ]
        metrics = compute_position_metrics(events, 12)
        self.assertAlmostEqual(metrics["fifo_cost"], 10.923076923, places=6)


if __name__ == "__main__":
    unittest.main()
