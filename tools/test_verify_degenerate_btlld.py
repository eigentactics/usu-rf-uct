# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verifier-audit-02 section-btlld: the degenerate BT LLD fixtures (wave54-56 and three
libbtdm_app_flash copies) behind the P1/P3 survivors of the degenerate-fixture scan
(evidence/verifier-audit-02/section-btlld.md).

- The appended cases have the property each fix needs: distinct procedure callbacks with a
  non-callback word at proc+4 (r_llc_proc_err_ind), a sch_prog ring whose current entry's
  callback differs from slot 0's (r_sch_prog_*), three distinct r_ke_malloc blocks on two PHYs
  (r_lld_scan_start), a control structure with format bits (r_lld_con_evt_start_cbk), a reused
  heap block (r_llc_start) and neighbour bits beside each cluster read-modify-write.
- Only the targeted bodies' streams changed, each by appended cases (stream-identity.json).
- Every mutant that survives main is killed in both modes here, on an appended case; the
  unmutated C is accepted. P3-3 (r_lld_con_start) is equivalent and survives both.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "evidence/verifier-audit-02"
RESULTS = AUDIT / "results-btlld"
FLASH_CASES = ROOT / "oracle/rv32/btdm_flash_cases"
SCH = ("r_sch_prog_rx_isr", "r_sch_prog_tx_isr", "r_sch_prog_end_isr_handler")
BODIES = {  # wave54-56 bodies with appended hand cases (btdm_app_fixtures/<name>.py)
    "r_llc_loc_con_upd_proc_err_cb", "r_llc_proc_err_ind", "r_llc_start", "r_ke_event_set",
    "r_ke_event_clear", "r_sch_slice_bg_add", "r_sch_slice_bg_remove", "r_sch_slice_fg_add",
    "r_llc_llcp_state_set", "r_llc_feats_exch_proc_err_cb", "r_llc_dle_proc_err_cb",
    "hci_le_rd_rem_feats_cmd_handler", "r_lld_scan_start", "r_lld_con_evt_start_cbk", *SCH}
FLASH_KEYS = [f"btdm_flash::{n}" for n in SCH]

DUMP = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path("oracle/rv32").resolve(); sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
import wave54_callbacks, wave55_callbacks, wave56_callbacks, wave59_callbacks
first = json.loads(sys.argv[1])
out = dict(arena=v.shared.ARENA, cases={}, addr={})
for fam, mod in (("wave54", wave54_callbacks), ("wave55", wave55_callbacks), ("wave56", wave56_callbacks),
                 ("wave59", wave59_callbacks)):
    out["addr"][fam] = dict(mod.ADDR_MAP)
    out.setdefault("layout", {})[fam] = {k: l[1] for k, l in getattr(mod, "LAYOUT", {}).items()}
for name, n in first.items():
    rows = []
    for i, (a, m) in enumerate(v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case)):
        if i < n:
            continue
        rows.append(dict(args=list(a), mem=bytes(m).hex(),
                         overlay=[[x, bytes(d).hex()] for x, d in getattr(m, "overlay", ())],
                         ret=getattr(m, "ret_by_cb", None)))
    out["cases"][name] = rows
