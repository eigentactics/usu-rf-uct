# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""reach_receipts.py: "whole" needs a reach receipt (board evidence of a real caller reaching the C).

The repository ledger must satisfy the invariant; the unit cases show that each realistic way of
breaking it (a link-only "whole", a receipt for another body, a receipt carrying private data, an
unresolved caller) is caught.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import copy
import json
import sys
import tempfile
import contextlib
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import ledger_sync
    import reach_receipts as rr
finally:
    sys.path.pop(0)

ENTRY = {"member": "ieee80211_scan.o", "section": ".text.foo", "offset": 0, "source": "targets/esp32c3/baseline/main/foo.c",
         "coverage": "whole", "contract": "", "evidence": "evidence/x/link-audit.json"}


def observation(**over):
    obs = {"method": "coverage", "image_sha256": "ab" * 32, "caller": "scan_parse_beacon", "site": None,
           "workload": "candidates-01/p1-20261129T205903-d10b15/02.1", "result": "pass", "date": "2026-11-29",
           "evidence": "evidence/ev.json"}
    obs.update(over)
    return obs


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tools/reach-receipts").mkdir(parents=True)
        (self.root / "evidence").mkdir(parents=True)
        (self.root / "evidence/ev.json").write_text("{}")
        self.ledger = {"entries": {"foo": dict(ENTRY, reach_receipt="tools/reach-receipts/foo.json")}}
        self.write(rr.make_receipt("foo", ENTRY, [observation()]))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, receipt, name="foo.json"):
        (self.root / "tools/reach-receipts" / name).write_text(json.dumps(receipt))

    def problems(self):
        return [p for _, p in rr.check(self.ledger, self.root)]


