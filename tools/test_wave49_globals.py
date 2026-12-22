# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls for the wave49 global-value and precondition screens (audit A-1222; coordinator rulings
2026-12-22; targets._w49_global_fields, _W49_PRECONDITIONS, _w49_stub_domain).

- The fixture's generic fill pattern in g_SC_Select (A-1222 finding 1: 0x25242322 reached
  esp_smartconfig_start_local's 0x222 fall-through) is labelled beyond domain, naming the field and value,
  and its twin holds an admitted value; every admitted value is left unlabelled.
- A range fact (g_ET_TimeOut, 15..255) labels a value outside it and admits both ends.
- The entry-state check (review 75): a smartconfig_get_status result other than 0 or 1 at
  esp_smartconfig_start_local's entry is labelled, with a status-1 twin; 0 and 1 are not.
- Mutations: the census without --data (initialized data unconstrained, as the libmesh census reads it)
  or without the g_SC_Select fact leaves the fill pattern unlabelled, so the screen depends on both.
- Each fact overrides only a non-constant, non-escaping census row, and admits the linked initial value.
Needs uv and Unicorn (the wave49 fixture module imports it)."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHECK = r"""
import copy, json, sys
from pathlib import Path
here = Path(sys.argv[1]); sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "case_families"))
import targets as T, wave49_callbacks as W, domain_label
A = 0x400000
out = {}
gw = json.loads((here / "w49_global_writers.json").read_text())
facts = json.loads((here / "w49_global_facts.json").read_text())["fields"]
sel = W.LAYOUT["g_SC_Select"][1]
status = W.RET_MAP["smartconfig_get_status"] - A

def run(name, pokes):
    mem = bytearray(0x4000)            # every stub result 0 (in every table), every global 0
    for off, width, v in pokes:
        mem[off:off + width] = (v & ((1 << 8 * width) - 1)).to_bytes(width, "little")
    lab = T._w49_stub_domain(name, A)
    args, m = lab(((0x402800,), T.CaseMemory(bytes(mem))))
    twins = [bytes(t[1]) for t in lab.twins]
    return domain_label.reason_of(m), twins

why, twins = run("esp_smartconfig_start_local", [(sel, 4, 0x25242322)])
out["fill"] = [why, [int.from_bytes(t[sel:sel + 4], "little") for t in twins]]
out["admitted"] = [run("esp_smartconfig_start_local", [(sel, 4, v)])[0] for v in range(4)]
out["four"] = run("esp_smartconfig_start_local", [(sel, 4, 4)])[0]
et = W.LAYOUT["g_ET_TimeOut"][1]
out["et"] = [run("TOUCH_Find_sync_ht40", [(et, 4, v), (W.LAYOUT["g_sync_len_min"][1], 2, 574),
                                          (W.LAYOUT["g_sync_min"][1], 2, 512)])[0] for v in (14, 15, 255, 256)]
out["pre"] = [run("esp_smartconfig_start_local", [(sel, 4, 2), (status, 4, v)])[0] for v in (0, 1, 3)]
pre_twins = run("esp_smartconfig_start_local", [(sel, 4, 2), (status, 4, 3)])[1]
out["pre_twin"] = int.from_bytes(pre_twins[0][status:status + 4], "little") if pre_twins else None

# the twin keeps the other screens' fixes: a fill byte in g_change_ap (census {0, 1}) is cleared to 0 as
# PROOF-g_change_ap.md requires, not moved to the nearest census value 1
flag = W.LAYOUT["g_change_ap"][1]
why, twins = run("sc_cmp_bssid_crc", [(flag, 1, 0x22)])
out["flag_twin"] = [why, [t[flag] for t in twins]]

def screened(gw2, facts2):
    fields = T._w49_global_fields("esp_smartconfig_start_local", gw2, facts2)
    mem = bytearray(0x4000)
    mem[sel:sel + 4] = (0x25242322).to_bytes(4, "little")
    return [b[0] for b in T._w49_global_bad(fields, mem)]

out["screened"] = screened(gw, facts)
nodata = copy.deepcopy(gw)
for row in nodata["objects"].values():
    if not row["section"].startswith((".bss", ".sbss")):
        for k in row["fields"]:
            row["fields"][k] = {"unconstrained": "initialized_data"}
