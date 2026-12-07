# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The opt-in ESP-NOW power-save additions (APP_ESPNOW_PS, `reinit`, --phase-set ps, --reinit-a) leave the
defaults unchanged.

- espnow_ab.py: the default phases are the original six, and a dry run against fake boards sends exactly
  the command sequence of the original driver (peer setup per mode change, one `run` per phase, `stats`);
  no `reinit`.
- apps/espnow-pair: preprocessed with the default configuration (APP_ESPNOW_PS unset), app_main makes the
  original calls in the original order (modem sleep off: esp_wifi_set_ps(WIFI_PS_NONE)). The only additions are
  the ENOWINIT line printed before the same ESP_ERROR_CHECK, and set_wake(), which is empty. Kconfig defaults
  APP_ESPNOW_PS to n.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import espnow_ab  # noqa: E402

APP = HERE / "apps/espnow-pair/main"
ORIGINAL_PHASES = [
    (1, "uni", False, 1000, 250, 10),
    (2, "uni", True, 1000, 250, 10),
    (3, "bc", False, 1000, 250, 10),
    (4, "uni", False, 1000, 1400, 0),
    (5, "uni", True, 1000, 1400, 0),
    (6, "bc", False, 1000, 1400, 0),
]
# app_main's calls before the additions, in order (the default configuration)
ORIGINAL_APP_MAIN = (
    "USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT usb_serial_jtag_driver_install usb_serial_jtag_vfs_use_driver setvbuf "
    "nvs_flash_init esp_event_loop_create_default WIFI_INIT_CONFIG_DEFAULT ESP_ERROR_CHECK esp_wifi_init "
    "ESP_ERROR_CHECK esp_wifi_set_storage ESP_ERROR_CHECK esp_wifi_set_mode ESP_ERROR_CHECK esp_wifi_start "
    "ESP_ERROR_CHECK esp_wifi_set_ps ESP_ERROR_CHECK esp_wifi_set_channel xQueueCreate sizeof "
    "xSemaphoreCreateBinary ESP_ERROR_CHECK esp_now_init ESP_ERROR_CHECK esp_now_register_recv_cb ESP_ERROR_CHECK "
    "esp_now_register_send_cb ESP_ERROR_CHECK esp_now_set_pmk memcpy ESP_ERROR_CHECK esp_now_add_peer xTaskCreate "
    "xTaskCreate hello").split()


class FakeBoard:
    """Answers the driver's commands the way espnow-pair does."""

    def __init__(self, mac):
        self.mac, self.lines, self.sent = mac, [], []

    def mark(self):
        return len(self.lines)

    def lines_since(self, start):
        return self.lines[start:]

    def send(self, command):
        self.sent.append(command)
        if command.startswith("run "):
            phase, kind, count, length, interval = command.split()[1:]
            self.lines.append(f"TXDONE p={phase} kind={kind} n={count} len={length} sent={count} nomem=0 cb_ok={count} "
                              f"cb_fail=0 cb_timeout=0 ms=1")
            self.lines.append(f"PONG p={phase} got={count} dup=0 bad=0 late=0")
            for i in range(0, int(count), 50):
                self.lines.append(f"RTT p={phase} i={i} " + ",".join("100" for _ in range(min(50, int(count) - i))))

    def command(self, command, pattern, timeout):
        self.sent.append(command)
        if command == "hello":
            line = f"ENOW ready mac={self.mac} ch=6 ver=1"
        elif command.startswith("peer "):
            line = f"PEER mac={command.split()[1]} enc={int(command.endswith('enc'))} rc=0x0 "
        elif command == "stats":
            self.lines += ["RXBAD n=0 ECHO ok=0 fail=0 nomem=0 qdrop=0"]
            line = "STATS end"
        elif command == "reinit":
            line = "REINIT deinit=0x0 init=0x0 recv_cb=0x0 send_cb=0x0 pmk=0x0 bcast=0x0"
        else:
            raise AssertionError(command)
        self.lines.append(line)
        return [len(self.lines) - 1, line]

    def wait_for(self, pattern, timeout, start):
        return any(re.search(pattern, l) for l in self.lines[start:])

    def start(self):
        pass

    stop = type("S", (), {"set": lambda self: None})()

    def join(self, timeout=None):
        pass


def original_commands(mac_a, mac_b):
    """The command sequence the original driver sent: (board, command)."""
    out, mode = [("a", "hello"), ("b", "hello")], None
    for phase, kind, enc, count, length, interval in ORIGINAL_PHASES:
        want = "enc" if enc else "open"
        if want != mode:
            out += [("a", f"peer {mac_b} {want}"), ("b", f"peer {mac_a} {want}")]
            mode = want
        out.append(("a", f"run {phase} {kind} {count} {length} {interval}"))
    return out + [("b", "stats")]


