#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Caller attribution for entry-traced Rust libnet80211 images, and promotion of its result."""

import json
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
AUDIT = runpy.run_path(str(ROOT / "tools/audit_c3_net80211_reach.py"), run_name="test_reach_audit")
PROMOTE = runpy.run_path(str(ROOT / "targets/esp32c3/rust/promote_reach.py"), run_name="test_promote_reach")

# A synthetic objdump-shaped fixture (no vendor code), assembled at run time.
def _insn(pc, encoding, text):
    return f"{pc:08x}:\t{encoding:<20}\t{text}"


DISASSEMBLY = "\n".join([
    "42000000 <caller_a>:",
    _insn(0x42000000, "2021", "jal\t42000010 <port_x>"),
    _insn(0x42000002, "3f00006f", "j\t42000100 <helper_b>"),
    _insn(0x42000006, "9782", "jalr\ta5"),
    _insn(0x42000008, "00000097", "auipc\tra,0x0"),
    _insn(0x4200000c, "024080e7", "jalr\t36(ra) # 42000030 <helper_b>"),
    _insn(0x42000020, "2005", "jal\t42000040 <dispatch>"),
    _insn(0x42000022, "2009", "jal\t42000050 <two_ways>"),
    "",
    "42000010 <port_x>:",
    _insn(0x42000010, "8082", "ret"),
    "",
    "42000030 <helper_b>:",
    _insn(0x42000030, "fe1ff06f", "j\t42000010 <port_x>"),
    "",
    "42000040 <dispatch>:",
    _insn(0x42000040, "8782", "jr\ta5"),
    _insn(0x42000042, "8082", "ret"),
    "",
    "42000050 <two_ways>:",
    _insn(0x42000050, "8782", "jr\ta5"),
    _insn(0x42000052, "8702", "jr\ta4"),
])
PORT = 0x42000010


class ReachAttributionTest(unittest.TestCase):
    def setUp(self):
        self.tables = AUDIT["parse_disassembly"](DISASSEMBLY)

    def attribute(self, ret, address=PORT):
        return AUDIT["attribute"](address, ret, *self.tables)

    def test_direct_call(self):
        self.assertEqual(self.attribute(0x42000002), {"observed_caller": "caller_a", "call_address": "0x42000000"})

    def test_tail_transfer_names_the_tail_caller(self):
        found = self.attribute(0x42000010)
        self.assertEqual(found["observed_caller"], "helper_b")
        self.assertEqual(found["call_address"], "0x42000030")
        self.assertEqual(found["observed_upstream_caller"], "caller_a")

    def test_indirect_call(self):
        self.assertEqual(self.attribute(0x42000008),
                         {"observed_caller": "caller_a", "call_address": "0x42000006", "indirect": True})

    def test_single_register_tail_dispatch(self):
        found = self.attribute(0x42000022)
        self.assertEqual((found["observed_caller"], found["call_address"], found["indirect"]),
                         ("dispatch", "0x42000040", True))

    def test_ambiguous_or_unknown_sites_are_not_guessed(self):
        self.assertIsNone(self.attribute(0x40001234))
        self.assertIsNone(self.attribute(0x42000024))  # two register tails in the callee
        # helper_b was called at this site but tail-transfers to port_x, not to this address.
        self.assertIsNone(self.attribute(0x42000010, address=0x42000090))

    def test_coverage_dump_must_be_complete(self):
        lines = ["COVER fn=0x42000010 caller=0x42000002", "COVER done functions=1 overflow=0"]
        self.assertEqual(AUDIT["parse_serial"](lines), {0x42000010: 0x42000002})
        for broken in (lines[:1], [lines[0], "COVER done functions=1 overflow=3"],
                       [lines[0], lines[0], "COVER done functions=2 overflow=0"],
                       [lines[0], "COVER done functions=2 overflow=0"]):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                AUDIT["parse_serial"](broken)


