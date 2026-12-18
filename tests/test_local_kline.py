from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import local_kline, technical


class LocalKlineTests(unittest.TestCase):
    def setUp(self):
        local_kline.reset_cache()
        technical._cache.clear()

    def tearDown(self):
        technical._cache.clear()

    def test_research_and_coverage_files_supply_bars(self):
        research = local_kline.load_bars("002467", require_fresh=False)
        self.assertIsNotNone(research)
        self.assertGreaterEqual(len(research["bars"]), 60)
        self.assertIn("本机", research["source"])
        coverage = local_kline.load_bars("002579", require_fresh=False)
        self.assertIsNotNone(coverage)
        self.assertGreaterEqual(len(coverage["bars"]), 35)
        self.assertIsNone(local_kline.load_bars("999999", require_fresh=False))

    def test_technical_uses_local_cache_without_external_kline(self):
        real_loader = local_kline.load_bars

        def load_fresh(code, *, require_fresh=False, limit=160):
            return real_loader(code, require_fresh=False, limit=limit)

        fake_quote = {
            "price": 7.45,
            "timestamp": "2026-12-17 13:40:00",
            "source": "test",
            "is_stale": False,
        }
        with patch.object(
            technical, "fetch_kline", side_effect=technical.TechnicalError("offline")
        ), patch.object(
            technical.local_kline, "load_bars", side_effect=load_fresh
        ), patch.object(
            technical.quotes, "fetch_quote", return_value=fake_quote
        ):
            result = technical.fetch_technical("002467")
        self.assertIn("本机", result["source"])
        self.assertEqual(result["current_price"], 7.45)
        self.assertGreaterEqual(result["bars"], 60)
        self.assertTrue(result["moving_averages"])
        self.assertTrue(result["macd"]["signal"])

    def test_technical_falls_back_to_local_after_remote_failure(self):
        real_loader = local_kline.load_bars

        def load_fallback_only(code, *, require_fresh=False, limit=160):
            if require_fresh:
                return None
            return real_loader(code, require_fresh=False, limit=limit)

        fake_quote = {
            "price": 7.45,
            "timestamp": "2026-12-17 13:40:00",
            "source": "test",
            "is_stale": False,
        }
        with patch.object(
            technical, "fetch_kline", side_effect=technical.TechnicalError("offline")
        ), patch.object(
            technical.local_kline, "load_bars", side_effect=load_fallback_only
        ), patch.object(
            technical.quotes, "fetch_quote", return_value=fake_quote
        ):
            result = technical.fetch_technical("002467")
        self.assertIn("本机", result["source"])
        self.assertGreaterEqual(result["bars"], 60)


if __name__ == "__main__":
    unittest.main()
