from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import holdings_alerts


class HoldingsAlertsTests(unittest.TestCase):
    def test_empty_holdings_do_not_query_public_feed(self):
        with patch.object(holdings_alerts.portfolio, "list_holdings", return_value=[]):
            with patch.object(holdings_alerts.intraday_market, "build_anomalies") as feed:
                payload = holdings_alerts.build_holding_alerts()

        feed.assert_not_called()
        self.assertEqual(payload["alert_kind"], "holding_intraday")
        self.assertEqual(payload["title"], "持仓重点异动")
        self.assertEqual(payload["scope"], "holdings")
        self.assertEqual(payload["universe"], 0)
        self.assertEqual(payload["items"], [])

    def test_prioritizes_high_priority_holding_events(self):
        holdings = [{"code": "300001"}, {"code": "300002"}]
        feed_payload = {
            "items": [
                {
                    "code": "300001",
                    "name": "快速反弹股",
                    "latest_time": "10:10",
                    "latest_label": "快速反弹",
                    "latest_tone": "up",
                    "event_count": 1,
                    "tags": [
                        {
                            "type_code": "8202",
                            "label": "快速反弹",
                            "tone": "up",
                            "time": "10:10",
                            "count": 1,
                        }
                    ],
                },
                {
                    "code": "300002",
                    "name": "涨停股",
                    "latest_time": "09:40",
                    "latest_label": "封涨停板",
                    "latest_tone": "up",
                    "event_count": 2,
                    "tags": [
                        {
                            "type_code": "4",
                            "label": "封涨停板",
                            "tone": "up",
                            "time": "09:40",
                            "count": 1,
                        },
                        {
                            "type_code": "8202",
                            "label": "快速反弹",
                            "tone": "up",
                            "time": "09:55",
                            "count": 1,
                        },
                    ],
                },
            ],
            "event_count": 3,
            "event_types": ["火箭发射", "封涨停板"],
            "generated_at": "2026-12-19T10:15:00+08:00",
            "latest_event_time": "10:10",
            "source": "东方财富盘口异动",
            "partial": False,
            "errors": [],
        }
        with patch.object(holdings_alerts.portfolio, "list_holdings", return_value=holdings):
            with patch.object(
                holdings_alerts.intraday_market,
                "build_anomalies",
                return_value=feed_payload,
            ) as feed:
                payload = holdings_alerts.build_holding_alerts()

        feed.assert_called_once_with(["300001", "300002"])
        self.assertEqual([item["code"] for item in payload["items"]], ["300002", "300001"])
        first = payload["items"][0]
        self.assertEqual(first["priority"], "high")
        self.assertEqual(first["priority_label"], "高优先级")
        self.assertEqual(first["direction"], "opportunity")
        self.assertEqual(first["high_priority_count"], 1)
        self.assertEqual(first["tags"][0]["type_code"], "4")
        self.assertEqual(payload["high_priority_total"], 1)
        self.assertEqual(payload["high_priority_event_count"], 1)

    def test_label_fallback_and_partial_errors(self):
        holdings = [{"code": "600001"}]
        feed_payload = {
            "items": [
                {
                    "code": "600001",
                    "name": "风险股",
                    "latest_time": "13:25",
                    "latest_label": "高台跳水",
                    "latest_tone": "down",
                    "event_count": 1,
                    "tags": [
                        {
                            "label": "高台跳水",
                            "tone": "down",
                            "time": "13:25",
                            "count": 1,
                        }
                    ],
                }
            ],
            "event_count": 1,
            "generated_at": "2026-12-19T13:30:00+08:00",
            "latest_event_time": "13:25",
            "errors": [{"type": "8204", "error": "TimeoutError"}],
        }
        with patch.object(holdings_alerts.portfolio, "list_holdings", return_value=holdings):
            with patch.object(
                holdings_alerts.intraday_market,
                "build_anomalies",
                return_value=feed_payload,
            ):
                payload = holdings_alerts.build_holding_alerts()

        item = payload["items"][0]
        self.assertEqual(item["priority"], "high")
        self.assertEqual(item["direction"], "risk")
        self.assertTrue(payload["partial"])
        self.assertEqual(payload["errors"][0]["type"], "8204")

    def test_max_items_keeps_scope_total(self):
        holdings = [{"code": "600001"}, {"code": "600002"}]
        feed_payload = {
            "items": [
                {
                    "code": code,
                    "name": code,
                    "latest_time": "10:00",
                    "latest_label": "快速反弹",
                    "event_count": 1,
                    "tags": [
                        {
                            "type_code": "8202",
                            "label": "快速反弹",
                            "tone": "up",
                            "time": "10:00",
                            "count": 1,
                        }
                    ],
                }
                for code in ("600001", "600002")
            ],
            "event_count": 2,
            "generated_at": "2026-12-19T10:05:00+08:00",
            "partial": False,
            "errors": [],
        }
        with patch.object(holdings_alerts.portfolio, "list_holdings", return_value=holdings):
            with patch.object(
                holdings_alerts.intraday_market,
                "build_anomalies",
                return_value=feed_payload,
            ):
                payload = holdings_alerts.build_holding_alerts(max_items=1)

        self.assertEqual(payload["total"], 2)
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["universe"], 2)


if __name__ == "__main__":
    unittest.main()
