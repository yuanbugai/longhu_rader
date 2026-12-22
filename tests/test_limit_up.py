from __future__ import annotations

import unittest

from lhb import limit_up


class LimitUpTests(unittest.TestCase):
    def test_sprint_filters_candidates_near_limit(self):
        rows = [
            {"f12": "000001", "f14": "平安银行", "f2": "10.80", "f3": "8.00", "f18": "10.00", "f8": "3.2"},
            {"f12": "000002", "f14": "万科A", "f2": "10.20", "f3": "2.00", "f18": "10.00"},
            {"f12": "300001", "f14": "特锐德", "f2": "10.50", "f3": "5.00", "f18": "10.00"},
            {"f12": "000003", "f14": "候选远离涨停", "f2": "9.80", "f3": "4.80", "f18": "10.00"},
        ]

        items = limit_up._sprint_from_clist(rows)

        self.assertEqual([item["code"] for item in items], ["000001"])
        self.assertEqual(items[0]["distance_pct"], 1.82)

    def test_build_payload_contains_six_tabs_and_historical_sprint(self):
        payload = limit_up._build_payload(
            "20261218",
            today_compact="20261221",
            zt_rows=[
                {"c": "000001", "n": "平安银行", "p": 11000, "ztp": 11000, "zdp": 10, "lbc": 2, "fund": 1000000}
            ],
            zb_rows=[],
            qs_rows=[
                {"c": "000002", "n": "万科A", "p": 10800, "ztp": 11000, "zdp": 8, "amount": 3000000}
            ],
            clist_rows=[],
            quote_map={},
            errors=[],
        )

        self.assertEqual(list(payload["tabs"]), ["auction", "zt", "sprint", "lianban", "zb", "qs"])
        self.assertEqual(payload["date"], "2026-12-18")
        self.assertEqual(payload["tabs"]["lianban"]["count"], 1)
        self.assertEqual(payload["tabs"]["sprint"]["count"], 1)
        self.assertEqual(payload["tabs"]["sprint"]["items"][0]["code"], "000002")

    def test_normalize_date_rejects_invalid_values(self):
        today = limit_up.datetime(2026, 12, 21)
        with self.assertRaises(limit_up.LimitUpError):
            limit_up._normalize_date("2026-02-30", today)


if __name__ == "__main__":
    unittest.main()
