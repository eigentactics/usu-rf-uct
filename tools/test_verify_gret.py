# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's distinct-return second pass, gret (evidence/verifier-audit-01, class G;
section-g.md).

gret.py imports only zlib, so it is loaded by path here; the family observers import unicorn,
so the call-site checks run in a child process (uv) that loads them with rv32-capacity on its
own sys.path. This process's sys.path is never changed.

- Off path: at every family fallback site that calls gret.word() (each `_gret_word(` in
  wave53..57_callbacks.py; the list below must name them all), the observer writes exactly the
  old RET_SLOT / RET_MAP word to a0, with no tracker and with a main-pass (inactive) tracker,
  which only counts the call. An active tracker answers with a word of its own instead.
- A case's own ret_by_cb entry still wins over the pass at the generic sites.
- The pass's words are distinct per callee, call and case, aligned pointers into ENV_BUF, and
  pass the map check against the BT machines' memory map; a word in the CODE window or one
  whose unaligned `w || w` window is mapped is refused; when no word passes, the call keeps
  the default and finish() raises Skip.
- GRET_EXEMPT starts empty.
- G2, G3, G5 survive on main (results/g/*-main.json) and fail under C3_STRICT_LOGS=1, where the
  pass runs (results/g/*-gret.json, with the pass's call list in the diagnostic); normal mode,
  without the pass (cost), accepts them as main does; the unmutated copies are accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "unicorn==2.1.4", "--with", "pyelftools==0.33"]
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/g"
SHOWN = ("G2-r_lld_cca_chan_perm-swapped-halves",
         "G3-hci_le_rd_adv_ch_tx_pw_cmd_handler-index-for-dbm",
         "G5-r_rw_crypto_aes_result_handler-start-result-for-release")
# Every fallback site that calls gret.word(): (family, machine name, callback).
SITES = (
    ("wave53", "rw_le_error_print", None),  # generic RET_MAP read (callback: first RET_MAP name)
    ("wave54", "r_lld_init_process_pkt_rx_adv_ext_ind", "ip_slot_548"),
    ("wave54", "some_body", "ip_slot_0"),
    ("wave55", "r_lld_sync_process_pkt_rx_pkt_check", "ip_slot_548"),
    ("wave55", "r_lld_sync_process_pkt_rx_pkt_check", "coex_slot_32"),
    ("wave55", "some_body", "ip_slot_0"),
    ("wave56", "some_body", "ip_slot_0"),
    ("wave57", "some_body", "ip_slot_0"),
)
# Live map of a wave54 machine (verify.Machine(...).cpu.mem_regions(); perms: 1 R, 2 W, 4 X).
REGIONS = [(0x10000, 0x2FFFF, 5), (0x400000, 0x403FFF, 3), (0x410000, 0x44FFFF, 7),
           (0x800000, 0x803FFF, 3), (0x3FCB0000, 0x3FCFFFFF, 7), (0x60000000, 0x60040FFF, 7)]

CHILD = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import gret, wave53_callbacks, wave54_callbacks, wave55_callbacks, wave56_callbacks, wave57_callbacks
from unicorn import riscv_const as rv
mods = dict(wave53=wave53_callbacks, wave54=wave54_callbacks, wave55=wave55_callbacks,
            wave56=wave56_callbacks, wave57=wave57_callbacks)
REGIONS = json.loads(sys.argv[3])
OLD = 0x12345678


class Cpu:
    def __init__(self, slot):
        self.regs, self.mem = {}, {}
        self.mem_write(slot, OLD.to_bytes(4, "little"))
    def reg_read(self, r):
        return self.regs.get(r, 0)
    def reg_write(self, r, v):
        self.regs[r] = v
    def mem_read(self, a, n):
        return bytes(self.mem.get(a + i, 0) for i in range(n))
    def mem_write(self, a, data):
        for i, b in enumerate(data):
            self.mem[a + i] = b
    def mem_regions(self):
        return [tuple(r) for r in REGIONS]


class M:
    pass


out = []
for family, name, callback in json.loads(sys.argv[2]):
    mod = mods[family]
    if callback is None:
        callback = next(iter(mod.RET_MAP))
    slot = mod.RET_MAP[callback] if family == "wave53" else mod.RET_SLOT
    row = dict(family=family, name=name, callback=callback)
    for mode in ("none", "inactive", "active", "own"):
        m = M(); m.name = name; m.band_calls = []; m.ret_by_cb = None
        if mode == "own":
            m.ret_by_cb = {callback: 0x77}
        if mode != "none":
            m.gret = gret.Tracker(Cpu(slot), active=mode in ("active", "own"))
        cpu = Cpu(slot)
        mod.observe(m, callback, 0x400000, cpu, rv)
        row[mode] = cpu.reg_read(rv.UC_RISCV_REG_A0)
        if mode != "none":
            row[mode + "_calls"] = m.gret.calls
    out.append(row)
print(json.dumps(out))
'''


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OffPath(unittest.TestCase):
    def test_sites_listed(self):
        found = sum(len(re.findall(r"_gret_word\(machine", (RV / f"wave{w}_callbacks.py").read_text()))
                    for w in range(53, 58))
        self.assertEqual(found, len(SITES), "every gret.word() call site needs a SITES entry")

    def test_sites_return_old_word(self):
        result = subprocess.run([*UV, "python3", "-I", "-c", CHILD, str(RV), json.dumps(SITES), json.dumps(REGIONS)],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), len(SITES))
        for row in rows:
            with self.subTest(**{k: row[k] for k in ("family", "name", "callback")}):
                self.assertEqual(row["none"], 0x12345678)
                self.assertEqual(row["inactive"], 0x12345678)
                self.assertEqual(row["inactive_calls"], 1)
                self.assertNotEqual(row["active"], 0x12345678)
                self.assertEqual(row["active_calls"], 1)
                if row["callback"] == "ip_slot_548" and row["family"] == "wave54":
                    continue  # this site has no ret_by_cb branch
                self.assertEqual(row["own"], 0x77, "a case's ret_by_cb entry wins over the pass")
                self.assertEqual(row["own_calls"], 0)


class Words(unittest.TestCase):
    def setUp(self):
        self.g = load("gret_under_test", RV / "gret.py")

    def test_distinct_and_mapped(self):
        for index in range(3):
            t = self.g.Tracker(None, active=True)
            t.reset(index)
            t._regions = REGIONS
            words = []
            for n in range(4):
                for callee in ("ip_slot_2396", "mod_slot_64", "coex_slot_0"):
                    w = t.answer(callee, 0x425800)
                    self.assertTrue(self.g.map_ok(REGIONS, w))
                    self.assertEqual(w & 3, 0)
                    self.assertTrue(0x425800 <= w < 0x425800 + 0x24 * 64)
                    words.append(w)
            self.assertEqual(len(set(words)), 12, f"case {index}: twelve calls, twelve words")
            self.assertEqual([c[:2] for c in t.applied][:3], [("ip_slot_2396", 0), ("mod_slot_64", 0), ("coex_slot_0", 0)])
        self.assertNotEqual(self.g.candidates("x", 0, 0)[0], self.g.candidates("x", 0, 1)[0])

    def test_map_check(self):
        self.assertFalse(self.g.map_ok(REGIONS, 0x10040))     # CODE window, read-only
        self.assertFalse(self.g.map_ok(REGIONS, 0x900000))    # unmapped
        self.assertTrue(self.g.map_ok(REGIONS, 0x425800))
        self.assertFalse(self.g.map_ok(REGIONS, 0x425960))    # w || w at +1 is 0x600042 59: MMIO

    def test_skip_when_nothing_passes(self):
        t = self.g.Tracker(None, active=True)
        t._regions = [(0x0, 0xFFFFFFFF, 7)]  # every window mapped
        self.assertEqual(t.answer("x", 5), 5)
        with self.assertRaises(self.g.Skip):
            t.finish()

    def test_inactive_counts_only(self):
        t = self.g.Tracker(None, active=False)
        self.assertEqual(self.g.word(type("M", (), {"gret": t})(), "x", None, 9), 9)
        self.assertEqual(t.calls, 1)
        self.assertEqual(self.g.word(object(), "x", None, 9), 9)


class Verify(unittest.TestCase):
    def test_exempt_empty(self):
        text = (RV / "verify.py").read_text()
        self.assertIn("GRET_EXEMPT = {}\n", text)

    def test_skip_table(self):
        # GRET_SKIP names llm_hci_env_init only (ruling #1023), with a written reason.
        text = (RV / "verify.py").read_text()
        table = text[text.index("GRET_SKIP = {"):text.index("_gret = gret")]
        self.assertEqual(re.findall(r'^    "(\w+)": \(', table, re.M), ["llm_hci_env_init"])
        self.assertNotIn("widen", (RV / "gret.py").read_text() + text[text.index("class Machine"):])

    def test_mutant_evidence(self):
        for stem in SHOWN:
            with self.subTest(stem):
                main = json.loads((EVIDENCE / f"{stem}-main.json").read_text())
                self.assertTrue(main["survivor"])
                graded = json.loads((EVIDENCE / f"{stem}-gret.json").read_text())
                self.assertEqual(graded["baseline"]["outcome"], "accepted")
                # The pass runs under C3_STRICT_LOGS=1 only (cost): normal mode accepts as main does.
                self.assertEqual(graded["normal"]["outcome"], "accepted")
                self.assertEqual(graded["strict"]["outcome"], "behavior_failure")
                self.assertIn("gret_retail_calls", str(graded["strict"].get("diagnostic")))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
