# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""run_ab.py --soak-min against a local HTTP server that imitates the app and an injected outage."""
import http.client
import http.server
import importlib.util
from pathlib import Path
import sys
import threading
import time
import types
import unittest
from unittest import mock


def load_run_ab():
    sys.modules.setdefault("serial", types.ModuleType("serial"))  # run_ab imports pyserial at top level
    path = Path(__file__).resolve().parent / "app-ab" / "run_ab.py"
    spec = importlib.util.spec_from_file_location("run_ab_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run_ab = load_run_ab()


class FakeApp(http.server.BaseHTTPRequestHandler):
    """/hello, /blob and /echo as the board serves them; `down` drops every connection."""
    down = False
    hello = 0
    corrupt_blob = False

    def log_message(self, *args):
        pass

    def reply(self, body):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if FakeApp.down:
            self.connection.close()
            return
        if self.path == "/hello":
            FakeApp.hello += 1
            self.reply(f"hello from esp32c3 n={FakeApp.hello}\n".encode())
        else:
            body = bytearray(run_ab.blob_bytes(int(self.path.split("=")[1]) * 1024))
            if FakeApp.corrupt_blob:
                body[100] ^= 1
            self.reply(bytes(body))

    def do_POST(self):
        if FakeApp.down:
            self.connection.close()
            return
        self.reply(self.rfile.read(int(self.headers["Content-Length"])))


class SoakTest(unittest.TestCase):
    def setUp(self):
        FakeApp.down, FakeApp.hello, FakeApp.corrupt_blob = False, 0, False
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApp)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        port = self.server.server_address[1]
        real = http.client.HTTPConnection
        patcher = mock.patch.object(run_ab.http.client, "HTTPConnection",
                                    lambda host, _, timeout: real(host, port, timeout=timeout))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.serial = types.SimpleNamespace(lines=[])

    def soak(self, restart_at=(), down_s=1.0):
        args = types.SimpleNamespace(soak_min=0.05, window_s=1, soak_blob_kb=4, seed=1, restart_at=list(restart_at),
                                     restart_down_s=down_s, echo_bytes=512)

        def restart(phase):
            FakeApp.down = phase == "down"
            self.serial.lines.append((time.monotonic(), "APP disconnected reason=3" if FakeApp.down
                                      else "APP connected bssid=x"))
        return run_ab.run_soak(lambda: "127.0.0.1", args, self.serial, restart)

    def test_clean_soak_has_no_errors(self):
        summary, requests = self.soak()
        self.assertGreater(summary["ok"], 20)
        self.assertEqual(summary["unexpected_errors"], 0)
        self.assertEqual(summary["outage_errors"], 0)
        self.assertEqual(len(summary["windows"]), 3)
        self.assertTrue(all(r["ok"] for r in requests))

    def test_outage_errors_are_attributed_and_recovery_measured(self):
        summary, _ = self.soak(restart_at=[0.01], down_s=0.8)
        self.assertEqual(summary["unexpected_errors"], 0)
        self.assertGreater(summary["outage_errors"], 0)
        (outage,) = summary["outages"]
        self.assertIsNotNone(outage["recovered_s"])
        self.assertGreaterEqual(outage["recovered_s"], outage["up_done_s"])
        self.assertIsNotNone(outage["board_disconnect_s"])
        self.assertTrue(any(w["outage"] for w in summary["windows"]))

    def test_corrupt_bytes_are_unexpected_errors(self):
        # Negative control: a wrong blob byte outside any outage must fail the soak.
        FakeApp.corrupt_blob = True
        summary, _ = self.soak()
        self.assertGreater(summary["unexpected_errors"], 0)


if __name__ == "__main__":
    unittest.main()
