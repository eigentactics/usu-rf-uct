#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_listen.py: line parsing and the frame-to-run join, on synthetic data (no hardware)."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class PhyListenTest(unittest.TestCase):
    def setUp(self):
        saved = list(sys.path)
        self.addCleanup(setattr, sys, "path", saved)
        sys.path.insert(0, str(HERE))
        import phy_listen
        self.pl = phy_listen

    def test_parse_lines(self):
        kind, cfg = self.pl.parse_line("LISTEN ready macs=0:02:00:00:00:00:05,1:02:00:00:00:00:09 channels=1,6 "
                                       "dwell_ms=1000 receive-only", {})
        self.assertEqual(kind, "C")
        self.assertEqual(cfg["macs"], {0: "02:00:00:00:00:05", 1: "02:00:00:00:00:09"})
        kind, f = self.pl.parse_line("F 1234 1 ch=6 rssi=-71 nf=-96 sig=1 rate=0 mcs=7 cwb=0 len=1534 fc=88",
                                     cfg["macs"])
        self.assertEqual((kind, f["mac"], f["rssi"], f["mcs"], f["ch"]), ("F", "02:00:00:00:00:09", -71, 7, 6))
        kind, w = self.pl.parse_line("W 3 ch=1 ms=1000 all=55 fail=4 lost=0", {})
        self.assertEqual((kind, w["all"], w["fail"]), ("W", 55, 4))
        kind, m = self.pl.parse_line("M 3 0 n=12 rssi_mean=-70.5 rssi_min=-74 rssi_max=-68", cfg["macs"])
        self.assertEqual((kind, m["mac"], m["n"]), ("M", "02:00:00:00:00:05", 12))
        self.assertIsNone(self.pl.parse_line("I (123) wifi: something", {}))

    def test_channel_11_rejected(self):
        with self.assertRaises(SystemExit):
            self.pl.parse_channels("1,11")
        self.assertEqual(self.pl.parse_channels("1,6,9"), [1, 6, 9])

    def test_join(self):
        a, b = "02:00:00:00:00:05", "02:00:00:00:00:09"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            listen = tmp / "listen"
            listen.mkdir()
            frames = []
            # Board a: retail run at t 100..110 (rssi -60), ours run at t 200..210 (rssi -65).
            # Board b frames in the same windows must not be attributed to a's runs.
            for t in range(100, 110):
                frames.append({"wall": t + 0.5, "mac": a, "ch": 1, "rssi": -60, "nf": -95, "sig": 1, "rate": 0,
                               "mcs": 7, "cwb": 0, "len": 100, "fc": "88"})
                frames.append({"wall": t + 0.5, "mac": b, "ch": 6, "rssi": -80, "nf": -95, "sig": 0, "rate": 11,
                               "mcs": 0, "cwb": 0, "len": 100, "fc": "08"})
            for t in range(200, 210):
                frames.append({"wall": t + 0.5, "mac": a, "ch": 1, "rssi": -65, "nf": -94, "sig": 1, "rate": 0,
                               "mcs": 5, "cwb": 0, "len": 100, "fc": "88"})
            frames.append({"wall": 150.0, "mac": a, "ch": 1, "rssi": -10, "nf": -95, "sig": 0, "rate": 0,
                           "mcs": 0, "cwb": 0, "len": 100, "fc": "08"})  # between runs: ignored
            (listen / "frames.jsonl").write_text("".join(json.dumps(f) + "\n" for f in frames))
            runs = tmp / "runs"
            for name, image, start in (("wpa2-r1-retail", "retail", 100), ("wpa2-r1-ours", "ours", 200)):
                (runs / name).mkdir(parents=True)
                (runs / name / "run.json").write_text(json.dumps({
                    "image": image, "board_mac": a,
                    "phases": [{"name": "load", "wall_start": start, "wall_end": start + 10},
                               {"name": "txpower-6", "wall_start": start + 20, "wall_end": start + 30}]}))
            out = tmp / "join.json"
            with contextlib.redirect_stdout(io.StringIO()) as text:
                self.pl.main(["join", "--listen", str(listen), "--runs", str(runs), "--board", f"s3-board-a={a}",
                              "--json", str(out)])
            result = json.loads(out.read_text())
            summary = {(s["image"], s["kind"]): s for s in result["summary"]}
            self.assertEqual(set(summary), {("retail", "load"), ("ours", "load")})
            self.assertEqual(summary[("retail", "load")]["frames"], 10)
            self.assertEqual(summary[("retail", "load")]["rssi_median_of_runs"], -60)
            self.assertEqual(summary[("ours", "load")]["rssi_median_of_runs"], -65)
            self.assertEqual(summary[("ours", "load")]["board"], "s3-board-a")
            self.assertIn("| s3-board-a | retail | load | 1 |", text.getvalue())
            empty = [r for r in result["rows"] if r["phase"] == "txpower-6"]
            self.assertTrue(empty and all(r["frames"] == 0 for r in empty))


if __name__ == "__main__":
    unittest.main()
