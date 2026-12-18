from __future__ import annotations

import io
import json
import unittest
from unittest.mock import patch

from lhb import __version__
from lhb.app import main


class AppStartupTests(unittest.TestCase):
    @patch("lhb.app.webbrowser.open", return_value=True)
    @patch("lhb.app.urlopen")
    @patch("lhb.app.create_server", side_effect=OSError(10048, "address in use"))
    def test_existing_radar_is_reused_on_port_conflict(
        self, _create_server, open_url, browser_open
    ):
        payload = {"ok": True, "version": __version__}
        open_url.return_value = io.BytesIO(json.dumps(payload).encode("utf-8"))

        result = main(["--local", "--port", "8765", "--no-sync"])

        self.assertEqual(result, 0)
        browser_open.assert_called_once_with("http://127.0.0.1:8765/")


if __name__ == "__main__":
    unittest.main()
