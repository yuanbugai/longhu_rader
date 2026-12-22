from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import fundflow


class StockFlowSignalTests(unittest.TestCase):
    def test_signal_label_matrix_for_flow_and_price(self):
        cases = (
            (100.0, 1.0, "看多"),
            (100.0, -1.0, "观察"),
            (-100.0, 1.0, "风险"),
            (-100.0, -1.0, "看空"),
        )
        for net, change, label in cases:
            with self.subTest(net=net, change=change):
                day = {
                    "date": "2026-12-22",
                    "source": "sina_current",
                    "main_net": net,
                    "total_net": net,
                    "change_pct": change,
                }
                result = fundflow.classify_flow_price(day, change)
                self.assertEqual(result["key"], label)

    def test_missing_flow_does_not_make_directional_call(self):
        result = fundflow.classify_flow_price(None, 2.0)
        self.assertEqual(result["key"], "数据不足")

    def test_signal_uses_total_net_when_main_net_missing(self):
        result = fundflow.classify_flow_price({"total_net": -20.0}, -1.0)
        self.assertEqual(result["key"], "看空")


if __name__ == "__main__":
    unittest.main()
