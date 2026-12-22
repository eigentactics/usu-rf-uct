# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy stub/argument domain screen (targets._phy_stub_domain), as extended by audit A-1222.

- The range table (phy_stub_returns.STUB_RANGES) is exactly what the operation bounds of the retail
  result markers give (evidence/c3-snowball-08/libphy-stubs/retsets.json) for every stubbed callee whose
  result a libphy caller reads (a0use.json); hand ranges lie inside it.
- phy_stub_callers.json lists, for every wave43/wave44 body, every screened callee whose result it reads
  (the A-1222 finding: set_rx_sense was missing because read_hw_noisefloor had no entry).
- With unicorn: a set_rx_sense case holding a fixture noise floor the callee cannot return (2149) or an
  argument no default-build caller passes (0) is labelled and gets an in-domain twin; an in-domain case is
  not labelled; and the controls (the read_hw_noisefloor range or the argument domain removed) show
  the same bad cases going through unlabelled, as before the fix.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock

import syspath_guard

with syspath_guard.rv32_capacity():
    import catalog
    import domain_label
    import phy_hooks
    import phy_stub_returns as phy
    import targets
    try:  # the callback modules import unicorn; without it, UnderUv reruns Screen with it
        import wave44_callbacks
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

ROOT = Path(__file__).resolve().parent.parent
STUBS = ROOT / "evidence/c3-snowball-08/libphy-stubs"
RV32 = Path(__file__).resolve().parent / "rv32-capacity"
ARENA = 0x400000


