from __future__ import annotations

import unittest

from lhb import technical


def make_bars(closes: list[float]) -> list[dict]:
    return [
        {"date": f"2026-{10 + (index // 28):02d}-{(index % 28) + 1:02d}", "close": value}
        for index, value in enumerate(closes)
    ]


class TechnicalTests(unittest.TestCase):
    def test_compute_moving_averages_and_nearest(self):
        closes = [float(index + 1) for index in range(70)]
        result = technical.compute_technical(
            make_bars(closes),
            current_price=70.5,
            code="000001",
            name="测试",
            source="测试日K",
            price_timestamp="2026-12-17 14:00:00",
        )
        ma = {item["period"]: item for item in result["moving_averages"]}
        self.assertAlmostEqual(ma[5]["value"], (67 + 68 + 69 + 70 + 70.5) / 5, places=2)
        self.assertEqual(ma[5]["position"], "above")
        self.assertEqual(result["nearest"]["period"], 5)
        self.assertIn("多头排列", result["ma_alignment"])
        self.assertTrue(any(item["is_nearest"] for item in result["moving_averages"]))

    def test_macd_bullish_series(self):
        closes = [10 + index * 0.08 for index in range(80)]
        result = technical.compute_technical(make_bars(closes), current_price=16.5)
        self.assertGreater(result["macd"]["dif"], 0)
        self.assertIn(result["macd"]["signal_key"], {"buy", "hold", "watch", "sell"})
        self.assertIn(result["macd"]["bias"], {"偏多", "偏空", "中性", "中性偏多", "中性偏空"})
        self.assertTrue(result["macd"]["advice"])

    def test_macd_bearish_series(self):
        closes = [30 - index * 0.1 for index in range(80)]
        result = technical.compute_technical(make_bars(closes), current_price=21.0)
        self.assertLess(result["macd"]["dif"], 0)
        self.assertIn(result["macd"]["signal_key"], {"sell", "watch"})

    def test_price_timestamp_today_updates_last_bar(self):
        bars = make_bars([float(index + 1) for index in range(60)])
        last_date = bars[-1]["date"]
        result = technical.compute_technical(
            bars,
            current_price=60.4,
            price_timestamp=f"{last_date} 14:30:00",
        )
        self.assertEqual(result["current_price"], 60.4)
        ma5 = next(item for item in result["moving_averages"] if item["period"] == 5)
        self.assertAlmostEqual(ma5["value"], (56 + 57 + 58 + 59 + 60.4) / 5, places=2)

    def test_rejects_short_history(self):
        with self.assertRaises(technical.TechnicalError):
            technical.compute_technical(make_bars([1.0] * 20), current_price=1.0)

    def test_chart_bars_carry_ohlc_and_ma_series(self):
        from datetime import date, timedelta

        closes = [10 + index * 0.1 for index in range(90)]
        start = date(2026, 8, 1)
        bars = [
            {"date": (start + timedelta(days=index)).isoformat(), "close": value}
            for index, value in enumerate(closes)
        ]
        for index, bar in enumerate(bars):
            bar["open"] = closes[index] - 0.05
            bar["high"] = closes[index] + 0.12
            bar["low"] = closes[index] - 0.12
            bar["volume"] = 1000 + index
        quote_date = (start + timedelta(days=len(closes))).isoformat()
        result = technical.compute_technical(
            bars,
            current_price=19.4,
            price_timestamp=f"{quote_date} 11:30:00",
        )
        chart = result["chart"]
        self.assertEqual(chart["periods"], [5, 10, 20, 30, 60])
        self.assertEqual(len(chart["bars"]), technical._CHART_BARS)
        last = chart["bars"][-1]
        self.assertEqual(last["date"], quote_date)
        self.assertAlmostEqual(last["close"], 19.4)
        self.assertLessEqual(last["low"], last["close"])
        self.assertGreaterEqual(last["high"], last["close"])
        for period in ("5", "10", "20", "30", "60"):
            series = chart["ma"][period]
            self.assertEqual(len(series), len(chart["bars"]))
            self.assertIsNotNone(series[-1])
        self.assertAlmostEqual(chart["ma"]["5"][-1], sum(closes[-4:] + [19.4]) / 5, places=2)

    def test_chart_synthesizes_missing_ohlc(self):
        result = technical.compute_technical(
            make_bars([10.0 + index * 0.05 for index in range(60)]),
            current_price=13.2,
            price_timestamp="2026-12-18 10:00:00",
        )
        last = result["chart"]["bars"][-1]
        self.assertIsNotNone(last["open"])
        self.assertGreaterEqual(last["high"], last["close"])
        self.assertLessEqual(last["low"], last["close"])
        self.assertGreaterEqual(last["low"], 0)


if __name__ == "__main__":
    unittest.main()
