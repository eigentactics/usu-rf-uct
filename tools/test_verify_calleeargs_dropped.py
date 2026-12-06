# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""calleeargs round 3: the registers the wave50/51 and wave53..57 records drop
(evidence/verifier-audit-01/section-calleeargs.md, "Round 3").

- dropped_table(): a BT family takes its table-slot labels from calleeargs_btdm.json and never
  from calleeargs_live.json's (Wi-Fi) osi_slot_* entries; named labels come from calleeargs_live.
- A dropped-only Tracker compares only the table registers no record field carries, skips a
  label whose fields carry them all, and counts RECORD_UNALIGNED labels without comparing them.
- calleeargs_btdm.json equals a fresh `btdm_live_args.py --calleeargs` (IDF toolchain and uv).
- B3 and B4 survive main and fail both modes here with a calleeargs diagnostic.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/calleeargs"


def load():
    spec = importlib.util.spec_from_file_location("calleeargs_dropped_under_test", RV / "calleeargs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeRv:
    UC_RISCV_REG_A0 = 10


class FakeCpu:
    def __init__(self, regs):
        self.regs = regs

    def reg_read(self, reg):
        return self.regs.get(reg, 0)


class FakeImage:
    def normalise(self, value, counts, read=None):
        return value


class Table(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.live = {"osi_slot_60": [1], "hal_get_tsf_time": [0], "named": [0, 2]}
        self.btdm = {"plf_slot_8": [1, 2], "ip_slot_380": [0, 1, 2, 3, 4], "named": [0, 1, 2]}

    def test_bt_family(self):
        t = self.m.dropped_table("wave56", self.live, self.btdm)
        self.assertEqual(t["plf_slot_8"], [1, 2])
        self.assertNotIn("osi_slot_60", t)          # Wi-Fi's wifi_osi_funcs_t, not the BT table
        self.assertEqual(t["named"], [0, 2])        # named labels: calleeargs_live (no forwards)
        self.assertEqual(t["hal_get_tsf_time"], [0])

    def test_mesh_family(self):
        self.assertIs(self.m.dropped_table("wave51", self.live, self.btdm), self.live)

    def test_families(self):
        self.assertEqual(self.m.DROPPED_ONLY_FAMILIES,
                         ("wave50", "wave51", "wave53", "wave54", "wave55", "wave56", "wave57"))
        self.assertFalse(hasattr(self.m, "SKIP_FAMILIES"))


class DroppedOnly(unittest.TestCase):
    def setUp(self):
        self.m = load()
        regmap = {"plf_slot_8": [0], "carried_all": [0, 1], "ordered": [1, 2]}
        self.t = self.m.Tracker(FakeCpu({10: 0, 11: 0x10058, 12: 0x1902}), FakeRv, FakeImage(),
                                {"plf_slot_8": [1, 2], "carried_all": [0, 1], "ordered": [0, 1, 2], "u": [0]},
                                regmap=lambda label: regmap.get(label, [0, 1]), unaligned=frozenset({"u"}))

    def test_only_dropped_registers(self):
        self.t.capture(("plf_slot_8", 0))            # wave56: ARITY 1 records a0 only
        self.t.capture(("carried_all", 1, 2))        # every live register has a field
        self.t.capture(("ordered", "RODATA", 0x1902))  # fields are a1, a2 (live-table order)
        self.t.capture(("u", 5))                     # special observer branch: not compared
        self.assertEqual(self.t.observed, [(0, "plf_slot_8", (1, 2), (0x10058, 0x1902)),
                                           (2, "ordered", (0,), (0,))])
        self.assertEqual(self.t.counts["unaligned:u"], 1)
        self.assertEqual(self.t.counts["carried"], 4)
        self.assertEqual(self.t.counts["dropped_calls"], 2)

    def test_short_record_carries_only_its_fields(self):
        self.t.capture(("carried_all", 1))           # one field: a1 is not carried
        self.assertEqual(self.t.observed, [(0, "carried_all", (1,), (0x10058,))])

    def test_default_tracker_unchanged(self):
        t = self.m.Tracker(FakeCpu({10: 1, 11: 2}), FakeRv, FakeImage(), {"cb": [0, 1]})
        t.capture(("cb", 1, 2))
        self.assertEqual(t.observed, [(0, "cb", (0, 1), (1, 2))])


@unittest.skipUnless(shutil.which("riscv32-esp-elf-objdump") and shutil.which("uv"), "needs the IDF toolchain and uv")
class Fresh(unittest.TestCase):
    def test_btdm_table_matches_a_fresh_generation(self):
        p = subprocess.run(["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python3", "-B", str(RV / "btdm_live_args.py"), "--calleeargs", "--check"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-1000:])

    def test_known_entries(self):
        table = json.loads((RV / "calleeargs_btdm.json").read_text())
        self.assertEqual(table["plf_slot_8"], [1, 2])   # r_assert_err(cond, file, line): a1, a2
        self.assertNotIn("osi_slot_0", table)           # osi slots: declared, not read


class Evidence(unittest.TestCase):
    def test_b3_b4_survive_main_and_fail_here(self):
        for name in ("B3-r_lld_core_init-assert-line", "B4-esp_mesh_sync_interface_tsf-interface-id"):
            main = json.loads((EVIDENCE / f"{name}-main.json").read_text())
            here = json.loads((EVIDENCE / f"{name}.json").read_text())
            self.assertEqual(here["baseline"]["outcome"], "accepted", name)
            for mode in ("normal", "strict"):
                self.assertEqual(main[mode]["outcome"], "accepted", (name, mode))
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (name, mode))
                self.assertIn("calleeargs", here[mode]["diagnostic"], (name, mode))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