class Invariant(Fixture):
    def test_valid_receipt_passes(self):
        self.assertEqual(self.problems(), [])

    def test_tail_via_is_the_only_optional_key(self):
        self.write(rr.make_receipt("foo", ENTRY, [observation(method="trace", how="tail via bt_bb_v2_rx_set")]))
        self.assertEqual(self.problems(), [])
        for bad in (observation(method="coverage", how="tail via g"), observation(method="trace", how="jal"),
                    observation(method="trace", extra=1)):
            self.write(rr.make_receipt("foo", ENTRY, [bad]))
            self.assertTrue(self.problems(), bad)

    def test_link_only_whole_is_rejected(self):
        del self.ledger["entries"]["foo"]["reach_receipt"]
        self.assertIn("whole without reach_receipt", self.problems())

    def test_missing_receipt_file(self):
        (self.root / "tools/reach-receipts/foo.json").unlink()
        self.assertTrue(any("missing" in p for p in self.problems()))

    def test_receipt_for_another_body(self):
        other = dict(ENTRY, member="ieee80211_ioctl.o")
        self.write(rr.make_receipt("foo", other, [observation()]))
        self.assertTrue(any("body identity" in p for p in self.problems()))
        self.write(rr.make_receipt("bar", ENTRY, [observation()]))
        self.assertTrue(any("ledger_key" in p for p in self.problems()))

    def test_empty_or_incomplete_observations(self):
        self.write(rr.make_receipt("foo", ENTRY, []))
        self.assertIn("foo.json: no observation", " ".join(self.problems()))
        for bad in ({"image_sha256": "1234"}, {"date": "yesterday"}, {"caller": ""},
                    {"caller": "0x3fc80000"},  # unresolved non-ROM address: not a caller
                    {"evidence": "evidence/gone.json"}, {"method": "static-reference"}):
            self.write(rr.make_receipt("foo", ENTRY, [observation(**bad)]))
            self.assertTrue(self.problems(), bad)

    def test_without_evidence_checks_the_evidence_path_by_form_only(self):
        # the public tree ships receipts and ledger but not evidence/
        self.write(rr.make_receipt("foo", ENTRY, [observation(evidence="evidence/gone.json")]))
        self.assertTrue(self.problems())
        self.assertEqual([p for _, p in rr.check(self.ledger, self.root, evidence_files=False)], [])
        self.write(rr.make_receipt("foo", ENTRY, [observation(evidence="local/run.json")]))
        self.assertTrue([p for _, p in rr.check(self.ledger, self.root, evidence_files=False)])

    def test_whole_entry_whose_notes_say_reach_not_shown_fails(self):
        for note in ("x: linked; board reach not shown.", "reach not shown", "Board reach was not shown on hardware."):
            self.ledger["entries"]["foo"]["notes"] = note
            self.assertTrue(any("notes still say reach was not shown" in p for p in self.problems()), note)
        self.ledger["entries"]["foo"]["coverage"] = "candidate"
        del self.ledger["entries"]["foo"]["reach_receipt"]
        self.assertFalse(any("notes still say" in p for p in self.problems()))   # true of a candidate

    def test_notes_are_date_qualified_and_name_the_observation(self):
        self.ledger["entries"]["foo"]["notes"] = "candidates-04: linked; board reach not shown."
        self.assertEqual(rr.reconcile_notes(self.ledger, self.root), ["foo"])
        notes = self.ledger["entries"]["foo"]["notes"]
        self.assertIn("board reach was not yet shown as of candidates-04", notes)
        self.assertIn("was attributed to this entry; whole with reach receipt tools/reach-receipts/foo.json", notes)
        self.assertEqual(self.problems(), [])
        self.assertEqual(rr.reconcile_notes(self.ledger, self.root), [])        # idempotent

    def test_rom_caller_address_is_accepted(self):
        self.write(rr.make_receipt("foo", ENTRY, [observation(caller="0x400458fc")]))
        self.assertEqual(self.problems(), [])

    def test_private_data_is_rejected(self):
        for leak in ("02:43:33:50:52:01", "10.0.1.20", "/srv/x.log", "/dev/serial/by-id/<your-board>",
                     "local/cumulative-check/removed/c3_diagnostic.elf", "$RIG_HOST_2", "ssid C3-Test"):
            self.write(rr.make_receipt("foo", ENTRY, [observation(workload=leak)]))
            self.assertTrue(any(p.startswith("foo.json: privacy") or "privacy" in p for p in self.problems()), leak)

    def test_receipt_on_a_candidate_and_orphans(self):
        self.ledger["entries"]["foo"]["coverage"] = "candidate"
        self.assertTrue(any("names a reach_receipt" in p for p in self.problems()))
        # unverified with prior whole keeps its receipt for the restore
        self.ledger["entries"]["foo"].update(coverage="unverified", prior_coverage="whole")
        self.assertEqual(self.problems(), [])
        del self.ledger["entries"]["foo"]["reach_receipt"]
        self.assertIn("receipt not referenced by any whole entry", self.problems())


class JtagRuns(unittest.TestCase):
    """jtag_reach.py reports (coordinator ruling 2026-12-18): only armed runs give receipts."""
    RUNS = {"r1": ("ab" * 32, "fixture/r1", "pass")}

    def report(self, armed):
        run = {"elf": "x.elf", "log": "gdb.log", "reached": 1}
        if armed is not None:
            run["armed"] = armed
        return {"method": "jtag-hardware-breakpoints", "runs": {"r1": run},
                "reached": {"rom_x": {"caller_r1": "caller_fn"}}, "unreached": []}

    def test_armed_run_counts_as_jtag(self):
        self.assertEqual(rr.override_runs(self.report(True), self.RUNS), ("jtag", self.RUNS))

    def test_run_without_the_armed_line_gives_no_receipt(self):
        for armed in (False, None):
            self.assertEqual(rr.override_runs(self.report(armed), self.RUNS), ("jtag", {}))

    def test_coverage_reports_are_unchanged(self):
        self.assertEqual(rr.override_runs({"reached": {}}, self.RUNS), ("override", self.RUNS))

    def test_jtag_is_a_receipt_method(self):
        self.assertIn("jtag", rr.METHODS)

    def test_renamed_static_maps_to_its_member_key_only_from_its_own_source(self):
        key = "offchan_in_progress@lmac.o"
        keys = {("offchan_in_progress", "wifi"): "offchan_in_progress", (key, "wifi"): key}
        own = {key: {"source": "targets/esp32c3/baseline/main/rate_helpers/lmac_offchan_in_progress.c"}}
        self.assertEqual(rr.jtag_key("lmac_offchan_in_progress", keys, own), key)
        self.assertEqual(rr.jtag_key("offchan_in_progress", keys, own), "offchan_in_progress")
        other = {key: {"source": "targets/esp32c3/baseline/main/rate_helpers/offchan_in_progress.c"}}
        self.assertIsNone(rr.jtag_key("lmac_offchan_in_progress", keys, other))
        self.assertIsNone(rr.jtag_key("lmac_offchan_in_progress", keys, {}))
        self.assertIsNone(rr.jtag_key("not_a_body", keys, own))


