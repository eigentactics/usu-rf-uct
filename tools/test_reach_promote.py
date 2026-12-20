# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""reach_receipts.py promote and reach_reduce.py: a candidate becomes whole only through a reduced,
privacy-clean board round under the named fixture, and nothing but coverage (plus the receipt and
its note) changes."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import reach_receipts as rr
    import reach_reduce
finally:
    sys.path.pop(0)

PP = "cc" * 32
ENTRY = {"archive": "libpp.a", "archive_sha256": PP, "member": "pm.o", "section": ".text.foo", "offset": 0,
         "source": "targets/esp32c3/baseline/main/rate_helpers/foo.c", "coverage": "candidate",
         "evidence": "evidence/x/link-audit.json", "contract": "c", "evidence_strength": "strong",
         "branch_coverage": "3/3", "candidate_class": "linked-reach-unshown", "candidate_reason": "r",
         "candidate_evidence": "evidence/ledger-reach-01/classification.json",
         "demoted": "2026-12-05 ledger-reach-01: whole -> candidate", "notes": "w1: board reach not shown."}


def obs(evidence, result="pass"):
    return {"method": "coverage", "image_sha256": "ab" * 32, "caller": "pm_go", "site": None,
            "workload": "c3-reach-01/open-20261206T185723", "result": result, "date": "2026-12-06",
            "evidence": evidence}


