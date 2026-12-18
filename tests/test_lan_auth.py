from __future__ import annotations

import http.cookiejar
import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from lhb.app import create_server


class LanAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = Path(__file__).with_name("_lan_auth_test.db")
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(cls.db_path) + suffix)
            if candidate.exists():
                candidate.unlink()
        # trust_loopback=False 模拟公网/Docker 场景：即使是本机请求也需要配对码。
        cls.server, cls.manager, cls.ctx = create_server(
            host="127.0.0.1",
            port=0,
            db_path=cls.db_path,
            lan_mode=True,
            access_token="TESTTOKEN9",
            token_fixed=True,
            trust_loopback=False,
        )
        cls.server.quiet = True
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(cls.db_path) + suffix)
            if candidate.exists():
                candidate.unlink()

    def request(self, path, *, token=None, opener=None, method="GET"):
        headers = {"Accept": "application/json"}
        if token:
            headers["X-Access-Token"] = token
        req = urllib.request.Request(self.base + path, headers=headers, method=method)
        try:
            context = opener.open(req, timeout=10) if opener else urllib.request.urlopen(req, timeout=10)
            with context as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            try:
                return exc.code, dict(exc.headers), exc.read()
            finally:
                exc.close()

    def test_health_reports_pairing_required_without_token(self):
        status, _headers, body = self.request("/api/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["lan_mode"])
        self.assertTrue(payload["client_local"])
        self.assertFalse(payload["lan_info_available"])
        self.assertTrue(payload["needs_pairing"])

    def test_api_requires_token(self):
        status, _headers, body = self.request("/api/overview")
        self.assertEqual(status, 401)
        self.assertEqual(json.loads(body)["code"], "pairing_required")
        status, _headers, body = self.request("/api/overview", token="WRONG")
        self.assertEqual(status, 401)
        status, headers, body = self.request("/api/overview", token="TESTTOKEN9")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["empty"])
        self.assertIn("lhb_token=", headers.get("Set-Cookie", ""))

    def test_loopback_proxy_cannot_read_pairing_token(self):
        status, _headers, body = self.request("/api/lan-info", token="TESTTOKEN9")
        self.assertEqual(status, 403)
        self.assertNotIn("TESTTOKEN9", body.decode("utf-8", "replace"))

    def test_cookie_supports_plain_download_links(self):
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        status, _headers, _body = self.request("/api/health", token="TESTTOKEN9", opener=opener)
        self.assertEqual(status, 200)
        status, _headers, body = self.request("/api/status", opener=opener)
        self.assertEqual(status, 200)
        self.assertIn("sync", json.loads(body))

    def test_public_shell_is_available(self):
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"manifest.webmanifest", body)


if __name__ == "__main__":
    unittest.main()
