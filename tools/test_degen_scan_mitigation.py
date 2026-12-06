# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""degen_scan.py mitigation rule (#1169): one rule per pattern, the same everywhere.

Fixes append cases and cannot remove the degenerate ones, so a P1/P3/P4 site whose cases already
hold the counter-example is kept in findings as mitigated and ranked out. The R1-R4 data below
are the wave7/wave8 observations before and after the verifier-audit-02 fixes.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent / "rv32-capacity"


def load():
    saved = sys.path[:]
    try:
        spec = importlib.util.spec_from_file_location("degen_scan_under_test", HERE / "degen_scan.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = saved


ds = load()


class P1(unittest.TestCase):
    # R4: the original 18 cases see one callback in a 38-word run from 0x403910.
    START, EXTENT = 0x403910, 38
    ORIGINAL = [(0x403920, 38), (0x4039a4, 38), (0x403900, 1)]  # category 3's own table: run 1, not adjacent

    def test_uniform_table_alone_is_exposed(self):
        self.assertEqual(ds.p1_status(self.START, self.EXTENT, self.ORIGINAL), "exposed")

    def test_distinct_slot_inside_the_run_mitigates(self):
        # the fix: public slot 33 holds its own handler, so its neighbours differ
        self.assertEqual(ds.p1_status(self.START, self.EXTENT, self.ORIGINAL + [(0x4039a4, 1)]), "mitigated")

    def test_distinct_slot_one_past_the_run_mitigates(self):
        # the fix's own send_inval run ends just before slot 32, which differs
        self.assertEqual(ds.p1_status(0x403900, 40, [(0x403900, 40), (0x4039a0, 1)]), "mitigated")

    def test_distinct_slot_far_away_does_not(self):
        self.assertEqual(ds.p1_status(self.START, self.EXTENT, [(0x403800, 1)]), "exposed")


class P3(unittest.TestCase):
    def test_no_bits_ever_kept_is_exposed(self):
        self.assertEqual(ds.p3_status([0, 0, 0]), "exposed")  # R2 before the fix

    def test_one_seeded_case_mitigates(self):
        self.assertEqual(ds.p3_status([0, 0, 0x24]), "mitigated")  # R2 after: neighbour AIDs kept

    def test_always_kept_is_not_a_finding(self):
        self.assertIsNone(ds.p3_status([0xfe, 0xff]))  # the set_tim control byte


class P4(unittest.TestCase):
    def test_never_tied_is_exposed(self):
        self.assertEqual(ds.p4_status([]), "exposed")

    def test_masked_tie_is_exposed(self):
        self.assertEqual(ds.p4_status([False]), "exposed")  # R3 before: 7, 7 then 11

    def test_tie_that_matters_mitigates(self):
        self.assertEqual(ds.p4_status([False, True]), "mitigated")  # R3 after: final tied maximum


class Equivalent(unittest.TestCase):
    """#1237: a site argued equivalent is ranked out with its argument, counted on its own."""

    def rank(self, records):
        import json
        import tempfile
        import types
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "in.jsonl"
            src.write_text("".join(json.dumps(r) + "\n" for r in records))
            ds.cmd_rank(types.SimpleNamespace(inputs=[str(src)], out=d, top=10))
            rows = [json.loads(x) for x in (Path(d) / "findings.jsonl").read_text().splitlines()]
            return rows, (Path(d) / "ranked.md").read_text()

    def finding(self, site):
        return dict(mitigated=False, pattern="P3", site=site, load_site=0xc4, cases_reaching=46,
                    evidence=dict(addresses=["0x402c84"], old_new=[["0x0", "0x10"]], cases_seeded=0))

    def test_p3_3_is_equivalent_and_a_neighbour_is_not(self):
        rows, md = self.rank([dict(family="wave56", target="r_lld_con_start", member="lld_con.o", cases=46,
                                   findings=[self.finding(0x12c), self.finding(0x130)])])
        by_site = {r["site"]: r for r in rows}
        self.assertIn("memset", by_site[0x12c]["equivalent"])
        self.assertTrue(by_site[0x12c]["mitigated"])
        self.assertNotIn("equivalent", by_site[0x130])
        self.assertFalse(by_site[0x130]["mitigated"])
        self.assertIn("1 exposed sites in 1 bodies, plus 0 mitigated", md)
        self.assertIn("and 1 argued equivalent", md)

    def test_every_entry_cites_its_evidence(self):
        for key, why in ds.EQUIVALENT.items():
            self.assertIn("section-", why, key)


if __name__ == "__main__":
    unittest.main()
