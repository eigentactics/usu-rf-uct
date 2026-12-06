# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verifier-audit-02 R1-R4: the degenerate wave7, wave8 and phy fixtures that hid four mutants
(evidence/verifier-audit-02/section-r1r4.md).

- The appended cases have the property each fix needs: a 257 rate-table failure (R1), TIM
  bytes with neighbour bits (R2), a final tied maximum (R3), distinct public slots 32/33 (R4).
- The existing cases of the four bodies are unchanged and no other body's stream changed
  (stream-identity.json, main against branch, inputs and retail observations).
- R1-R4 survive main and are killed in both modes here, on an appended case; the unmutated C
  is accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evidence/verifier-audit-02/results-r1r4"
SPECS = {"R1-ieee80211_phy_init": 65, "R2-ieee80211_set_tim": 32,
         "R3-ieee80211_psq_find_max_bss": 2, "R4-ieee80211_send_action": 18}  # cases on main

DUMP = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path("oracle/rv32").resolve(); sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
import wave8_callbacks
out = dict(arena=v.shared.ARENA, nvs=v.NVS, ic=v.IC, w8=dict(
    (n, wave8_callbacks.cb_addr(n)) for n in wave8_callbacks.CALLBACKS), cases={})
for name in sys.argv[1:]:
    out["cases"][name] = [[list(a), bytes(m).hex()] for a, m in v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case)]
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv (verify.py's pinned unicorn)")
class Fixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python3", "-B", "-c", DUMP, "ieee80211_phy_init", "ieee80211_set_tim",
                            "ieee80211_psq_find_max_bss", "ieee80211_send_action"],
                           capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-1000:])
        cls.d = json.loads(p.stdout)
        cls.A = cls.d["arena"]

    def cases(self, name, first):
        return [(a, bytes.fromhex(m)) for a, m in self.d["cases"][name][first:]]

    def word(self, mem, addr, signed=False):
        return int.from_bytes(mem[addr - self.A:addr - self.A + 4], "little", signed=signed)

    def test_r1_real_error_code(self):
        new = self.cases("ieee80211_phy_init", 65)
        self.assertEqual(len(new), 2)
        self.assertEqual({self.word(m, self.A + 0x850) for _, m in new}, {257})   # ESP_ERR_NO_MEM

    def test_r2_neighbour_bits(self):
        new = self.cases("ieee80211_set_tim", 32)
        self.assertEqual(len(new), 16)
        ic = self.d["ic"]
        for (node, set_val), m in new:
            aid = int.from_bytes(m[node + 38 - self.A:node + 40 - self.A], "little")
            byte = m[ic + 431 + (aid >> 3) - self.A]
            self.assertNotEqual(byte & ~(1 << (aid & 7)) & 0xff, 0)   # another station's bit is set
            self.assertLessEqual(aid, 15)

    def test_r3_final_tie(self):
        (_, m), = self.cases("ieee80211_psq_find_max_bss", 2)
        nvs = self.d["nvs"]
        limit = m[nvs + 1014 - self.A]
        ap_vap = self.word(m, self.d["ic"] + 20)
        nodes = [self.word(m, ap_vap + 240 + 4 * i) for i in range(limit)]
        depths = [self.word(m, n + 264, signed=True) for n in nodes if n]
        top = max(depths)
        self.assertEqual(limit, 10)
        self.assertEqual(depths.count(top), 2)
        self.assertEqual(depths[-1], top)          # the tie is last: nothing larger overwrites it
        self.assertIn(0, depths)                  # an empty queue (`>=` would pick it over NULL)

    def test_r4_distinct_public_slots(self):
        new = self.cases("ieee80211_send_action", 18)
        w8 = self.d["w8"]
        self.assertEqual([a[1:3] for a, _ in new], [[4, 32], [4, 33], [4, 0], [4, 4]])
        for _, m in new:
            public = [self.word(m, self.A + 0x3920 + 4 * i) for i in range(34)]
            self.assertEqual(public[33], w8["action_cb_send"])
            self.assertEqual(public[32], w8["action_cb_send_ftm_req"])
            self.assertEqual(set(public[:32]), {w8["send_inval"]})


class StreamIdentity(unittest.TestCase):
    def test_only_appended_cases(self):
        s = json.loads((RESULTS / "stream-identity.json").read_text())
        four = sorted(k.split("-", 1)[1] for k in SPECS)
        self.assertEqual(s["inputs_changed"], four)
        self.assertEqual(s["retail_changed"], four)
        self.assertEqual(s["unchanged_inputs_sha256"]["main"], s["unchanged_inputs_sha256"]["branch"])
        self.assertEqual(s["unchanged_retail_sha256"]["main"], s["unchanged_retail_sha256"]["branch"])
        self.assertEqual(s["retail_bodies"], 35)
        for spec, n in SPECS.items():
            body = s["changed_bodies"][spec.split("-", 1)[1]]
            self.assertEqual(body["main_cases"], n)
            self.assertTrue(body["input_prefix_identical"] and body["retail_prefix_identical"], spec)


class Evidence(unittest.TestCase):
    def test_survive_main_killed_here(self):
        for spec, n in SPECS.items():
            main = json.loads((RESULTS / "main" / f"{spec}.json").read_text())
            here = json.loads((RESULTS / "branch" / f"{spec}.json").read_text())
            self.assertTrue(main["survivor"], spec)
            self.assertEqual(here["baseline"]["outcome"], "accepted", spec)
            for mode in ("normal", "strict"):
                self.assertEqual(main[mode]["outcome"], "accepted", (spec, mode))
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (spec, mode))
                self.assertGreaterEqual(here[mode]["case"], n, (spec, mode))   # an appended case

    def test_scan_sites_cleared(self):
        def sites(name):
            rows = [json.loads(line) for line in (RESULTS / name).read_text().splitlines()]
            return sorted((r["target"], f["pattern"], f["site"]) for r in rows for f in r["findings"])
        self.assertEqual(sites("degen-main.jsonl"), [
            ("ieee80211_phy_init", "P2-propagate", 78), ("ieee80211_psq_find_max_bss", "P4-select", 52),
            ("ieee80211_send_action", "P1-indexed", 98), ("ieee80211_set_tim", "P3", 74),
            ("ieee80211_set_tim", "P3", 102)])
        # R4's site stays reported through the kept main cases' 38-word run (section-r1r4.md).
        self.assertEqual(sites("degen-branch.jsonl"), [("ieee80211_send_action", "P1-indexed", 98)])


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
