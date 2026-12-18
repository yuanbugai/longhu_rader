from __future__ import annotations

import sqlite3
import unittest

from lhb import analytics


class StockLhbDailyTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE lhb_stock_daily (
                trade_date TEXT,
                code TEXT,
                name TEXT,
                buy_amt REAL,
                sell_amt REAL,
                net_amt REAL,
                deal_amt REAL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE seat_events (
                trade_date TEXT,
                code TEXT,
                seat_key TEXT,
                dept_name TEXT,
                buy_amt REAL,
                sell_amt REAL,
                net_amt REAL
            )
            """
        )
        rows = [
            ("2026-12-14", "600719", "大连热电", 39483837.24, 11397836.0, 28086001.24, 200000000.0),
            ("2026-12-15", "600719", "大连热电", 26338276.0, 14303804.0, 12034472.0, 180000000.0),
            ("2026-12-16", "600719", "大连热电", 83115649.12, 121622202.89, -38506553.77, 300000000.0),
            ("2026-12-16", "600719", "大连热电", 1000000.0, 0.0, 1000000.0, 0.0),
            ("2026-12-17", "000001", "平安银行", 1.0, 2.0, -1.0, 3.0),
        ]
        self.conn.executemany("INSERT INTO lhb_stock_daily VALUES (?,?,?,?,?,?,?)", rows)
        self.conn.executemany(
            "INSERT INTO seat_events VALUES (?,?,?,?,?,?,?)",
            [
                ("2026-12-16", "600719", "seat-a", "测试买入营业部", 500.0, 0.0, 500.0),
                ("2026-12-16", "600719", "seat-b", "测试卖出营业部", 0.0, 300.0, -300.0),
            ],
        )

    def tearDown(self):
        self.conn.close()

    def test_aggregates_rows_per_day_in_ascending_order(self):
        result = analytics.get_stock_lhb_daily(self.conn, "600719")
        self.assertEqual([item["date"] for item in result], ["2026-12-14", "2026-12-15", "2026-12-16"])
        merged = result[-1]
        self.assertAlmostEqual(merged["buy_amt"], 84115649.12, places=2)
        self.assertAlmostEqual(merged["sell_amt"], 121622202.89, places=2)
        self.assertAlmostEqual(merged["net_amt"], -37506553.77, places=2)
        self.assertEqual(len(merged["seats"]), 2)
        self.assertEqual(merged["seats"][0]["dept_name"], "测试买入营业部")
        self.assertEqual(merged["seats"][1]["dept_name"], "测试卖出营业部")

    def test_unknown_code_returns_empty(self):
        self.assertEqual(analytics.get_stock_lhb_daily(self.conn, "999999"), [])


if __name__ == "__main__":
    unittest.main()
