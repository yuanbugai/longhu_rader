from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import index_market


class IndexMarketTests(unittest.TestCase):
    @staticmethod
    def item(code: str, pct: float) -> dict:
        return {
            "code": code,
            "name": f"指数{code}",
            "price": 3000.0,
            "prev_close": 3000.0 / (1 + pct / 100),
            "change": pct * 30,
            "change_pct": pct,
            "timestamp": "2026-12-22 10:00:00",
        }

    def test_market_status_and_anomalies(self):
        payload = index_market._build_payload(
            [self.item("000001", -2.6), self.item("399001", -1.8)]
        )
        self.assertEqual(payload["status"]["key"], "weak")
        self.assertEqual(len(payload["anomalies"]), 2)
        self.assertTrue(all(item["tone"] == "down" for item in payload["anomalies"]))

    def test_index_thresholds(self):
        self.assertEqual(index_market._anomalies([self.item("000001", 1.6)])[0]["label"], "指数快速走强")
        self.assertEqual(index_market._anomalies([self.item("000001", -2.7)])[0]["label"], "指数大幅下挫")

    def test_get_market_status_returns_cached_payload(self):
        fake_items = [self.item(code, 0.5) for code, _, _ in index_market._INDICES]
        with patch.object(index_market, "_fetch_index", side_effect=fake_items):
            payload = index_market.get_market_status(force=True)
        self.assertEqual(payload["status"]["key"], "up")
        self.assertEqual(payload["items"][0]["code"], "000001")


if __name__ == "__main__":
    unittest.main()