out["mut_nodata"] = screened(nodata, facts)
out["mut_nofact"] = screened(gw, {k: v for k, v in facts.items() if not k.startswith("g_SC_Select")})
rows = {}
for key, fact in facts.items():
    name, field = key.split("+")
    row = next(r for r in gw["objects"].values() if r["name"] == name)
    f = row["fields"][field]
    adm = fact["values"] if "values" in fact else list(range(fact["range"][0], fact["range"][1] + 1))
    rows[key] = [row["escapes"], f.get("unconstrained"), f.get("initial", 0) in adm, Path(here.parents[1] / fact["proof"]).is_file(),
                 bool(fact.get("reviewed"))]
out["facts"] = rows
# A-1222-full: the reviewed SnifGlob+20 fact screens esp_smartconfig_stop_local (escaping census row); without
# "reviewed" the escaping row stays unconstrained
snif = W.LAYOUT["SnifGlob"][1] + 20
def snif_bad(facts2, v):
    mem = bytearray(0x4000)
    mem[snif:snif + 4] = v.to_bytes(4, "little")
    return [b[0] for b in T._w49_global_bad(T._w49_global_fields("esp_smartconfig_stop_local", gw, facts2), mem)]
unrev = copy.deepcopy(facts); unrev["SnifGlob+20:4"].pop("reviewed")
out["snif"] = [snif_bad(facts, 0x17161514), [snif_bad(facts, v) for v in (0, 1, 2, 3)], snif_bad(unrev, 0x17161514)]
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class Wave49Globals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-3000:])
        cls.r = json.loads(p.stdout.strip().splitlines()[-1])

    def test_fill_pattern_is_labelled_with_an_admitted_twin(self):
        why, twin = self.r["fill"]
        self.assertEqual(why, "global g_SC_Select+0 = 0x25242322: no in-domain writer stores it "
                              "(w49_global_writers.json, w49_global_facts.json; audit A-1222)")
        self.assertEqual(twin, [3, 0])   # nearest, then smallest admitted (the largest is the nearest)
        self.assertIn("g_SC_Select+0 = 0x4:", self.r["four"])

    def test_admitted_values_are_not_labelled(self):
        self.assertEqual(self.r["admitted"], [None, None, None, None])

    def test_range_fact(self):
        lo, a, b, hi = self.r["et"]
        self.assertIn("g_ET_TimeOut+0 = 0xe:", lo)
        self.assertIsNone(a)
        self.assertIsNone(b)
        self.assertIn("g_ET_TimeOut+0 = 0x100:", hi)

    def test_precondition(self):
        # review 75: status 1 is in domain (sc_smartconfig_restart_local after a failed stop IPC); 3 is not
        # shown reachable at entry and is labelled, with a status-1 twin that witnesses 0xee's fall-through
        ok, one, three = self.r["pre"]
        self.assertIsNone(ok)
        self.assertIsNone(one)
        self.assertRegex(three, r"^smartconfig_get_status result 0x3: not a status shown reachable at entry")
        self.assertEqual(self.r["pre_twin"], 1)

    def test_twin_keeps_the_flag_fix(self):
        why, value = self.r["flag_twin"]
        self.assertIn("g_change_ap", why)
        self.assertEqual(value, [0])

    def test_census_mutations_miss_the_fill_pattern(self):
        self.assertEqual(self.r["screened"], ["g_SC_Select+0"])
        self.assertEqual(self.r["mut_nodata"], [])
        self.assertEqual(self.r["mut_nofact"], [])

    def test_facts_override_only_non_constant_rows(self):
        self.assertEqual(set(self.r["facts"]), {"g_SC_Select+0:4", "g_ET_TimeOut+0:4", "SnifGlob+20:4", "mask_data+0:1"})
        for key, (escapes, unconstrained, initial_admitted, proof, reviewed) in self.r["facts"].items():
            with self.subTest(key=key):
                if reviewed:   # an escaping row only under an independently reviewed fact
                    self.assertEqual(unconstrained, "escape")
                else:
                    self.assertEqual(escapes, [])
                    self.assertEqual(unconstrained, "non_constant")
                self.assertTrue(initial_admitted)
                self.assertTrue(proof)

    def test_reviewed_fact_on_an_escaping_field(self):
        fill, admitted, unreviewed = self.r["snif"]
        self.assertEqual(fill, ["SnifGlob+20"])
        self.assertEqual(admitted, [[], [], ["SnifGlob+20"], []])
        self.assertEqual(unreviewed, [])


if __name__ == "__main__":
    unittest.main()
