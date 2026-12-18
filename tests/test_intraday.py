from __future__ import annotations

import unittest

from lhb import intraday


def minute_rows(prices: list[float]) -> list[dict]:
    rows = []
    for index, price in enumerate(prices):
        hour, minute = divmod(9 * 60 + 30 + index, 60)
        code = f"{hour:02d}{minute:02d}"
        rows.append(
            {
                "minute": code,
                "time": f"{code[:2]}:{code[2:]}",
                "price": price,
                "cum_volume": index + 1,
                "cum_amount": (index + 1) * 1000,
            }
        )
    return rows


def quote(**overrides):
    base = {
        "code": "002467",
        "name": "测试",
        "price": 100.0,
        "change": 0.0,
        "change_pct": 0.0,
        "open": 100.0,
        "high": 100.0,
        "low": 100.0,
        "prev_close": 100.0,
        "amplitude": 0.0,
        "turnover": 1.0,
        "volume_ratio": 1.2,
        "amount": 100000.0,
        "volume": 100.0,
        "limit_up": 110.0,
        "limit_down": 90.0,
        "timestamp": "2026-12-17 09:36:00",
    }
    base.update(overrides)
    return base


class IntradayTests(unittest.TestCase):
    def test_rapid_up_event(self):
        rows = minute_rows([100] * 6 + [103.2])
        payload = intraday.build_intraday(
            "002467",
            quote(price=103.2, high=103.2),
            {"date": "2026-12-17", "rows": rows},
        )
        self.assertTrue(payload["available"])
        self.assertGreater(payload["intraday"]["ret_5min_pct"], 3.0)
        labels = [event["label"] for event in payload["events"]]
        self.assertIn("快速拉升", labels)
        event = next(event for event in payload["events"] if event["label"] == "快速拉升")
        self.assertEqual(event["tone"], "up")
        self.assertEqual(event["time"], "09:36")
        self.assertEqual(len(payload["intraday"]["series"]), len(rows))
        self.assertEqual(payload["intraday"]["series"][-1]["time"], "09:36")
        self.assertIn("avg", payload["intraday"]["series"][-1])
        self.assertIn("volume", payload["intraday"]["series"][-1])

    def test_limit_up_open_and_reseal(self):
        rows = minute_rows([9.8, 10.0, 9.9, 10.0, 10.0])
        payload = intraday.build_intraday(
            "002467",
            quote(
                price=10.0,
                high=10.0,
                low=9.8,
                prev_close=9.8,
                limit_up=10.0,
                limit_down=8.2,
            ),
            {"date": "2026-12-17", "rows": rows},
        )
        labels = [event["label"] for event in payload["events"]]
        self.assertIn("触及涨停", labels)
        self.assertIn("涨停打开", labels)
        self.assertIn("回封涨停", labels)
        self.assertEqual(payload["intraday"]["limit_state"], "limit_up")
        self.assertEqual(payload["intraday"]["limit_state_label"], "封涨停")
        self.assertTrue(payload["intraday"]["touched_limit_up"])
        self.assertLessEqual(len(payload["events"]), intraday._MAX_EVENTS)

    def test_limit_state_when_opened(self):
        rows = minute_rows([9.8, 10.0, 9.9])
        payload = intraday.build_intraday(
            "002467",
            quote(
                price=9.9,
                high=10.0,
                low=9.8,
                prev_close=9.8,
                limit_up=10.0,
                limit_down=8.2,
            ),
            {"date": "2026-12-17", "rows": rows},
        )
        self.assertEqual(payload["intraday"]["limit_state"], "limit_up_open")
        self.assertEqual(payload["intraday"]["limit_state_label"], "涨停开板")

    def test_quote_only_fallback(self):
        payload = intraday.build_intraday(
            "002467",
            quote(),
            None,
            minute_error="offline",
        )
        self.assertFalse(payload["available"])
        self.assertEqual(payload["events"], [])
        self.assertEqual(payload["current"]["price"], 100.0)
        self.assertIn("分时", payload["source"])


if __name__ == "__main__":
    unittest.main()
