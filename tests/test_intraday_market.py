from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import intraday_market


class IntradayMarketTests(unittest.TestCase):
    def test_parse_time(self):
        self.assertEqual(intraday_market._parse_time(92500), ("09:25", 33900))
        self.assertEqual(intraday_market._parse_time("141537"), ("14:15", 51337))
        self.assertEqual(intraday_market._parse_time(""), ("", 0))

    def test_build_groups_and_sorts_events(self):
        events = [
            {
                "code": "002467",
                "name": "二六三",
                "type_code": "8201",
                "label": "火箭发射",
                "tone": "up",
                "time": "10:00",
                "time_seconds": 36000,
                "tm": "100000",
            },
            {
                "code": "002467",
                "name": "二六三",
                "type_code": "4",
                "label": "封涨停板",
                "tone": "up",
                "time": "10:05",
                "time_seconds": 36300,
                "tm": "100500",
            },
            {
                "code": "002467",
                "name": "二六三",
                "type_code": "8201",
                "label": "火箭发射",
                "tone": "up",
                "time": "10:00",
                "time_seconds": 36000,
                "tm": "100000",
            },
            {
                "code": "002642",
                "name": "荣联科技",
                "type_code": "8",
                "label": "封跌停板",
                "tone": "down",
                "time": "10:02",
                "time_seconds": 36120,
                "tm": "100200",
            },
            {
                "code": "999999",
                "name": "外部股票",
                "type_code": "8201",
                "label": "火箭发射",
                "tone": "up",
                "time": "10:10",
                "time_seconds": 36600,
                "tm": "101000",
            },
        ]
        fake = {
            "events": events,
            "errors": [],
            "generated_at": "2026-12-17T14:20:00+08:00",
        }
        with patch.object(intraday_market, "_load_events", return_value=fake):
            payload = intraday_market.build_anomalies(
                {"002467", "002642"},
                {"002467": "二六三", "002642": "荣联科技"},
            )
        self.assertEqual(payload["total"], 2)
        self.assertEqual(payload["universe"], 2)
        self.assertEqual([item["code"] for item in payload["items"]], ["002467", "002642"])
        first = payload["items"][0]
        self.assertEqual(first["latest_time"], "10:05")
        self.assertEqual(first["latest_label"], "封涨停板")
        self.assertEqual(first["latest_type_code"], "4")
        self.assertEqual(first["event_count"], 2)
        self.assertEqual(len(first["tags"]), 2)
        self.assertEqual({tag["type_code"] for tag in first["tags"]}, {"8201", "4"})

    def test_empty_scope_does_not_use_feed(self):
        payload = intraday_market.build_anomalies(set())
        self.assertEqual(payload["total"], 0)
        self.assertEqual(payload["items"], [])


if __name__ == "__main__":
    unittest.main()