print(json.dumps(out))
"""


def identity():
    return json.loads((RESULTS / "stream-identity.json").read_text())


@unittest.skipUnless(shutil.which("uv"), "needs uv (verify.py's pinned unicorn)")
class Fixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        first = {k: b["main_cases"] for k, b in identity()["changed_bodies"].items()}
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python3", "-B", "-c", DUMP, json.dumps(first)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-1500:])
        cls.d = json.loads(p.stdout)
        cls.A = cls.d["arena"]

    def new(self, name):
        rows = self.d["cases"][name]
        self.assertTrue(rows, name)
        return rows

    def mem(self, row):
        """Bytes at absolute addresses: the arena, then the overlays."""
        arena = bytes.fromhex(row["mem"])
        over = [(a, bytes.fromhex(h)) for a, h in row["overlay"]]

        def read(addr, n):
            for a, data in reversed(over):
                if a <= addr and addr + n <= a + len(data):
                    return data[addr - a:addr - a + n]
            return arena[addr - self.A:addr - self.A + n]
        return read

    def word(self, read, addr):
        return int.from_bytes(read(addr, 4), "little")

    def test_proc_err_ind_distinct_procedures(self):
        stubs = {self.d["addr"]["wave55"][n] for n in ("r_llc_ver_proc_err_cb", "r_llc_ch_map_up_proc_err_cb",
                                                       "r_llc_disconnect_proc_err_cb", "r_llc_dle_proc_err_cb")}
        llc_env = self.A + self.d["layout"]["wave55"]["llc_env"]
        callbacks = set()
        for row in self.new("r_llc_proc_err_ind"):
            link, proc_id = row["args"][:2]
            read = self.mem(row)
            env = self.word(read, llc_env + 4 * link)
            proc = self.word(read, env + 4 * proc_id)
            if proc:
                self.assertIn(self.word(read, proc), stubs)
                self.assertLess(self.word(read, proc + 4), 0x100)     # the type byte, not a callback
                callbacks.add(self.word(read, proc))
        self.assertEqual(len(callbacks), 4)

    def test_sch_prog_current_entry_differs_from_slot0(self):
        w56 = self.d["addr"]["wave56"]
        frm = {w56["r_lld_scan_frm_cbk"], w56["r_lld_con_frm_cbk"]}
        env_addr = self.A + self.d["layout"]["wave56"]["sch_prog_env"]
        for name in SCH:
            differ = 0
            for row in self.new(name):
                read = self.mem(row)
                env = read(env_addr, 260)
                rd = env[256]
                cb = int.from_bytes(env[16 * rd + 4:16 * rd + 8], "little")
                self.assertIn(cb, frm)
                self.assertEqual(env[16 * rd + 12], 1)               # the current entry is valid
                differ += cb != int.from_bytes(env[4:8], "little")
            self.assertGreaterEqual(differ, 3, name)

    def test_flash_copies_hold_the_same_states(self):
        w59 = self.d["addr"]["wave59"]
        frm = {w59["r_lld_scan_frm_cbk"], w59["r_lld_con_frm_cbk"]}
        for name in SCH:
            data = json.loads((FLASH_CASES / f"{name}.json").read_text())
            differ = 0
            for c in data["cases"]:
                self.assertEqual(c["base"], 5)
                env = bytes.fromhex(c["abs"][0][1])
                self.assertEqual(c["abs"][0][0], 0x41efd0)
                rd = env[256]
                cb = int.from_bytes(env[16 * rd + 4:16 * rd + 8], "little")
                self.assertIn(cb, frm)
                differ += cb != int.from_bytes(env[4:8], "little")
            self.assertGreaterEqual(differ, 3, name)

    def test_scan_start_distinct_blocks_two_phys(self):
        both = 0
        for row in self.new("r_lld_scan_start"):
            allocs = row["ret"]["mod_slot_288"]
            self.assertEqual(len(set(allocs)), len(allocs))
            read = self.mem(row)
            phys = read(row["args"][1] + 7, 1)[0]
            both += phys == 5
            self.assertEqual(len(allocs), 1 + bin(phys & 5).count("1"))
        self.assertEqual(both, 3)

    def test_con_evt_start_cbk_programmed_cs(self):
        for row in self.new("r_lld_con_evt_start_cbk"):
            read = self.mem(row)
            em = row["ret"]["plf_slot_188"]
            self.assertTrue(self.A <= em < self.A + 0x4000)       # compared arena
            link = read(row["args"][0] + 142, 1)[0]
            cs0 = int.from_bytes(read(em + 90 * link, 2), "little")
            self.assertIn(cs0 & 0x1f, (2, 3))                      # format: master / slave

    def test_llc_start_reused_block(self):
        for row in self.new("r_llc_start"):
            self.assertNotEqual(self.mem(row)(self.A + 0x2c00 + 68, 1)[0] & 0xf0, 0)

    def test_neighbour_bits(self):
        ke = self.A + self.d["layout"]["wave55"]["ke_event_env"]
        for name in ("r_ke_event_set", "r_ke_event_clear"):
            for row in self.new(name):
                pending = self.word(self.mem(row), ke)
                self.assertNotEqual(pending & ~(1 << row["args"][0]), 0, name)
                self.assertLess(pending, 1 << 15)
        sl = self.A + self.d["layout"]["wave55"]["sch_slice_env"]
        for name in ("r_sch_slice_bg_add", "r_sch_slice_bg_remove", "r_sch_slice_fg_add"):
            for row in self.new(name):
                bitmap = self.mem(row)(sl, 1)[0]
                self.assertNotEqual(bitmap & ~(1 << row["args"][0]), 0, name)
                self.assertLess(bitmap, 8)
        llc = self.A + self.d["layout"]["wave55"]["llc_env"]
        for row in self.new("r_llc_llcp_state_set"):
            read = self.mem(row)
            flags = read(self.word(read, llc + 4 * row["args"][0]) + 68, 1)[0]
            kept = {0: 0xfc, 1: 0xf3, 2: 0xf0}[row["args"][1]]
            self.assertNotEqual(flags & kept, 0)
            self.assertNotEqual(flags & 3, 3)
            self.assertNotEqual(flags & 12, 12)
        for name, fam, bit in (("r_llc_feats_exch_proc_err_cb", "wave55", 3), ("r_llc_dle_proc_err_cb", "wave55", 5),
                               ("r_llc_loc_con_upd_proc_err_cb", "wave54", 1)):
            llc = self.A + self.d["layout"][fam]["llc_env"]
            for row in self.new(name):
                read = self.mem(row)
                feats = read(self.word(read, llc + 4 * row["args"][0]) + 48, 1)[0]
                self.assertNotEqual(feats & ~(1 << bit) & 0xff, 0, name)
                self.assertEqual(feats & 4, 0)                        # r_llc_start cleared bit 2
        llc = self.A + self.d["layout"]["wave55"]["llc_env"]
        for row in self.new("hci_le_rd_rem_feats_cmd_handler"):
            read = self.mem(row)
            busy = read(self.word(read, llc + 4 * row["args"][0]) + 69, 1)[0]
            self.assertNotEqual(busy, 0)
            self.assertEqual(busy & ~0x42, 0)                          # only the other commands' bits


class StreamIdentity(unittest.TestCase):
    def test_only_appended_cases(self):
        s = identity()
        self.assertEqual(set(s["inputs_changed"]), BODIES)
        self.assertEqual(set(s["retail_changed"]), BODIES)
        self.assertEqual(s["unchanged_inputs_sha256"]["main"], s["unchanged_inputs_sha256"]["branch"])
        self.assertEqual(s["unchanged_retail_sha256"]["main"], s["unchanged_retail_sha256"]["branch"])
        self.assertEqual(s["retail_errors"], [])
        for name, body in s["changed_bodies"].items():
            self.assertGreater(body["branch_cases"], body["main_cases"], name)
            self.assertTrue(body["input_prefix_identical"] and body["retail_prefix_identical"], name)

    def test_flash_only_the_three_copies(self):
        f = identity()["flash"]
        self.assertEqual(sorted(f["changed"]), sorted(FLASH_KEYS))
        self.assertEqual(f["unchanged_sha256"]["main"], f["unchanged_sha256"]["branch"])
        for key, body in f["changed_bodies"].items():
            self.assertEqual(body["main_cases"], 10, key)                 # the generic cases
            self.assertTrue(body["retail_prefix_identical"], key)


class Evidence(unittest.TestCase):
    SPECS = sorted(p.stem for p in (AUDIT / "mutants-btlld").glob("*.json"))
    EQUIVALENT = {"P3-3-r_lld_con_start"}          # flags loaded after memset: always 0 in retail
    KILLED_ON_MAIN = {"C6-r_llc_llcp_state_set"}   # an existing searched case already seeds env[68]

    def first_case(self, spec):
        s = identity()
        body = re.sub(r"^W?[PC]\d+(-\d+)?-", "", spec)
        if spec.startswith(("P1-3", "P1-4", "P1-5")):
            return s["flash"]["changed_bodies"]["btdm_flash::" + body]["main_cases"]
        return s["changed_bodies"][body]["main_cases"]

    def test_survive_main_killed_here(self):
        self.assertEqual(len(self.SPECS), 21)
        for spec in self.SPECS:
            main = json.loads((RESULTS / "main" / f"{spec}.json").read_text())
            here = json.loads((RESULTS / "branch" / f"{spec}.json").read_text())
            self.assertEqual(here["baseline"]["outcome"], "accepted", spec)
            if spec in self.EQUIVALENT:
                self.assertTrue(main["survivor"] and here["survivor"], spec)
                continue
            self.assertEqual(main["survivor"], spec not in self.KILLED_ON_MAIN, spec)
            for mode in ("normal", "strict"):
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (spec, mode))
            if spec not in self.KILLED_ON_MAIN:
                case = here["normal"].get("case")
                if case is not None:                   # verify.py receipts name the case
                    self.assertGreaterEqual(case, self.first_case(spec), spec)

    def test_scan_sites(self):
        def sites(name):
            rows = [json.loads(line) for line in (RESULTS / name).read_text().splitlines()]
            return {(r["target"], f["pattern"], f["site"]) for r in rows for f in r["findings"]
                    if f["pattern"] in ("P1-struct", "P1-indexed", "P3")}
        main, branch = sites("degen-main.jsonl"), sites("degen-branch.jsonl")
        self.assertLessEqual(branch, main)                   # nothing new
        self.assertEqual(len(main - branch), 20)
        # Left (section-btlld.md): the kept main cases' P1 group, a structural zero after
        # memset (scan_start +0x11e), and two sites the new cases do not reach.
        targeted = {t for t, _, _ in main - branch} | {"r_llc_proc_err_ind"}
        self.assertEqual(sorted(x for x in branch if x[0] in targeted), [
            ("r_llc_proc_err_ind", "P1-struct", 108), ("r_llc_start", "P3", 374),
            ("r_lld_scan_start", "P3", 286), ("r_lld_scan_start", "P3", 2940)])

_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
