from __future__ import annotations

import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from lhb import config, web


def _sample_payload(generated_at: str) -> dict:
    return {
        "worker": "live-probability",
        "model_version": "prob-test",
        "generated_at": generated_at,
        "feature_date": "2026-12-17",
        "target_date": "2026-12-18",
        "coverage_count": 100,
        "universe_size": 100,
        "is_intraday_provisional": True,
        "stocks": {
            "002642": {
                "code": "002642",
                "name": "测试",
                "up_prob": 0.52,
                "down_prob": 0.48,
                "ci_95_reference": [0.4, 0.7],
            }
        },
        "market": {"up_prob": 0.4, "down_prob": 0.6},
    }


class LiveProbabilityTests(unittest.TestCase):
    def test_worker_not_running(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.json"
            with patch.object(config, "LIVE_PROBABILITY_PATH", missing):
                payload = web._live_probability_payload("002642")
            self.assertFalse(payload["available"])
            self.assertEqual(payload["reason"], "worker_not_running")

    def test_available_and_not_covered(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "live_probability.json"
            now = config.now_cn().isoformat(timespec="seconds")
            path.write_text(json.dumps(_sample_payload(now), ensure_ascii=False), encoding="utf-8")
            with patch.object(config, "LIVE_PROBABILITY_PATH", path):
                payload = web._live_probability_payload("002642")
                other = web._live_probability_payload("002579")
            self.assertTrue(payload["available"])
            self.assertFalse(payload["stale"])
            self.assertAlmostEqual(payload["stock"]["up_prob"], 0.52)
            self.assertFalse(other["available"])
            self.assertEqual(other["reason"], "not_covered")

    def test_stale_generated_at(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "live_probability.json"
            old = (config.now_cn() - timedelta(minutes=10)).isoformat(timespec="seconds")
            path.write_text(json.dumps(_sample_payload(old), ensure_ascii=False), encoding="utf-8")
            with patch.object(config, "LIVE_PROBABILITY_PATH", path):
                payload = web._live_probability_payload("002642")
            self.assertTrue(payload["available"])
            self.assertTrue(payload["stale"])
            self.assertGreater(payload["age_seconds"], 500)

    def test_missing_latest_market_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "live_probability.json"
            payload_data = _sample_payload(config.now_cn().isoformat(timespec="seconds"))
            payload_data["stocks"] = {}
            payload_data["missing_latest"] = ["002642"]
            path.write_text(json.dumps(payload_data, ensure_ascii=False), encoding="utf-8")
            with patch.object(config, "LIVE_PROBABILITY_PATH", path):
                payload = web._live_probability_payload("002642")
            self.assertFalse(payload["available"])
            self.assertEqual(payload["reason"], "no_latest_market_data")


if __name__ == "__main__":
    unittest.main()