class Tables(unittest.TestCase):
    def setUp(self):
        self.retsets = json.loads((STUBS / "retsets.json").read_text())
        self.a0use = json.loads((STUBS / "a0use.json").read_text())
        self.read = {c for cs in self.a0use.values() for c, v in cs.items() if v == "used"}

    def test_ranges_are_generated_from_the_retail_markers(self):
        want = {}
        for c in sorted(self.read):
            ms = self.retsets.get(c)
            if not ms or c in phy.STUB_RETURNS or all(m.startswith(("0x", "-0x")) for m in ms):
                continue
            r = phy.ranges_of(ms)
            if r:
                want[c] = r
        self.assertEqual(phy.STUB_RANGES, want)

    def test_hand_ranges_lie_inside_the_generated_ones(self):
        for c, hand in phy.HAND_RANGES.items():
            gen = phy.STUB_RANGES[c]
            for lo, hi in hand:
                self.assertTrue(any(glo <= lo and hi <= ghi for glo, ghi in gen), c)

    def test_op_bounds_known_positive_and_mutants(self):
        self.assertEqual(phy.op_bound("srai@0x16[srai a0,a0,0x2]"), (-(1 << 29), (1 << 29) - 1))
        self.assertEqual(phy.op_bound("srli@0x2c[srli a0,a0,0x10]"), (0, 0xFFFF))
        self.assertEqual(phy.op_bound("ori@0x6[ori a0,a0,-1024]"), (-1024, -1))
        self.assertEqual(phy.op_bound("0x55"), (0x55, 0x55))
        # unbounded operations stay open, and one open marker opens the whole set
        for m in ("or@0x4c[or a0,a0,a3]", "sub@0x1e[sub a0,a0,a4]", "ori@0x6[ori a0,a0,4]",
                  "andi@0x8[andi a0,a0,-4]", "lw@0x4[lw a0,0(a5)]", "ENTRY", "INDIRECT@0x10"):
            self.assertIsNone(phy.op_bound(m), m)
        self.assertIsNone(phy.ranges_of(["0x0", "addi@0x3e0[addi a0,a0,1]"]))
        self.assertEqual(phy.ranges_of(["0x0", "srli@0x1[srli s0,s0,0x10]"]), ((0, 0xFFFF),))

    def test_callers_table_is_complete(self):
        screened = set(phy.STUB_RETURNS) | set(phy.STUB_RANGES) | set(phy.HAND_RANGES)
        want = {}
        for fn, cs in self.a0use.items():
            if fn in catalog.TARGETS and catalog.TARGETS[fn][3] in ("wave43", "wave44"):
                got = sorted(c for c, v in cs.items() if c in screened and v == "used")
                if got:
                    want[fn] = got
        self.assertEqual(json.loads((RV32 / "phy_stub_callers.json").read_text()), want)
        self.assertEqual(want["set_rx_sense"], ["read_hw_noisefloor"])   # the A-1222 gap

    def test_twin_values_are_in_range(self):
        words = [0, 1, 0x7F, 0x80, 0xFF, 0x865, 0x7FFF, 0x8000, 0xFFFF, 0x10000, 0x5A5A5A5A,
                 0x80000000, 0xFFFFFC00, 0xFFFFFFFF, 0x41C9A0]
        tables = list(phy.STUB_RANGES.values()) + list(phy.HAND_RANGES.values()) + \
            [rg for dom in phy.ARG_DOMAIN.values() for rg in dom.values()]
        for rg in tables:
            for w in words:
                self.assertTrue(phy.in_ranges(phy.twin_value(w, rg), rg), (rg, hex(w)))
        # shift images keep the bits the caller reads
        self.assertEqual(phy.twin_value(0xFFFFFFE0, ((0, 0xFFFF),)), 0xFFE0)
        self.assertEqual(phy.twin_value(0x1234F678, ((-0x8000, 0x7FFF),)), 0xFFFFF678)
        self.assertEqual(phy.signed32(phy.twin_value(0x865, ((-1024, -1),))), 0x65 - 1024)

    def test_set_rx_sense_argument_domain(self):
        self.assertEqual(phy.ARG_DOMAIN["set_rx_sense"], {0: ((-99, -65),)})
        for args, res in phy.DOMAIN_CASES["set_rx_sense"]:
            self.assertTrue(phy.in_ranges(args[0], ((-99, -65),)))
            self.assertTrue(phy.in_ranges(res["read_hw_noisefloor"], phy.HAND_RANGES["read_hw_noisefloor"]))


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (UnderUv runs these with it)")
class Screen(unittest.TestCase):
    M = wave44_callbacks if HAVE_UNICORN else None

    def case(self, a0, nf, hook=None):
        mem = bytearray(phy_hooks.HOOK_OFFSET + 4 + phy_hooks.HOOK_SLOTS * phy_hooks.ENTRY)
        off = self.M.RET_MAP["read_hw_noisefloor"] - ARENA
        mem[off:off + 4] = (nf & 0xFFFFFFFF).to_bytes(4, "little")
        if hook:
            (_, blob), = phy_hooks.writes(ARENA, [(phy_hooks.RET, "read_hw_noisefloor", hook)], self.M.CALLBACKS)
            mem[phy_hooks.HOOK_OFFSET:phy_hooks.HOOK_OFFSET + len(blob)] = blob
        return (a0 & 0xFFFFFFFF,), bytes(mem), off

    def screen(self, item):
        stub = targets._phy_stub_domain("set_rx_sense", ARENA)
        args, out = stub(item)
        return args, out, list(stub.twins)

    def test_fixture_noise_floor_is_labelled_with_in_range_twin(self):
        args, mem, off = self.case(-80, 2149)
        _, out, twins = self.screen((args, mem))
        self.assertIn("read_hw_noisefloor", domain_label.reason_of(out))
        self.assertEqual(len(twins), 1)
        tw_args, tw = twins[0]
        self.assertEqual(tw_args, args)
        v = phy.signed32(int.from_bytes(tw[off:off + 4], "little"))
        self.assertTrue(-1024 <= v <= -1, v)
        self.assertIsNone(domain_label.reason_of(tw))

    def test_argument_no_caller_passes_is_labelled_with_in_domain_twin(self):
        for a0 in (0, 1, 128, -1, -100, -64, 0x7FFFFFFF):
            args, mem, _ = self.case(a0, -300)
            _, out, twins = self.screen((args, mem))
            self.assertIn("argument a0", domain_label.reason_of(out) or "", a0)
            self.assertTrue(-99 <= phy.signed32(twins[0][0][0]) <= -65)

    def test_in_domain_case_is_not_labelled(self):
        for a0, nf in ((-99, -1024), (-65, -1), (-80, -300)):
            args, mem, _ = self.case(a0, nf)
            _, out, twins = self.screen((args, mem))
            self.assertIsNone(domain_label.reason_of(out))
            self.assertEqual(twins, [])

    def test_hook_sequence_values_are_screened(self):
        args, mem, off = self.case(-80, -300, hook=[-5, 3000])
        _, out, twins = self.screen((args, mem))
        self.assertIn("read_hw_noisefloor result 3000", domain_label.reason_of(out))
        self.assertEqual(int.from_bytes(twins[0][1][off:off + 4], "little"), (-300) & 0xFFFFFFFF)  # slot untouched

    def test_control_without_the_range_the_bad_case_passes(self):
        # The state before A-1222: no range for read_hw_noisefloor, so 2149 went through unlabelled.
        args, mem, _ = self.case(-80, 2149)
        with mock.patch.object(phy, "result_ranges", lambda cb: None):
            _, out, _ = self.screen((args, mem))
        self.assertIsNone(domain_label.reason_of(out))

    def test_control_without_the_argument_domain_the_bad_case_passes(self):
        args, mem, _ = self.case(0, -300)
        with mock.patch.dict(phy.ARG_DOMAIN, clear=True):
            _, out, _ = self.screen((args, mem))
        self.assertIsNone(domain_label.reason_of(out))


class UnderUv(unittest.TestCase):
    def test_screen_with_pinned_unicorn(self):
        if HAVE_UNICORN:
            self.skipTest("unicorn importable: Screen ran directly")
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_phy_stub_domain.Screen"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        names = [n for n in dir(Screen) if n.startswith("test_")]
        for n in names:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


if __name__ == "__main__":
    unittest.main()
