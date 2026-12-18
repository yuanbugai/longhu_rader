from __future__ import annotations

import unittest
from unittest.mock import patch

from lhb import quotes


class QuoteParserTests(unittest.TestCase):
    def test_market_prefix(self):
        self.assertEqual(quotes.market_prefix("000555"), "sz")
        self.assertEqual(quotes.market_prefix("300750"), "sz")
        self.assertEqual(quotes.market_prefix("600000"), "sh")
        self.assertEqual(quotes.market_prefix("688981"), "sh")
        self.assertEqual(quotes.market_prefix("920196"), "bj")
        self.assertEqual(quotes.market_prefix("830799"), "bj")
        self.assertEqual(quotes.market_prefix("588710"), "sh")
        self.assertEqual(quotes.market_prefix("510300"), "sh")
        self.assertEqual(quotes.market_prefix("159915"), "sz")
        self.assertEqual(quotes.market_prefix("900901"), "sh")
        self.assertEqual(quotes.market_prefix("200002"), "sz")

    def test_parse_tencent_quote(self):
        fields = ["0"] * 40
        fields[1] = "神州信息"
        fields[2] = "000555"
        fields[3] = "12.43"
        fields[4] = "12.71"
        fields[5] = "11.91"
        fields[30] = "20261217120515"
        fields[31] = "-0.28"
        fields[32] = "-2.20"
        fields[33] = "13.30"
        fields[34] = "11.51"
        payload = 'v_sz000555="' + "~".join(fields) + '";'
        quote = quotes.parse_tencent_quote(payload, "000555")
        self.assertEqual(quote["name"], "神州信息")
        self.assertEqual(quote["price"], 12.43)
        self.assertEqual(quote["prev_close"], 12.71)
        self.assertEqual(quote["change_pct"], -2.2)
        self.assertEqual(quote["high"], 13.3)
        self.assertEqual(quote["low"], 11.51)
        self.assertEqual(quote["timestamp"], "2026-12-17 12:05:15")
        self.assertEqual(quote["source"], "tencent")

    def test_parse_eastmoney_quote(self):
        payload = {
            "data": {
                "f43": 12.43,
                "f44": 13.3,
                "f45": 11.51,
                "f46": 11.91,
                "f57": "000555",
                "f58": "神州信息",
                "f60": 12.71,
                "f86": 1797480315,
                "f169": -0.28,
                "f170": -2.2,
            }
        }
        quote = quotes.parse_eastmoney_quote(payload, "000555")
        self.assertEqual(quote["price"], 12.43)
        self.assertEqual(quote["change_pct"], -2.2)
        self.assertEqual(quote["source"], "eastmoney")
        self.assertRegex(quote["timestamp"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

    def test_parse_tencent_quote_extra_market_fields(self):
        fields = ["0"] * 55
        fields[1] = "测试"
        fields[3] = "7.45"
        fields[4] = "6.77"
        fields[5] = "6.90"
        fields[6] = "3950803"
        fields[30] = "20261217140539"
        fields[31] = "0.68"
        fields[32] = "10.04"
        fields[33] = "7.45"
        fields[34] = "6.64"
        fields[37] = "284593"
        fields[38] = "28.88"
        fields[43] = "11.96"
        fields[47] = "7.45"
        fields[48] = "6.09"
        fields[49] = "1.44"
        fields[51] = "7.20"
        payload = 'v_sz002467="' + "~".join(fields) + '";'
        quote = quotes.parse_tencent_quote(payload, "002467")
        self.assertEqual(quote["volume"], 3950803.0)
        self.assertAlmostEqual(quote["amount"], 2845930000.0)
        self.assertEqual(quote["turnover"], 28.88)
        self.assertEqual(quote["amplitude"], 11.96)
        self.assertEqual(quote["limit_up"], 7.45)
        self.assertEqual(quote["limit_down"], 6.09)
        self.assertEqual(quote["volume_ratio"], 1.44)
        self.assertEqual(quote["average_price"], 7.2)

    def test_fetch_quote_falls_back_to_eastmoney(self):
        sample = {"code": "000555", "name": "神州信息", "price": 12.43}
        with quotes._cache_lock:
            quotes._cache.pop("000555", None)
        with patch.object(quotes, "fetch_tencent", side_effect=quotes.QuoteError("tencent unavailable")):
            with patch.object(quotes, "fetch_eastmoney", return_value=sample):
                self.assertEqual(quotes.fetch_quote("000555")["price"], 12.43)

    def test_rejects_bad_code(self):
        with self.assertRaises(quotes.QuoteError):
            quotes.fetch_quote("ABC")

    def test_parse_tencent_batch(self):
        fields = ["0"] * 40
        fields[1] = "神州信息"
        fields[2] = "000555"
        fields[3] = "12.43"
        fields[4] = "12.71"
        fields[5] = "11.91"
        fields[30] = "20261217120515"
        fields[31] = "-0.28"
        fields[32] = "-2.20"
        fields[33] = "13.30"
        fields[34] = "11.51"
        payload = 'v_sz000555="' + "~".join(fields) + '";'
        parsed = quotes.parse_tencent_quotes("ignored\n" + payload)
        self.assertEqual(list(parsed), ["000555"])
        self.assertEqual(parsed["000555"]["price"], 12.43)

    def test_fetch_quotes_raises_when_every_batch_fails(self):
        with patch.object(quotes, "_get_bytes", side_effect=OSError("network down")):
            with self.assertRaises(quotes.QuoteError):
                quotes.fetch_quotes(["000555", "002467"])


if __name__ == "__main__":
    unittest.main()
