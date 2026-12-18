from __future__ import annotations

import unittest
from datetime import date
from lhb.db import init_db, set_meta
from lhb.sync import (
    canonical_daily_rows,
    canonical_seat_events,
    determine_incremental_range,
    full_range,
)


def daily(code, reason, trade_id, buy, sell, date_text="2026-12-16", name="测试股"):
    return {
        "TRADE_DATE": f"{date_text} 00:00:00",
        "SECURITY_CODE": code,
        "SECURITY_NAME_ABBR": name,
        "MARKET": "SZ",
        "SECUCODE": f"{code}.SZ",
        "EXPLANATION": reason,
        "CHANGE_TYPE": "test",
        "TRADE_ID": trade_id,
        "CLOSE_PRICE": 10.0,
        "CHANGE_RATE": 5.0,
        "TURNOVERRATE": 15.0,
        "BILLBOARD_BUY_AMT": buy,
        "BILLBOARD_SELL_AMT": sell,
        "BILLBOARD_NET_AMT": buy - sell,
        "BILLBOARD_DEAL_AMT": buy + sell,
    }


def seat(code, name, trade_id, buy, sell, date_text="2026-12-16", dept="D1", reason="test"):
    return {
        "TRADE_DATE": f"{date_text} 00:00:00",
        "SECURITY_CODE": code,
        "OPERATEDEPT_CODE": dept,
        "OPERATEDEPT_NAME": name,
        "EXPLANATION": reason,
        "TRADE_ID": trade_id,
        "BUY": buy,
        "SELL": sell,
        "NET": buy - sell,
        "CLOSE_PRICE": 10.0,
        "CHANGE_RATE": 5.0,
    }


class CanonicalSelectionTests(unittest.TestCase):
    def test_pick_largest_disclosure_for_stock_day(self):
        rows = [
            daily("000001", "日涨幅榜", "100", 100.0, 20.0),
            daily("000001", "三日榜", "101", 300.0, 50.0),
            daily("000002", "日换手榜", "102", 80.0, 80.0),
            daily("600000", "日涨幅榜", "103", 60.0, 10.0, date_text="2026-12-15", name="浦发银行"),
        ]
        canonical = canonical_daily_rows(rows)
        self.assertEqual(len(canonical), 3)
        self.assertEqual(canonical[("2026-12-16", "000001")]["trade_id"], "101")
        self.assertEqual(canonical[("2026-12-16", "000001")]["buy_amt"], 300.0)
        self.assertEqual(canonical[("2026-12-15", "600000")]["name"], "浦发银行")

    def test_ignores_non_a_share_and_invalid_rows(self):
        rows = [
            daily("113001", "转债", "200", 100.0, 0.0),
            {"TRADE_DATE": "bad", "SECURITY_CODE": "000001"},
            daily("000001", "日涨幅榜", "201", 10.0, 2.0),
        ]
        canonical = canonical_daily_rows(rows)
        self.assertEqual(list(canonical.keys()), [("2026-12-16", "000001")])

    def test_seat_rows_dedupe_and_follow_canonical_trade_id(self):
        rows = [
            daily("000001", "日涨幅榜", "100", 100.0, 20.0),
            daily("000001", "三日榜", "101", 300.0, 50.0),
        ]
        canonical = canonical_daily_rows(rows)
        seat_rows = [
            # 不属于主披露的旧上榜原因（同一席位出现不同金额）
            seat("000001", "知名营业部", "100", 100.0, 20.0, reason="日涨幅榜"),
            # 主披露：买入前五与卖出前五重复出现，应只保留一次
            seat("000001", "知名营业部", "101", 300.0, 50.0, reason="三日榜"),
            seat("000001", "知名营业部", "101", 300.0, 50.0, reason="三日榜"),
            seat("000001", "另一营业部", "101", 10.0, 5.0, dept="D2", reason="三日榜"),
            # 同一席位在不同金额记录中取金额大者
            seat("000001", "另一营业部", "101", 12.0, 5.0, dept="D2", reason="三日榜"),
        ]
        events, fallback = canonical_seat_events(seat_rows, canonical)
        self.assertEqual(fallback, 0)
        by_dept = {item["seat_key"]: item for item in events}
        self.assertEqual(set(by_dept), {"D1", "D2"})
        self.assertEqual(by_dept["D1"]["buy_amt"], 300.0)
        self.assertEqual(by_dept["D1"]["sell_amt"], 50.0)
        self.assertEqual(by_dept["D1"]["trade_id"], "101")
        self.assertEqual(by_dept["D2"]["buy_amt"], 12.0)
        self.assertEqual(len(events), 2)

    def test_fallback_when_trade_id_not_present(self):
        canonical = canonical_daily_rows([daily("000001", "三日榜", "999", 100.0, 20.0)])
        seat_rows = [
            seat("000001", "A营业部", "100", 30.0, 10.0, dept="A"),
            seat("000001", "B营业部", "100", 20.0, 0.0, dept="B"),
        ]
        events, fallback = canonical_seat_events(seat_rows, canonical)
        self.assertEqual(fallback, 1)
        self.assertEqual(len(events), 2)


class RangeTests(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_full_range_uses_tracking_start_minus_lookback(self):
        start, end = full_range(self.conn, date(2026, 12, 16))
        self.assertEqual(start, date(2026, 11, 16))
        self.assertEqual(end, date(2026, 12, 16))

    def test_incremental_starts_two_days_before_coverage_end(self):
        set_meta(self.conn, "coverage_end", "2026-12-15")
        self.conn.commit()
        start, end = determine_incremental_range(self.conn, date(2026, 12, 16))
        self.assertEqual(start, date(2026, 12, 13))
        self.assertEqual(end, date(2026, 12, 16))

    def test_incremental_without_coverage_uses_baseline(self):
        start, end = determine_incremental_range(self.conn, date(2026, 12, 16))
        self.assertEqual(start, date(2026, 11, 16))
        self.assertEqual(end, date(2026, 12, 16))


if __name__ == "__main__":
    unittest.main()
