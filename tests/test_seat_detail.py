from __future__ import annotations

import sqlite3
import unittest
from unittest import mock

from lhb import analytics, db, roster as roster_mod


class SeatDetailEnrichmentTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(db.SCHEMA)
        daily_rows = [
            ("2026-12-10", "600001", "测试股份", 10.0, 5.0, 1000.0, 200.0, 800.0, "测试原因"),
            ("2026-12-15", "600001", "测试股份", 11.0, 5.0, 2000.0, 500.0, 1500.0, "测试原因"),
            ("2026-12-17", "600001", "测试股份", 10.5, -4.55, 300.0, 3000.0, -2700.0, "测试原因"),
            ("2026-12-16", "600002", "样本科技", 20.0, 1.0, 500.0, 100.0, 400.0, "测试原因"),
            ("2026-12-17", "600002", "样本科技", 22.0, 10.0, 800.0, 100.0, 700.0, "测试原因"),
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
            ("2026-12-17", "600001", "测试股份", "seat-a", None, "测试证券营业部", 300.0, 3000.0, -2700.0, 10.5, -4.55, "测试原因"),
            ("2026-12-17", "600002", "样本科技", "seat-a", None, "测试证券营业部", 800.0, 100.0, 700.0, 22.0, 10.0, "测试原因"),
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

    def test_positions_include_latest_event_and_change_pct(self):
        with mock.patch.object(analytics, "load_roster", return_value=self.roster):
            result = analytics.get_seat_detail(
                self.conn, "测试游资", as_of="2026-12-17", window_days=30
            )
        positions = {item["code"]: item for item in result["positions"]}
        self.assertEqual(set(positions), {"600001", "600002"})

        first = positions["600001"]
        self.assertEqual(first["latest_event"]["trade_date"], "2026-12-17")
        self.assertAlmostEqual(first["latest_event"]["net_amt"], -2700.0)
        self.assertAlmostEqual(first["change_pct"], (10.5 / 11.0 - 1.0) * 100.0)

        second = positions["600002"]
        self.assertEqual(second["latest_event"]["trade_date"], "2026-12-17")
        self.assertAlmostEqual(second["latest_event"]["net_amt"], 700.0)
        self.assertAlmostEqual(second["change_pct"], 10.0)


if __name__ == "__main__":
    unittest.main()