class Classification(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(rr.classify_entry(ENTRY, [observation()])[0], "a")
        linked = dict(ENTRY, notes="the paired ESP32-C3 board run (capture-X) linked this C (reach not shown).")
        self.assertEqual(rr.classify_entry(linked, [])[:2], ("b", "linked-reach-unshown"))
        self.assertEqual(rr.classify_entry(dict(ENTRY, notes="board reach not shown."), [])[:2],
                         ("b", "linked-reach-unshown"))
        self.assertEqual(rr.classify_entry(dict(ENTRY, runs_from="rom"), [])[:2], ("b", "rom-bound"))
        self.assertEqual(rr.classify_entry(dict(ENTRY, runs_from="stub"), [])[:2], ("b", "stub-bound"))
        self.assertEqual(rr.classify_entry(dict(ENTRY, notes="... ran an image that does not link this body"), [])[:2],
                         ("b", "not-linked-reach-unshown"))
        # prose that sounds like reach is not evidence: no observation, fail closed
        self.assertEqual(rr.classify_entry(dict(ENTRY, notes="paired ESP32-C3 board verified"), [])[:2],
                         ("c", "reach-unclear"))

    def test_apply_demotes_without_touching_evidence(self):
        ledger = {"entries": {"foo": dict(ENTRY), "bar": dict(ENTRY, section=".text.bar")}}
        found = {"foo": [observation()]}
        rows = rr.classify(ledger, found)
        with tempfile.TemporaryDirectory() as tmp:
            before = copy.deepcopy(ledger)
            counts = rr.apply(ledger, rows, found, receipts=tmp, today="2026-12-05")
            self.assertEqual(counts["receipts"], 1)
            self.assertTrue((Path(tmp) / "foo.json").is_file())
        bar = ledger["entries"]["bar"]
        self.assertEqual((bar["coverage"], bar["candidate_class"]), ("candidate", "reach-unclear"))
        self.assertTrue(bar["demoted"].startswith("2026-12-05 ledger-reach-01: whole -> candidate"))
        for key in ("foo", "bar"):
            for field, value in before["entries"][key].items():
                if field != "coverage":
                    self.assertEqual(ledger["entries"][key][field], value, (key, field))


class StaticCopyAttribution(unittest.TestCase):
    """Coordinator ruling 2026-12-21 (n80-triage P2): an ambiguous row credits only a listed
    (key, caller) pair whose caller sits in the key's own member; everything else fails closed."""
    ENTRIES = {
        "ieee80211_is_action_category_robust": {"member": "ieee80211_hostap.o"},
        "ieee80211_is_action_category_robust@ieee80211_sta.o": {"member": "ieee80211_sta.o"},
        "sta_recv_mgmt": {"member": "ieee80211_sta.o"},
        "hostap_recv_mgmt": {"member": "ieee80211_hostap.o"},
    }

    def row(self, key, caller, other):
        return {"key": key, "member": self.ENTRIES[key]["member"], "caller": caller, "shared_with": [other]}

    def test_listed_pair_in_own_member_is_credited(self):
        sta, ap = "ieee80211_is_action_category_robust@ieee80211_sta.o", "ieee80211_is_action_category_robust"
        self.assertEqual(rr.static_copy_key(self.ENTRIES, self.row(sta, "sta_recv_mgmt", ap)), sta)
        self.assertEqual(rr.static_copy_key(self.ENTRIES, self.row(ap, "hostap_recv_mgmt", sta)), ap)

    def test_other_member_or_unlisted_caller_fails_closed(self):
        sta, ap = "ieee80211_is_action_category_robust@ieee80211_sta.o", "ieee80211_is_action_category_robust"
        self.assertIsNone(rr.static_copy_key(self.ENTRIES, self.row(ap, "sta_recv_mgmt", sta)))
        self.assertIsNone(rr.static_copy_key(self.ENTRIES, self.row(sta, "hostap_recv_mgmt", ap)))
        self.assertIsNone(rr.static_copy_key(self.ENTRIES, self.row(sta, "unlisted_caller", ap)))


class StaticHelperAttribution(unittest.TestCase):
    """Coordinator ruling 2026-12-22 (n80 QUEUE-2 P5): the static helper recv_action stands for
    hostap_recv_mgmt only while a reference scan shows it is defined once in that body's source and
    referenced only inside the body's definition. Every broken variant fails closed."""
    SRC = "targets/esp32c3/baseline/main/rate_helpers/hostap_recv_mgmt.c"
    GOOD = ("static void recv_action(int a);\n"
            "/* recv_action in a comment does not count */\n"
            "static void recv_action(int a)\n{\n    if (a) { a++; }\n}\n\n"
            "void hostap_recv_mgmt(int a)\n{\n    if (a) {\n        recv_action(a);\n    }\n}\n")
    AP = "ieee80211_is_action_category_robust"
    STA = "ieee80211_is_action_category_robust@ieee80211_sta.o"

    def entries(self):
        e = copy.deepcopy(StaticCopyAttribution.ENTRIES)
        e["hostap_recv_mgmt"]["source"] = self.SRC
        return e

    def check(self, text, other=None):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / self.SRC
            src.parent.mkdir(parents=True)
            src.write_text(text)
            if other:
                (src.parent / "other.c").write_text(other)
            e = self.entries()
            row = {"key": self.AP, "member": "ieee80211_hostap.o", "caller": "recv_action", "shared_with": [self.STA]}
            sta_row = {"key": self.STA, "member": "ieee80211_sta.o", "caller": "recv_action", "shared_with": [self.AP]}
            self.assertIsNone(rr.static_copy_key(e, sta_row, tmp))  # never the other member's copy
            return rr.helper_body(e, "recv_action", tmp), rr.static_copy_key(e, row, tmp)

    def test_helper_inside_body_is_credited(self):
        self.assertEqual(self.check(self.GOOD), ("hostap_recv_mgmt", self.AP))

    def test_reference_outside_body_fails_closed(self):
        self.assertEqual(self.check(self.GOOD + "void other(void) { recv_action(1); }\n"), (None, None))

    def test_reference_in_another_file_fails_closed(self):
        self.assertEqual(self.check(self.GOOD, "void x(void) { recv_action(1); }\n"), (None, None))
        self.assertEqual(self.check(self.GOOD, "static void recv_action(int a) { }\n"), (None, None))

    def test_not_static_or_two_definitions_fails_closed(self):
        self.assertEqual(self.check(self.GOOD.replace("static void recv_action(int a)\n{", "void recv_action(int a)\n{")),
                         (None, None))
        self.assertEqual(self.check(self.GOOD + "static void recv_action(int a)\n{\n}\n"), (None, None))

    def test_never_called_fails_closed(self):
        self.assertEqual(self.check(self.GOOD.replace("        recv_action(a);\n", "")), (None, None))

    def test_real_tree_passes_the_scan(self):
        import json as _json
        entries = _json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
        self.assertEqual(rr.helper_body(entries, "recv_action"), "hostap_recv_mgmt")


class DryRun(Fixture):
    """--dry-run writes nothing: ledger, receipts and the classification file are byte-identical
    afterwards (2026-12-19: apply ignored --dry-run and rewrote a working tree's ledger)."""

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}

    def run_main(self, argv):
        ledger_path = self.root / "ledger/esp32c3.json"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        if not ledger_path.exists():
            # foo stays whole with its receipt; bar has no observation (demoted); old.json is stale
            ledger = {"entries": {"foo": dict(ENTRY, reach_receipt="tools/reach-receipts/foo.json",
                                              notes="board reach not shown"),
                                  "bar": dict(ENTRY, section=".text.bar", notes="reach not shown")}}
            ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
            self.write(rr.make_receipt("foo", ENTRY, [observation()]), "old.json")
        saved = (rr.LEDGER, rr.RECEIPTS, rr.CLASSIFICATION, rr.collect, rr.ROOT)
        rr.LEDGER, rr.RECEIPTS, rr.ROOT = ledger_path, self.root / "tools/reach-receipts", self.root
        rr.CLASSIFICATION = self.root / "evidence/ledger-reach-01/classification.json"
        rr.collect = lambda entries, *a, **k: {"foo": [observation()]}
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(rr.main(argv), 0)
        finally:
            rr.LEDGER, rr.RECEIPTS, rr.CLASSIFICATION, rr.collect, rr.ROOT = saved
        return out.getvalue()

    def test_apply_dry_run_writes_nothing(self):
        self.run_main(["classify"])  # creates the fixture ledger
        before = self.snapshot()
        out = self.run_main(["apply", "--dry-run"])
        self.assertEqual(self.snapshot(), before)
        self.assertIn("dry run", out)
        self.assertIn("'demoted reach-unclear': 1", out)
        self.assertIn("'stale receipts removed': 1", out)

    def test_notes_dry_run_writes_nothing(self):
        self.run_main(["classify"])
        before = self.snapshot()
        out = self.run_main(["notes", "--dry-run"])
        self.assertEqual(self.snapshot(), before)
        self.assertIn("(dry run): 1", out)
        self.run_main(["notes"])  # control: without --dry-run the stale note is rewritten
        self.assertNotEqual(self.snapshot(), before)

    def test_apply_without_dry_run_does_write(self):
        # control: the same call without --dry-run changes the tree
        self.run_main(["classify"])
        before = self.snapshot()
        self.run_main(["apply"])
        after = self.snapshot()
        self.assertNotEqual(after, before)
        self.assertNotIn("tools/reach-receipts/old.json", after)
        self.assertIn("evidence/ledger-reach-01/classification.json", after)


