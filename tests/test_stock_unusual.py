from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from lhb import stock_unusual


class StockUnusualTests(unittest.TestCase):
    def test_maps_and_sorts_unusual_items(self):
        payload = {
            "result": {
                "pages": 1,
                "data": [
                    {
                        "SECURITY_CODE": "002642",
                        "SECURITY_NAME_ABBR": "荣联科技",
                        "TRADE_DATE": "2026-12-21 00:00:00",
                        "CHANGE_RATE": 10.0,
                        "MAX_DAYS": 10,
                        "DEVUATION_VALUE": 101.2,
                        "CHANGE_RATE_TARGET": 1.4,
                        "IS_HAPPEN": "1",
                        "UNUSUAL_TYPE": "10日累计偏离值达到100%",
                        "IS_SYSDATE": "0",
                    },
                    {
                        "SECURITY_CODE": "002642",
                        "SECURITY_NAME_ABBR": "荣联科技",
                        "TRADE_DATE": "2026-12-22 00:00:00",
                        "CHANGE_RATE": 2.0,
                        "MAX_DAYS": 10,
                        "DEVUATION_VALUE": 96.0,
                        "CHANGE_RATE_TARGET": 3.9,
                        "IS_HAPPEN": "0",
                        "UNUSUAL_TYPE": "10日累计偏离值接近100%",
                        "IS_SYSDATE": "1",
                    },
                ],
            }
        }
        with patch.object(stock_unusual.urllib.request, "urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
            result = stock_unusual.fetch_stock_unusual("002642")
        self.assertEqual(result["name"], "荣联科技")
        self.assertEqual([item["date"] for item in result["items"]], ["2026-12-22", "2026-12-21"])
        self.assertFalse(result["items"][0]["triggered"])
        self.assertTrue(result["items"][1]["triggered"])

    def test_rejects_invalid_code(self):
        with self.assertRaises(stock_unusual.StockUnusualError):
            stock_unusual.fetch_stock_unusual("abc")

    def test_missing_result_is_error(self):
        with patch.object(stock_unusual.urllib.request, "urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b'{"success":false,"message":"bad"}'
            with self.assertRaises(stock_unusual.StockUnusualError):
                stock_unusual.fetch_stock_unusual("002642")


if __name__ == "__main__":
    unittest.main()