class Driver(unittest.TestCase):
    def dry_run(self, **overrides):
        args = espnow_ab.main.__globals__["argparse"].Namespace(port_a="A", port_b="B", phase_set="default",
                                                                reinit_a=False, sniffer=None, channel=6)
        for k, v in overrides.items():
            setattr(args, k, v)
        boards = {"A": FakeBoard("aa:aa:aa:aa:aa:aa"), "B": FakeBoard("bb:bb:bb:bb:bb:bb")}
        saved = espnow_ab.flash, espnow_ab.Board, espnow_ab.time.sleep
        espnow_ab.flash = lambda *a: None
        espnow_ab.Board = lambda port, path: boards[str(port)]
        espnow_ab.time.sleep = lambda s: None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                record = espnow_ab._one_run(args, "RR", Path("a.bin"), Path("b.bin"), Path(tmp))
        finally:
            espnow_ab.flash, espnow_ab.Board, espnow_ab.time.sleep = saved
        sent = []
        for tag, port in (("a", "A"), ("b", "B")):
            sent += [(tag, c) for c in boards[port].sent]
        return record, sent

    def test_rtt_values_survive_a_merged_serial_line(self):
        lines = ["RTT p=3 i=0 100,x,182376RTT p=3 i=50 1,2", "RTT p=3 i=50 7,8"]
        self.assertEqual(espnow_ab.rtt_values(lines, 3), [100, None, 182376, 7, 8])
        self.assertEqual(espnow_ab.rtt_values(["RTT p=1 i=0 5,x,6"], 1), [5, None, 6])

    def test_the_default_phases_are_the_original_six(self):
        self.assertEqual(espnow_ab.PHASES, ORIGINAL_PHASES)
        self.assertEqual(espnow_ab.PHASE_SETS["default"][0], ORIGINAL_PHASES)

    def test_the_default_command_line_keeps_the_default_behaviour(self):
        parser = argparse.ArgumentParser()
        parser.add_argument("--phase-set", choices=sorted(espnow_ab.PHASE_SETS), default="default")
        parser.add_argument("--reinit-a", action="store_true")
        args = parser.parse_args([])
        self.assertEqual((args.phase_set, args.reinit_a), ("default", False))
        source = (HERE / "espnow_ab.py").read_text()
        self.assertIn('parser.add_argument("--phase-set", choices=sorted(PHASE_SETS), default="default"', source)
        self.assertIn('parser.add_argument("--reinit-a", action="store_true"', source)

    def test_a_default_dry_run_sends_the_original_commands(self):
        record, sent = self.dry_run()
        self.assertTrue(record["ok"], record.get("error"))
        want = original_commands("aa:aa:aa:aa:aa:aa", "bb:bb:bb:bb:bb:bb")
        self.assertEqual([c for c in sent if c[0] == "a"], [c for c in want if c[0] == "a"])
        self.assertEqual([c for c in sent if c[0] == "b"], [c for c in want if c[0] == "b"])
        self.assertEqual([p["phase"] for p in record["phases"]], [p[0] for p in ORIGINAL_PHASES])

    def test_reinit_and_ps_phases_only_when_asked(self):
        record, sent = self.dry_run(phase_set="ps", reinit_a=True)
        self.assertTrue(record["ok"], record.get("error"))
        self.assertEqual([c for c in sent if c[0] == "a"][:2], [("a", "hello"), ("a", "reinit")])
        self.assertEqual([p["phase"] for p in record["phases"]], [p[0] for p in espnow_ab.PS_PHASES])


@unittest.skipUnless(shutil.which("gcc"), "needs a host C preprocessor")
class App(unittest.TestCase):
    def preprocess(self, *defines):
        source = (APP / "espnow_pair.c").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            for header in set(re.findall(r'#include [<"]([^>"]+)', source)):
                stub = Path(tmp) / "stub" / header
                stub.parent.mkdir(parents=True, exist_ok=True)
                stub.write_text("")
            out = subprocess.run(["gcc", "-E", "-P", "-nostdinc", f"-I{tmp}/stub", "-DCONFIG_APP_ESPNOW_CHANNEL=6",
                                  *defines, str(APP / "espnow_pair.c")], capture_output=True, text=True, check=True)
        return out.stdout

    @staticmethod
    def body(text, name):
        start = re.search(rf"^\w[\w\s\*]*\b{name}\(void\)\s*\{{", text, re.M)
        depth, i = 0, start.end() - 1
        for j in range(i, len(text)):
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            if depth == 0:
                return text[i + 1:j]

    def test_default_app_main_makes_the_original_calls(self):
        text = self.preprocess()
        calls = re.findall(r"([A-Za-z_]\w*)\(", self.body(text, "app_main"))
        self.assertEqual(self.body(text, "set_wake").strip(), "")
        added = [c for c in calls if c in ("printf", "set_wake")]
        self.assertEqual(added, ["printf", "set_wake"])
        rest = [c for c in calls if c not in ("printf", "set_wake")]
        # the one rewrite: `rc = esp_now_init(); printf(ENOWINIT); ESP_ERROR_CHECK(rc);` for
        # `ESP_ERROR_CHECK(esp_now_init());`, the same call checked the same way
        i = rest.index("esp_now_init")
        self.assertEqual(rest[i:i + 2], ["esp_now_init", "ESP_ERROR_CHECK"])
        rest[i:i + 2] = ["ESP_ERROR_CHECK", "esp_now_init"]
        self.assertIn("ESP_ERROR_CHECK(rc)", self.body(text, "app_main"))
        self.assertEqual(rest, ORIGINAL_APP_MAIN)
        self.assertIn("esp_wifi_set_ps(WIFI_PS_NONE)", self.body(text, "app_main"))
        self.assertNotIn("WIFI_PS_MIN_MODEM", self.body(text, "app_main"))

    def test_ps_is_opt_in(self):
        kconfig = (APP / "Kconfig.projbuild").read_text()
        self.assertRegex(kconfig, r"config APP_ESPNOW_PS\n\s+bool [^\n]+\n\s+default n")
        self.assertIn("WIFI_PS_MIN_MODEM", self.body(self.preprocess("-DCONFIG_APP_ESPNOW_PS=1",
                                                                     "-DCONFIG_APP_ESPNOW_WAKE_WINDOW_MS=25",
                                                                     "-DCONFIG_APP_ESPNOW_WAKE_INTERVAL_MS=100"), "app_main"))


if __name__ == "__main__":
    unittest.main()
