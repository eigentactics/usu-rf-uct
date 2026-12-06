# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Power referee tooling: calibrate.py recovers synthetic coefficients, its controls catch bad
alignment, the instrument adapters parse their wire formats, and score.py's verdicts on the
recorded fixtures."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import socketserver
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PT = HERE / "power-trace"
FIX = HERE / "fixtures"


def modules():
    saved = list(sys.path)
    sys.path.insert(0, str(PT))
    try:
        import calibrate, instruments, model, pwrlog, score, synth  # noqa: E401
        return calibrate, instruments, model, pwrlog, score, synth
    finally:
        sys.path[:] = saved


calibrate, instruments, model, pwrlog, score, synth = modules()
TRUTH = {"i_rf_mA": 78.0, "i_cpu_mA": 22.0, "i_ls_mA": 0.9, "i_tx_mA@40": 95.0, "i_tx_mA@60": 140.0}


def run_fit(directory, **kw):
    log = pwrlog.parse_file(directory / "serial.log")
    current = calibrate.read_current(directory / "current.csv")
    return log, current, calibrate.fit(log, current, int(current.meta["baud"]), reps=20, **kw)


class SyntheticRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = synth.generate(Path(cls.tmp.name) / "s", seed=11, scale=0.6)
        cls.log, cls.current, cls.result = run_fit(cls.dir)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_coefficients_recovered_within_their_intervals(self):
        c, ci = self.result["coefficients"], self.result["ci95"]
        for name, true in TRUTH.items():
            with self.subTest(name=name):
                self.assertLess(abs(c[name] - true) / true, 0.04, f"{name} {c[name]} vs {true}")
                self.assertTrue(ci[name][0] <= true <= ci[name][1], f"{name} {ci[name]} excludes {true}")

    def test_wake_charge_is_flagged_not_trusted(self):
        # a 150 us pulse at a 1 kHz sample rate: the fit must say it is poorly determined unless
        # its interval covers the truth
        ci = self.result["ci95"]["q_wake_uC"]
        self.assertTrue("q_wake_uC" in self.result["poorly_determined"] or ci[0] <= 6.0 <= ci[1])

    def test_clock_recovered(self):
        clock = self.result["clock"]
        self.assertLess(abs(clock.a - synth.CLOCK["offset_s"]), 300e-6)
        self.assertLess(abs((clock.r - 1) * 1e6 - synth.CLOCK["drift_ppm"]), 2.0)
        self.assertGreater(self.result["alignment"]["fine"]["edges_used"], 100)

    def test_controls_clearly_worse(self):
        controls = self.result["controls"]
        self.assertTrue(controls["clearly_worse"], controls)
        self.assertLess(controls["shuffled_r2"], 0.5)
        self.assertLess(controls["misaligned_r2"], controls["r2"] - 0.05)

    def test_misaligned_events_fit_clearly_worse(self):
        # every PWREV time shifted by 50 ms against the PWR lines: outside the edge search, so the
        # alignment cannot recover and the fit must degrade visibly
        shifted = Path(self.tmp.name) / "shifted"
        shifted.mkdir()
        lines = []
        for line in (self.dir / "serial.log").read_text().splitlines():
            parts = line.split()
            if len(parts) == 5 and parts[1] == "PWREV" and parts[2].isdigit():
                parts[2] = str((int(parts[2]) + 50_000) % (1 << 32))
                line = " ".join(parts)
            lines.append(line)
        (shifted / "serial.log").write_text("\n".join(lines) + "\n")
        (shifted / "current.csv").write_text((self.dir / "current.csv").read_text())
        _, _, bad = run_fit(shifted)
        self.assertTrue(self.result["alignment_ok"], self.result["alignment_problems"])
        self.assertFalse(bad["alignment_ok"])
        self.assertLess(bad["fit"]["r2"], self.result["fit"]["r2"] - 0.05)
        worst = max(abs(bad["coefficients"][n] - t) / t for n, t in TRUTH.items())
        self.assertGreater(worst, 0.10)

    def test_window_check_and_coefficients_file(self):
        data = calibrate.coefficients_file(self.result, "fit-test", {})
        check = calibrate.window_check(self.log, self.current, self.result, data)
        self.assertGreater(len(check["windows"]), 3)
        self.assertLess(check["mean_abs_error_pct"], 1.0)
        m = model.Model(data)
        self.assertEqual(m.missing, [])
        text = calibrate.header(data)
        self.assertIn('#define PT_MODEL_ID "fit-test"', text)
        self.assertIn("#define PT_MODEL_I_RF_MA", text)
        # every value must be a valid C float literal (5f is not; 5.0f is)
        import re
        for literal in re.findall(r"#define PT_MODEL_(?!ID)\w+ (\S+)", text):
            self.assertRegex(literal, r"^-?\d+(\.\d*)?(e[-+]?\d+)?f$|^-?\d+e[-+]?\d+f$", literal)
        five = calibrate.header(dict(data, voltage_V=5))
        self.assertIn("#define PT_MODEL_V 5.0f", five)
        with self.assertRaises(SystemExit):
            calibrate.header(dict(data, model="fit %s"))