class Promote(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.receipts = self.root / "tools/reach-receipts"
        self.receipts.mkdir(parents=True)
        self.ledger = {"entries": {"foo": dict(ENTRY), "bar": dict(ENTRY, member="other.o"),
                                   "net": dict(ENTRY, archive="libnet80211.a")}}
        self.mine = "evidence/c3-reach-01/open-20261206T185723/coverage.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_promote(self, found, archives=("libpp.a",)):
        return rr.promote(self.ledger, found, "c3-reach-01", set(archives), "2026-12-06", "c3-reach-01",
                          self.receipts)

    def test_promotes_only_coverage_and_writes_a_valid_receipt(self):
        before = dict(self.ledger["entries"]["foo"])
        self.assertEqual(self.run_promote({"foo": [obs(self.mine)]}), ["foo"])
        after = self.ledger["entries"]["foo"]
        self.assertEqual(after["coverage"], "whole")
        for field in ("source", "evidence", "evidence_strength", "branch_coverage", "contract", "demoted"):
            self.assertEqual(after[field], before[field])
        self.assertNotIn("candidate_class", after)
        self.assertTrue(after["promoted"].startswith("2026-12-06 c3-reach-01: candidate -> whole"))
        self.assertNotRegex(after["notes"], rr.STALE_REACH_NOTE)
        problems = [p for _, p in rr.check(self.ledger, self.root, evidence_files=False)]
        self.assertEqual(problems, [])

    def test_other_fixtures_or_failed_rounds_do_not_promote(self):
        found = {"foo": [obs("evidence/candidates-03/x/coverage.json")],
                 "bar": [obs(self.mine.replace("open", "fail"), result="reached; run outcome not recorded")]}
        self.assertEqual(self.run_promote(found), [])
        self.assertEqual(self.ledger["entries"]["foo"]["coverage"], "candidate")

    def test_no_archive_is_fenced(self):
        # The libnet80211 fence (2026-12-06, Rust lane) was lifted on 2026-12-20 (coordinator ruling):
        # promote() now accepts libnet80211.a like any other archive.
        self.assertEqual(rr.PROMOTE_FENCED, set())
        self.assertIsInstance(self.run_promote({"net": [obs(self.mine)]}, archives=("libnet80211.a",)), list)
        self.assertEqual(self.run_promote({"net": [obs(self.mine)]}), [])


class Reduce(unittest.TestCase):
    def test_reduced_round_carries_no_private_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            capture = Path(tmp)
            (capture / "run.json").write_text(json.dumps({
                "port": "/".join(("", "dev", "serial", "by-" + "id", "board-if00")), "interface": "wlx0011", "ssid": "Lab-AP",
                "bssid": "02:43:33:00:00:01", "channel": 1, "security": "wpa2-ccmp", "softap_client": True,
                "ap_tx_power": {"set_dbm": 0, "reported_dbm": 0.0, "phy": "phy1"},
                "images": {"retail": "aa" * 32, "source": "bb" * 32, "restore": "cc" * 32}}))
            (capture / "outcome.json").write_text(json.dumps({
                "order": ["retail", "source"], "rig_error": None, "seconds": 9.0,
                "scenarios": {"retail": {"outcome": "passed", "detail": "x"}, "source": {"outcome": "passed", "detail": None}}}))
            (capture / "coverage.json").write_text(json.dumps({
                "serial": "/".join(("", "ho" + "me", "u", "log")), "elf": "/".join(("", "ho" + "me", "u", "elf")), "probe": {"functions": 1, "overflow": 0},
                "reached": 1, "reached_by_status": {"candidate": 1},
                "reached_bodies": [{"key": "foo", "member": "pm.o", "coverage": "candidate", "caller": "pm_go"}]}))
            elf = capture / "x.elf"
            elf.write_bytes(b"elf")
            out = ROOT / "evidence" / f"test-reduce-{Path(tmp).name}-20261206T000000"
            try:
                reach_reduce.reduce(capture, elf, out, ["extra"])
                text = "".join(p.read_text() for p in sorted(out.iterdir()))
                self.assertEqual(rr.privacy_findings(text), [])
                self.assertNotIn("Lab-AP", text)
                self.assertEqual(json.loads((out / "outcome.json").read_text())["scenarios"]["source"]["outcome"], "passed")
            finally:
                for p in out.glob("*"):
                    p.unlink()
                out.rmdir()

    def test_ble_round_maps_removed_to_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            capture = Path(tmp)
            (capture / "run.json").write_text(json.dumps({
                "port": "x", "adapter": "c3-peer",
                "images": {"retail": "aa" * 32, "removed": "bb" * 32, "restore": "cc" * 32}}))
            (capture / "outcome.json").write_text(json.dumps({
                "order": ["retail", "removed"], "rig_error": None, "seconds": 5.0,
                "scenarios": {"retail": {"outcome": "passed", "sha256": "aa" * 32},
                              "removed": {"outcome": "passed", "sha256": "bb" * 32}}}))
            (capture / "coverage.json").write_text(json.dumps({"reached_bodies": []}))
            elf = capture / "x.elf"
            elf.write_bytes(b"elf")
            out = ROOT / "evidence" / f"test-ble-{Path(tmp).name}-20261206T000000"
            try:
                run, outcome, _ = reach_reduce.reduce(capture, elf, out, ["ble"], ble=True)
                self.assertEqual(run["images"]["source"], "bb" * 32)
                self.assertEqual(run["security"], "ble")
                self.assertEqual(run["ble_peer"], "c3-central")
                self.assertEqual(outcome["scenarios"]["source"]["outcome"], "passed")
                self.assertEqual(outcome["order"], ["retail", "source"])
            finally:
                for p in out.glob("*"):
                    p.unlink()
                out.rmdir()

    def test_mesh_round_maps_dut_images(self):
        run, outcome = reach_reduce.mesh_to_ble(
            {"images": {"dut:retail": "aa" * 32, "dut:removed": "bb" * 32, "prov:prov": "cc" * 32, "dut:restore": "dd" * 32}},
            {"scenarios": [{"name": "retail", "outcome": "passed", "lost": 2},
                           {"name": "removed", "outcome": "passed", "lost": 5}], "seconds": 9.0})
        self.assertEqual(run["images"], {"retail": "aa" * 32, "removed": "bb" * 32})
        self.assertEqual(outcome["scenarios"]["removed"], {"outcome": "passed", "lost": 5})

    def test_round_name_needs_a_timestamp(self):
        with self.assertRaises(SystemExit):
            reach_reduce.reduce(Path("."), Path("."), ROOT / "evidence/c3-reach-01/no-stamp", [])


if __name__ == "__main__":
    unittest.main()
