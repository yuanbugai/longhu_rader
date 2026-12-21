from __future__ import annotations

import sqlite3
import unittest
from unittest import mock

from lhb import analytics, db, roster as roster_mod


class StockDetailEventsOrderTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(db.SCHEMA)
        daily_rows = [
            ("2026-12-10", "600001", "测试股份", 10.0, 5.0, 1000.0, 200.0, 800.0, "测试原因"),
            ("2026-12-15", "600001", "测试股份", 11.0, 5.0, 2000.0, 500.0, 1500.0, "测试原因"),
            ("2026-12-17", "600001", "测试股份", 10.5, -2.0, 300.0, 3000.0, -2700.0, "测试原因"),
        ]
        self.conn.executemany(
            """
            INSERT INTO lhb_stock_daily
                (trade_date, code, name, close, change_rate, buy_amt, sell_amt, net_amt, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            daily_rows,
        )
        event_rows = [
            ("2026-12-10", "600001", "测试股份", "seat-a", None, "测试证券营业部", 1000.0, 200.0, 800.0, 10.0, 5.0, "测试原因"),
            ("2026-12-15", "600001", "测试股份", "seat-a", None, "测试证券营业部", 2000.0, 500.0, 1500.0, 11.0, 5.0, "测试原因"),
            ("2026-12-17", "600001", "测试股份", "seat-a", None, "测试证券营业部", 300.0, 3000.0, -2700.0, 10.5, -2.0, "测试原因"),
        ]
        self.conn.executemany(
            """
            INSERT INTO seat_events
                (trade_date, code, name, seat_key, dept_code, dept_name,
                 buy_amt, sell_amt, net_amt, close, change_rate, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            event_rows,
        )
        self.roster = roster_mod.build_roster(
            {
                "aliases": [
                    {
                        "alias": "测试游资",
                        "style": "一线游资",
                        "seats": [{"name": "测试证券营业部", "confidence": "高"}],
                    }
                ]
            }
        )

    def tearDown(self):
        self.conn.close()

    def test_position_events_are_latest_first_while_curve_stays_ascending(self):
        with mock.patch.object(analytics, "load_roster", return_value=self.roster):
            result = analytics.get_stock_detail(
                self.conn, "600001", as_of="2026-12-17", window_days=30
            )
        self.assertEqual(len(result["positions"]), 1)
        position = result["positions"][0]
        self.assertEqual(
            [item["trade_date"] for item in position["events"]],
            ["2026-12-17", "2026-12-15", "2026-12-10"],
        )
        self.assertAlmostEqual(position["events"][0]["net_amt"], -2700.0)
        curve_dates = [item["date"] for item in position["curve"]]
        self.assertEqual(curve_dates, sorted(curve_dates))


if __name__ == "__main__":
    unittest.main()