class Identifiability(unittest.TestCase):
    def test_light_sleep_absent_is_not_identifiable(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = synth.generate(Path(tmp) / "nols", seed=12, scale=0.3, light_sleep=False)
            _, _, result = run_fit(d)
        self.assertIsNone(result["coefficients"]["i_ls_mA"])
        self.assertIn("never occurs", result["dropped"]["i_ls_mA"])
        self.assertLess(abs(result["coefficients"]["i_cpu_mA"] - 22.0) / 22.0, 0.03)


class Parsing(unittest.TestCase):
    def test_unwrap_across_32_bits(self):
        wrap = 1 << 32
        lines = [f"PWR t_ms={(wrap - 1000) // 1000} win_ms=10000 rf_on_ms=0",
                 "PWREV dump n=2 overwritten=0",
                 f"PWREV {wrap - 500} phy_en_in 1",
                 "PWREV 700 phy_dis_out 1"]
        log = pwrlog.parse(lines)
        times = [e.t_us for e in log.events]
        self.assertEqual(times, [wrap - 500, wrap + 700])
        self.assertEqual(log.coverage(), [(wrap - 500, wrap + 700)])

    def test_overwritten_dump_starts_new_span(self):
        lines = ["PWREV dump n=1 overwritten=0", "PWREV 100 phy_en_in 1",
                 "PWREV dump n=1 overwritten=5", "PWREV 900 phy_dis_out 1", "PWREV 950 close 0"]
        self.assertEqual(pwrlog.parse(lines).coverage(), [(900, 950)])

    def test_nominal_model_matches_board(self):
        log = pwrlog.parse_file(FIX / "power-trace-02" / "smoke-k6b-pwr.log")
        m = model.Model.load()
        for w in log.windows:
            self.assertAlmostEqual(m.window_mJ(w)[0], float(w.fields["model_mJ"]), delta=0.5)


class FakeBus:
    def __init__(self, regs):
        self.regs, self.writes = dict(regs), []

    def write_reg16(self, addr, reg, value):
        self.writes.append((addr, reg, value))

    def read_reg16(self, addr, reg):
        return self.regs[reg]


class Instruments(unittest.TestCase):
    def test_ina219(self):
        # shunt -1.20 mV (two's complement), bus 5.004 V
        bus = FakeBus({0x01: 0x10000 - 120, 0x02: (1251 << 3)})
        ina = instruments.Ina219(bus, 0x40, shunt_ohm=0.1, range_mV=80, bits=12)
        self.assertEqual(bus.writes[0][:2], (0x40, 0x00))
        self.assertEqual(bus.writes[0][2] & 0b111, 0b111)            # continuous shunt and bus
        _, current, volts = ina.read()
        self.assertAlmostEqual(current, -12.0)
        self.assertAlmostEqual(volts, 5.004)
        self.assertEqual(ina.describe()["conversion_us"], 532)

    def test_rigol_profile_against_fake_scope(self):
        data = bytes([100, 110, 120, 130, 140])
        pre = "0,0,5,1,1.0e-05,-2.0e-05,0,0.01,20,100"

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                for raw in self.rfile:
                    cmd = raw.decode().strip()
                    if cmd == "*IDN?":
                        self.wfile.write(b"RIGOL TECHNOLOGIES,DS1054Z,FAKE,00.04.05\n")
                    elif cmd == "*OPC?":
                        self.wfile.write(b"1\n")
                    elif cmd == ":WAV:PRE?":
                        self.wfile.write(pre.encode() + b"\n")
                    elif cmd == ":WAV:DATA?":
                        self.wfile.write(b"#9" + f"{len(data):09d}".encode() + data + b"\n")

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            scope = instruments.ScpiScope("127.0.0.1", "rigol-ds1000z", channel=1, shunt_ohm=0.5,
                                          port=server.server_address[1])
            self.assertIn("DS1054Z", scope.idn)
            t_trigger, times, volts, _ = scope.capture(0.0)
            # rigol: volts = (code - yorig - yref) * yinc
            self.assertEqual([round(v, 3) for v in volts], [-0.2, -0.1, 0.0, 0.1, 0.2])
            self.assertAlmostEqual(times[0], -2e-05)
            self.assertAlmostEqual(times[1] - times[0], 1e-05)
            samples = list(scope.samples())
            self.assertAlmostEqual(samples[4][1], 0.2 / 0.5 * 1000)    # mA through 0.5 ohm
            scope.close()
        finally:
            server.shutdown()
            server.server_close()
        with self.assertRaises(SystemExit):
            instruments.ScpiScope.__new__(instruments.ScpiScope).__init__("127.0.0.1", "siglent-sds", port=1)

    def test_replay_and_csv_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = synth.generate(Path(tmp) / "r", seed=13, scale=0.05)
            source = instruments.ReplaySource(d / "current.csv", start_s=100.0)
            out = Path(tmp) / "copy.csv"
            n = instruments.write_csv(out, source, source.samples(), {"baud": 921600})
            current = calibrate.read_current(out)
            self.assertEqual(len(current.t), n)
            self.assertAlmostEqual(current.t[0], 100.0)
            self.assertEqual(current.meta["baud"], "921600")
            self.assertEqual(current.meta["conversion_us"], "532")


def score_args(**kw):
    args = score.parser().parse_args(["x"])
    for k, v in kw.items():
        setattr(args, k, v)
    return args


class Scoring(unittest.TestCase):
    runs = FIX / "power-score-01" / "runs"

    def verdict(self, cand, base, cand_image=None, base_image=None, model_path=None):
        m = model.Model.load(model_path)
        c = score.load_run(cand, cand_image)
        b = score.load_run(base, base_image) if base else None
        return score.score(c, b, m, score_args())

    def test_power_save_none_is_worse_than_min_modem(self):
        v = self.verdict(self.runs / "ap0s" / "k6b-none-r1", self.runs / "ap0s" / "k6b-min-r1")
        self.assertEqual(v["verdict"], "worse")
        self.assertGreater(v["delta_pct"], 100)
        self.assertTrue(all(c["status"] == "pass" for c in v["candidate"]["constraints"]))

    def test_ours_matches_retail(self):
        v = self.verdict(self.runs / "ctl0" / "k6b-ours-r1", self.runs / "ctl0" / "k6b-retail-r1")
        self.assertEqual(v["verdict"], "same")

    def test_throughput_regression_blocks_the_score(self):
        v = self.verdict(self.runs / "ap0s" / "k6b-min-r2", self.runs / "ap0s" / "k6b-min-r1")
        self.assertEqual(v["verdict"], "no-score")
        self.assertEqual(v["blocked_by"], ["latency_vs_baseline"])

    def test_mesh_run(self):
        v = self.verdict(FIX / "power-trace-03", FIX / "power-trace-03", "ours", "retail")
        self.assertEqual(v["verdict"], "same")
        delivery = [c for c in v["candidate"]["constraints"] if c["name"] == "mesh_delivery"][0]
        self.assertEqual(delivery["status"], "pass")
        self.assertIn("117 of 118", delivery["evidence"])

    def test_pwr_only_fixture_cannot_score(self):
        log = FIX / "power-trace-02" / "smoke-k6b-pwr.log"
        v = self.verdict(log, log, "ours", "retail")
        self.assertEqual(v["verdict"], "no-score")
        self.assertIn("load_complete", v["blocked_by"])

    def test_model_hole_blocks_the_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = json.loads((PT / "models" / "nominal-v0.json").read_text())
            data["model"] = "fit-hole"
            data["coefficients"]["i_ls_mA"] = None
            path = Path(tmp) / "m.json"
            path.write_text(json.dumps(data))
            m = model.Model.load(path)
            run = SimpleNamespace(windows=pwrlog.parse(["PWR t_ms=10 win_ms=10000 rf_on_ms=10 ls=3/500ms"]).windows,
                                  outcomes=["passed"], records=[], serial_text={}, kind="station", nodes={})
            checks = score.constraints(run, m, None, score_args())
        cover = [c for c in checks if c["name"] == "model_covers_run"][0]
        self.assertEqual(cover["status"], "fail")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