class PromoteReachTest(unittest.TestCase):
    def fixture(self, root, outcome="pass", object_sha256="a" * 64):
        ledger = {"entries": {name: {
            "archive": "libnet80211.a", "archive_sha256": "c" * 64, "member": "m.o",
            "section": ".text." + name, "offset": 0, "object_sha256": "a" * 64,
            "coverage": "candidate", "candidate_class": "oracle-only-no-hardware-reach",
        } for name in ("port_x", "port_y")}}
        (root / "ledger/grades").mkdir(parents=True)
        (root / "ledger/esp32c3-rust.json").write_text(json.dumps(ledger, indent=2) + "\n")
        for name in ledger["entries"]:
            (root / f"ledger/grades/{name}.json").write_text(json.dumps({"coverage": "candidate"}))
        audit = {
            "schema": "c3-rust-link-audit/1", "workload": "c3-rust-21/w",
            "outcomes": {"retail": "pass", "source": outcome}, "application_sha256": "b" * 64,
            "functions": {
                "port_x": {"member": "m.o", "object_sha256": object_sha256, "observed_caller": "caller_a",
                           "call_address": "0x42000000"},
                "port_y": {"member": "m.o", "object_sha256": "a" * 64, "observed_caller": None},
            },
        }
        (root / "evidence/c3-rust-21").mkdir(parents=True)
        path = root / "evidence/c3-rust-21/link-audit.json"
        path.write_text(json.dumps(audit))
        return path

    def run_promote(self, root, path):
        return PROMOTE["promote"](path, "2026-12-06", ledger_path=root / "ledger/esp32c3-rust.json",
                                  receipts=root / "receipts", root=root, grades=root / "ledger/grades")

    def test_reached_port_becomes_whole_with_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            promoted, observed = self.run_promote(root, self.fixture(root))
            self.assertEqual((promoted, observed), (["port_x"], ["port_x"]))
            entries = json.loads((root / "ledger/esp32c3-rust.json").read_text())["entries"]
            self.assertEqual(entries["port_x"]["coverage"], "whole")
            self.assertNotIn("candidate_class", entries["port_x"])
            self.assertEqual(entries["port_y"]["coverage"], "candidate")
            grade = json.loads((root / "ledger/grades/port_x.json").read_text())
            self.assertEqual(grade["coverage"], "whole")
            receipt = json.loads((root / "receipts/port_x.json").read_text())
            self.assertEqual(receipt["observations"][0]["caller"], "caller_a")
            self.assertEqual(receipt["observations"][0]["evidence"], "evidence/c3-rust-21/link-audit.json")

    def test_reearned_receipt_drops_observations_of_an_older_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.fixture(root)
            # an earlier audit of a different object for port_x, then one of the same object
            for name, digest in (("old", "e" * 64), ("same", "a" * 64)):
                earlier = json.loads(path.read_text())
                earlier["functions"]["port_x"]["object_sha256"] = digest
                (root / f"evidence/c3-rust-{name}").mkdir(parents=True)
                (root / f"evidence/c3-rust-{name}/link-audit.json").write_text(json.dumps(earlier))
            (root / "receipts").mkdir()
            observation = {"method": "trace", "image_sha256": "b" * 64, "caller": "c", "site": "0x42000000",
                           "workload": "w", "result": "pass", "date": "2026-12-01"}
            (root / "receipts/port_x.json").write_text(json.dumps({"observations": [
                {**observation, "evidence": "evidence/c3-rust-old/link-audit.json"},
                {**observation, "evidence": "evidence/c3-rust-same/link-audit.json"}]}))
            self.run_promote(root, path)
            receipt = json.loads((root / "receipts/port_x.json").read_text())
            self.assertEqual([o["evidence"] for o in receipt["observations"]],
                             ["evidence/c3-rust-same/link-audit.json", "evidence/c3-rust-21/link-audit.json"])
            self.assertEqual(receipt["observations_total"], 2)

    def test_failed_run_or_changed_object_promotes_nothing(self):
        for kwargs in ({"outcome": "fail"}, {"object_sha256": "d" * 64}):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                with self.assertRaises(ValueError):
                    self.run_promote(root, self.fixture(root, **kwargs))
                entries = json.loads((root / "ledger/esp32c3-rust.json").read_text())["entries"]
                self.assertEqual(entries["port_x"]["coverage"], "candidate")


if __name__ == "__main__":
    unittest.main()
