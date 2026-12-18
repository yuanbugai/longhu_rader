from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import fundflow


HISTORY_ROW = {
    "opendate": "2026-12-16",
    "trade": "11.2000",
    "changeratio": "-0.0996785",
    "netamount": "-1273246104.2300",
    "r0": "1402687223.0500",
    "r1": "384385772.5000",
    "r2": "78528101.0000",
    "r3": "37683554.0000",
    "r0_net": "-972707384.7300",
    "r1_net": "-189544227.5000",
    "r2_net": "-73310938.0000",
    "r3_net": "-37683554.0000",
}


class FundFlowTests(unittest.TestCase):
    def test_history_day_is_split_into_inflow_and_outflow(self):
        day = fundflow._day_from_history(HISTORY_ROW)
        self.assertEqual(day["date"], "2026-12-16")
        self.assertEqual(day["close"], 11.2)
        self.assertAlmostEqual(day["change_pct"], -9.96785, places=3)
        self.assertEqual(day["session"], "收盘")
        categories = day["categories"]
        for key in ("super_large", "large", "medium", "small"):
            item = categories[key]
            self.assertAlmostEqual(item["inflow"] - item["outflow"], item["net"], places=2)
        self.assertAlmostEqual(
            day["total_inflow"] + day["total_outflow"],
            sum(
                float(HISTORY_ROW[prefix])
                for prefix in ("r0", "r1", "r2", "r3")
            ),
            places=2,
        )
        self.assertAlmostEqual(day["total_net"], -1273246104.23, places=2)
        self.assertAlmostEqual(day["main_net"], -1162251612.23, places=2)

    def test_current_day_uses_direct_inflow_outflow(self):
        current = {
            "r0_in": "473158161.6900",
            "r0_out": "526317280.7600",
            "r1_in": "223670756.8800",
            "r1_out": "267252389.8400",
            "r2_in": "38941347.7700",
            "r2_out": "43231458.0400",
            "r3_in": "2945001.0000",
            "r3_out": "2518050.0000",
            "changeratio": "-0.1",
            "trade": "10.0800",
        }
        quote = {
            "timestamp": "2026-12-17 12:05:42",
            "price": 10.08,
            "change_pct": -10.0,
        }
        day = fundflow._day_from_current(current, quote)
        self.assertEqual(day["date"], "2026-12-17")
        self.assertTrue(day["intraday"])
        self.assertEqual(day["close"], 10.08)
        self.assertAlmostEqual(day["total_inflow"], 738715267.34, places=2)
        self.assertAlmostEqual(day["total_outflow"], 839319178.64, places=2)
        self.assertAlmostEqual(day["total_net"], -100603911.30, places=2)

    def test_summary_uses_trailing_days(self):
        days = [
            {"date": f"2026-12-{10 + index:02d}", "main_net": index * 100.0, "total_inflow": 1.0, "total_outflow": 2.0, "total_net": index * 10.0}
            for index in range(10)
        ]
        summary = fundflow._summarize(days)
        self.assertEqual(summary["days"], 10)
        self.assertEqual(summary["main_net_5d"], sum(range(5, 10)) * 100.0)
        self.assertEqual(summary["main_net_10d"], sum(range(10)) * 100.0)
        self.assertEqual(summary["total_inflow_5d"], 5.0)

    def test_intraday_flow_reuses_quote_without_history(self):
        current = {
            "r0_in": "100",
            "r0_out": "40",
            "r1_in": "20",
            "r1_out": "30",
            "r2_in": "5",
            "r2_out": "4",
            "r3_in": "2",
            "r3_out": "1",
        }
        quote = {"timestamp": "2026-12-17 14:30:00", "price": 10.0, "change_pct": 5.0}
        fundflow._current_cache.clear()
        with patch.object(fundflow, "_fetch_current", return_value=current):
            day = fundflow.fetch_intraday_fund_flow("000555", quote=quote)
        self.assertEqual(day["date"], "2026-12-17")
        self.assertTrue(day["intraday"])
        self.assertAlmostEqual(day["main_net"], 50.0)
        self.assertEqual(day["categories"]["small"]["net"], 1.0)


if __name__ == "__main__":
    unittest.main()