class LedgerSync(unittest.TestCase):
    def test_oracle_pass_does_not_restore_whole_without_receipt(self):
        ledger = {"entries": {"a": dict(ENTRY, coverage="unverified", prior_coverage="whole", unverified_reason="x"),
                              "b": dict(ENTRY, coverage="unverified", prior_coverage="whole", unverified_reason="x",
                                        reach_receipt="tools/reach-receipts/b.json")}}
        ledger_sync.sync(ledger, {"a": ("passed", None, None), "b": ("passed", None, None)})
        self.assertEqual(ledger["entries"]["a"]["coverage"], "candidate")
        self.assertEqual(ledger["entries"]["a"]["candidate_class"], "reach-unclear")
        self.assertEqual(ledger["entries"]["b"]["coverage"], "whole")


class RepositoryLedger(unittest.TestCase):
    def test_every_whole_entry_has_a_valid_reach_receipt(self):
        ledger = json.loads(rr.LEDGER.read_text())
        self.assertEqual(rr.check(ledger), [])
        self.assertTrue(any(e["coverage"] == "whole" for e in ledger["entries"].values()))

    def test_every_whole_entry_has_a_valid_reach_receipt_without_evidence(self):
        # what tools/check.sh runs in the public tree (reach_receipts.py check --without-evidence)
        self.assertEqual(rr.main(["check", "--without-evidence"]), 0)

    def test_receipts_match_the_committed_evidence(self):
        """Each receipt's observations are still found by collect() over the committed fixtures."""
        ledger = json.loads(rr.LEDGER.read_text())
        found = rr.collect(ledger["entries"])
        for key, entry in ledger["entries"].items():
            if entry["coverage"] != "whole":
                continue
            receipt = json.loads((ROOT / entry["reach_receipt"]).read_text())
            live = {json.dumps(o, sort_keys=True) for o in found.get(key, ())}
            for obs in receipt["observations"]:
                self.assertIn(json.dumps(obs, sort_keys=True), live, key)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
