# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""claims_audit.py: board claims match the rebuilt capture images; wording never gets stronger."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ca = runpy.run_path(str(HERE / "claims_audit.py"), run_name="test_claims_audit")

CAPTURE = {"reproducible": True, "capture": "capture-T", "from_c": ["foo.c.obj", "lmac_bar.c.obj"],
           "reached": ["foo.c.obj"]}
FOO = {"source": "targets/esp32c3/baseline/main/rate_helpers/foo.c", "section": ".text.foo"}


class Verdict(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(ca["verdict"](FOO, "foo", CAPTURE), "kept")
        self.assertEqual(ca["verdict"](FOO, "foo", {**CAPTURE, "reached": []}), "linked")
        self.assertEqual(ca["verdict"](FOO, "foo", {**CAPTURE, "from_c": []}), "not-linked")
        self.assertEqual(ca["verdict"](FOO, "foo", {**CAPTURE, "reproducible": False}), "unverifiable")
        self.assertEqual(ca["verdict"](FOO, "foo", None), "unverifiable")

    def test_second_copy_is_judged_by_its_own_object(self):
        # bar@lmac.o: retail section .text.bar, our C renamed lmac_bar() in lmac_bar.c. The capture
        # reached bar.c.obj (the first copy); the second copy is linked, not reached.
        second = {"source": "targets/esp32c3/baseline/main/rate_helpers/lmac_bar.c", "section": ".text.bar"}
        capture = {**CAPTURE, "from_c": ["bar.c.obj", "lmac_bar.c.obj"], "reached": ["bar.c.obj"]}
        self.assertEqual(ca["verdict"](second, "bar@lmac.o", capture), "linked")


class Rewrite(unittest.TestCase):
    CASES = [
        ("Wave 52 X; RV32 differential oracle + paired ESP32-C3 board verified (capture-AB1).",
         "Wave 52 X; RV32 differential oracle; the paired ESP32-C3 board run (capture-AB1) linked this C "
         "(reach not shown)."),
        ("Wave 59 (...); RV32 differential pass + paired ESP32-C3 board run (capture-Q).",
         "Wave 59 (...); RV32 differential pass; the paired ESP32-C3 board run (capture-Q) linked this C "
         "(reach not shown)."),
        ("Wave 43 (libphy.a Batch 1): RV32 differential oracle verified and paired ESP32-C3 board verified.",
         "Wave 43 (libphy.a Batch 1): RV32 differential oracle verified; the paired ESP32-C3 board run of wave43 "
         "linked this C (reach not shown)."),
        ("RV32-verified and board-verified replacement for f in libpp.a(trc.o) (Wave 38).",
         "RV32-verified replacement for f in libpp.a(trc.o) (Wave 38); the paired ESP32-C3 board run of wave43 "
         "linked this C (reach not shown)."),
        ("Wave 41 (libpp.a/pp.o, 112 functions, 110/112 first-pass + 2/112 v2 RV32, first-try ESP32-C3 board pass)",
         "Wave 41 (libpp.a/pp.o, 112 functions, 110/112 first-pass + 2/112 v2 RV32; the paired ESP32-C3 board run "
         "of wave43 linked this C (reach not shown))"),
    ]

    def test_each_phrasing(self):
        for old, want in self.CASES:
            new, found = ca["rewrite"](old, "linked", " of wave43")
            self.assertEqual((new, found), (want, 1), old)

    def test_rewording_is_idempotent_and_follows_the_evidence(self):
        old = self.CASES[0][0]
        once, _ = ca["rewrite"](old, "not-linked", " of wave52")
        self.assertIn("(capture-AB1) ran an image that does not link this body", once)
        twice, found = ca["rewrite"](once, "not-linked", " of wave52")
        self.assertEqual((twice, found), (once, 1))
        # The evidence changes (say a later rebuild links it): the wording follows, never further.
        again, _ = ca["rewrite"](once, "linked", " of wave52")
        self.assertIn("(capture-AB1) linked this C (reach not shown)", again)
        self.assertNotIn("board verified", again)

    def test_rom_run_wording_is_left_alone(self):
        text = "RV32 differential pass; the paired C3 board run (capture-X) ran the mask-ROM copy, not this C"
        self.assertEqual(ca["rewrite"](text, "linked", "")[1], 0)


class Fixture(unittest.TestCase):
    AUDIT = {"functions": {"foo": {"member": "m.o", "source_object": "esp-idf/main/libmain.a(foo.c.obj)",
                                   "source_address": "0x42000010", "retail_callers": [], "source_callers": ["c"],
                                   "observed_caller": "c"}}}
    COLLECTED = {"symbols": {"foo": "0x42000010"}, "from_c": {"foo": ["0x42000010", 4, "foo.c.obj"]},
                 "bin_size": 100}

    def test_rebuilt_link_audit_must_match_every_static_field(self):
        rebuilt = {"functions": {"foo": {k: v for k, v in self.AUDIT["functions"]["foo"].items()
                                         if k != "observed_caller"}}}
        row = ca["capture_record"]("wave1", "c0ffee", self.AUDIT, self.COLLECTED, ["foo.c.obj"], rebuilt)
        self.assertTrue(row["reproducible"])
        self.assertEqual((row["from_c"], row["reached"]), (["foo.c.obj"], ["foo.c.obj"]))
        moved = json.loads(json.dumps(rebuilt))
        moved["functions"]["foo"]["source_address"] = "0x42000020"
        self.assertFalse(ca["capture_record"]("wave1", "c0ffee", self.AUDIT, self.COLLECTED, ["foo.c.obj"],
                                              moved)["reproducible"])

    def test_bin_size_only_capture(self):
        row = ca["capture_record"]("wave60", "c0ffee", {"bin_size": 100}, self.COLLECTED, ["foo.c.obj"])
        self.assertTrue(row["reproducible"])
        row = ca["capture_record"]("wave60", "c0ffee", {"bin_size": 101}, self.COLLECTED, ["foo.c.obj"])
        self.assertFalse(row["reproducible"])

    def test_map_sections_reads_split_and_single_lines(self):
        text = ("Discarded input sections\n .text.gone\n                0x00000000        0x4 libmain.a(gone.c.obj)\n"
                "Linker script and memory map\n"
                " .text.long_name_that_wraps\n                0x42000010       0x1c esp-idf/main/libmain.a(x.c.obj)\n"
                " .text.f         0x42000040        0x8 esp-idf/main/libmain.a(f.c.obj)\n")
        self.assertEqual([s[0] for s in ca["map_sections"](text)], [".text.long_name_that_wraps", ".text.f"])


class CoverageFollowsTheVerdict(unittest.TestCase):
    """The audit used to reword the prose and leave coverage "whole" (ledger-reach-01)."""
    LINKED = "X; RV32 differential oracle + paired ESP32-C3 board verified (capture-T)."

    def ledger(self, **entry):
        return {"entries": {"foo": {"member": "m.o", "section": ".text.foo", "offset": 0, "coverage": "whole",
                                    "source": "targets/esp32c3/baseline/main/rate_helpers/foo.c", "contract": "",
                                    "evidence": "evidence/gemini-trial-01-wave52-board/link-audit.json",
                                    "notes": self.LINKED, **entry}}}

    def run_check(self, ledger, capture, apply=False):
        return ca["check"](ledger, {"wave52": capture}, set(), apply=apply)[0]

    def test_linked_only_whole_is_demoted(self):
        for capture, klass in (({**CAPTURE, "reached": []}, "linked-reach-unshown"),
                               ({**CAPTURE, "from_c": []}, "not-linked-reach-unshown"),
                               ({**CAPTURE, "reproducible": False}, "reach-unclear")):
            ledger = self.ledger()
            self.assertEqual([f["class"] for f in self.run_check(ledger, capture)["coverage"]], [klass])
            self.assertEqual(ledger["entries"]["foo"]["coverage"], "whole")  # check alone changes nothing
            self.run_check(ledger, capture, apply=True)
            entry = ledger["entries"]["foo"]
            self.assertEqual((entry["coverage"], entry["candidate_class"]), ("candidate", klass))
            self.assertTrue(entry["demoted"] and entry["candidate_reason"] and entry["candidate_evidence"])
            self.assertEqual(entry["evidence"], "evidence/gemini-trial-01-wave52-board/link-audit.json")
            self.assertEqual(self.run_check(ledger, capture)["coverage"], [])  # idempotent

    def test_reach_receipt_or_kept_verdict_stays_whole(self):
        ledger = self.ledger(reach_receipt="tools/reach-receipts/foo.json")
        self.assertEqual(self.run_check(ledger, {**CAPTURE, "reached": []})["coverage"], [])
        # mutation: the same entry without its receipt is caught
        del ledger["entries"]["foo"]["reach_receipt"]
        self.assertEqual(len(self.run_check(ledger, {**CAPTURE, "reached": []})["coverage"]), 1)

    def test_rom_run_body_without_receipt_is_demoted(self):
        ledger = self.ledger(runs_from="rom", notes="ran the mask-ROM copy, not this C")
        self.assertEqual([f["class"] for f in self.run_check(ledger, CAPTURE)["coverage"]], ["rom-bound"])


class RepositoryLedger(unittest.TestCase):
    def test_claims_match_the_committed_evidence(self):
        ledger = json.loads(ca["LEDGER"].read_text())
        captures = json.loads(ca["CAPTURES"].read_text())["waves"]
        findings, _ = ca["check"](ledger, captures, ca["rom_only_names"]())
        self.assertEqual([f["key"] for f in findings["board"] if f["old"] != f["new"]], [])
        self.assertEqual([f["key"] for f in findings["rom-only"] if f["old"] != f["new"]], [])
        self.assertEqual(findings["links"], [])
        self.assertEqual([f["key"] for f in findings["coverage"]], [])


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
