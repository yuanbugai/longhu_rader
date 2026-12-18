from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import duizi


class DuiziPatternTests(unittest.TestCase):
    def test_pattern_examples(self):
        self.assertEqual(duizi.pattern_of(18.88), "tail_pair")
        self.assertEqual(duizi.pattern_of(33.00), "tail_pair")
        self.assertEqual(duizi.pattern_of(123.55), "tail_pair")
        self.assertEqual(duizi.pattern_of(57.57), "repeat_pair")
        self.assertEqual(duizi.pattern_of(12.12), "repeat_pair")
        self.assertEqual(duizi.pattern_of(12.21), "mirror")
        self.assertEqual(duizi.pattern_of(22.22), "leopard")
        self.assertEqual(duizi.pattern_of(0.88), "tail_pair")
        self.assertIsNone(duizi.pattern_of(7.45))
        self.assertIsNone(duizi.pattern_of(18.87))

    def test_stage_high_warning(self):
        bars = {
            "bars": [
                {"date": "2026-12-16", "high": 18.50},
                {"date": "2026-12-17", "high": 18.88},
            ]
        }
        quote = {"high": 18.88, "price": 18.20, "timestamp": "2026-12-17 14:00:00"}
        with patch.object(duizi.local_kline, "load_bars", return_value=bars):
            warning = duizi.analyze_quote("000001", quote)
        self.assertIsNotNone(warning)
        self.assertEqual(warning["severity"], "warning")
        self.assertEqual(warning["label"], "对子顶警告")
        self.assertTrue(warning["stage_high"])
        self.assertEqual(warning["prior_high"], 18.5)
        self.assertIn("18.88", warning["detail"])
        self.assertIn("民间", warning["disclaimer"])

    def test_non_stage_high_is_a_notice(self):
        bars = {
            "bars": [
                {"date": "2026-12-16", "high": 20.50},
                {"date": "2026-12-17", "high": 18.88},
            ]
        }
        quote = {"high": 18.88, "timestamp": "2026-12-17 14:00:00"}
        with patch.object(duizi.local_kline, "load_bars", return_value=bars):
            warning = duizi.analyze_quote("000001", quote)
        self.assertIsNotNone(warning)
        self.assertEqual(warning["severity"], "notice")
        self.assertEqual(warning["label"], "对子数提示")
        self.assertFalse(warning["stage_high"])

    def test_ordinary_high_has_no_warning(self):
        quote = {"high": 18.87, "timestamp": "2026-12-17 14:00:00"}
        with patch.object(duizi.local_kline, "load_bars", return_value={"bars": []}):
            self.assertIsNone(duizi.analyze_quote("000001", quote))


if __name__ == "__main__":
    unittest.main()
