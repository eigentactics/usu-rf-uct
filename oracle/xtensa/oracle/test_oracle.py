# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Unit tests for the S3 grading harness.

    python3 -B -m unittest discover -s oracle/xtensa/oracle

Tests that need the pinned archives or the Xtensa toolchain skip themselves where those are absent.
"""
import collections
import contextlib
import hashlib
import io
import json
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from oracle import (augment, build, c3trial, case_search, catalog, engines, equiv, insn, layout, ledger, machine, models,
                        mutants, objfile, packet, phy_prepare, ready, regrade, rom, survivors, sweep, validations, verify)
    from oracle import families as family_helpers
    from oracle.families import c3_mutants, coexist, phy_smoke
    from oracle.targets import HELD, TARGETS
finally:
    sys.path.remove(str(HERE.parent))        # leave sys.path as we found it

try:
    catalog.archive_blob("libcoexist.a")
    catalog.archive_blob("libphy.a")
    ARCHIVES = True
except (OSError, ValueError):
    ARCHIVES = False
TOOLS = ARCHIVES and layout.have_toolchain()
need_archives = unittest.skipUnless(ARCHIVES, "pinned ESP32-S3 archives not present")
need_tools = unittest.skipUnless(TOOLS, "Xtensa toolchain or pinned archives not present")


def code(*pieces):
    """Instruction bytes from objdump-style hex words (004136 -> 36 41 00)."""
    return b"".join(bytes.fromhex(piece)[::-1] for piece in pieces)


class ObjFile(unittest.TestCase):
    def test_ar_members_with_long_names(self):
        def member(name, data):
            head = f"{name:<16}{0:<12}{0:<6}{0:<6}{0:<8}{len(data):<10}`\n".encode()
            return head + data + (b"\n" if len(data) & 1 else b"")
        names = b"a_rather_long_member_name.o/\n"
        blob = b"!<arch>\n" + member("/", b"\0\0\0\0") + member("//", names) + member("short.o/", b"abc") + member("/0", b"defg")
        self.assertEqual(objfile.ar_members(blob), [("short.o", b"abc"), ("a_rather_long_member_name.o", b"defg")])
        with self.assertRaises(ValueError):
            objfile.ar_members(b"not an archive")

    @need_archives
    def test_member_symbols_relocations_and_properties(self):
        obj = catalog.members("libcoexist.a")["coexist_core.o"]
        section = obj.section(".text.coex_core_lock")
        self.assertTrue(section.executable)
        self.assertEqual({r.symbol.name for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}, {"coex_env", "g_coa_funcs_p"})
        ranges = obj.property_ranges()[section.index]
        self.assertIn((0, 8, ranges[1][2]), ranges)                     # the 8-byte literal pool ...
        self.assertTrue(ranges[1][2] & objfile.PROP_LITERAL)
        self.assertEqual(insn.code_ranges(ranges, section.size)[0][0], 8)   # ... and code from offset 8
        self.assertIn("g_coa_funcs_p", obj.undefined())


class Catalog(unittest.TestCase):
    def test_pins_are_the_prototype_inputs(self):
        self.assertEqual(len(catalog.PINNED_ARCHIVES), 9)
        self.assertEqual(catalog.PINNED_ARCHIVES["libcoexist.a"],
                         ("components/esp_coex/lib/esp32s3/libcoexist.a", "4e41ca6e20760f240bdb8e06a64def407c82947efdd48a3ff6b1881021421dc0"))
        text = catalog.PINS.read_text()
        for path, digest in catalog.PINNED_ARCHIVES.values():
            self.assertIn(f"{digest}  {path}", text)

    def test_catalog_identity(self):
        data = catalog.load()
        self.assertEqual(data["target"], "ESP32-S3 ESP-IDF v6.1.1")
        self.assertEqual((data["archives"]["libcoexist.a"]["bodies"], data["archives"]["libphy.a"]["bodies"]), (97, 289))
        keys = [(b["archive"], b["member"], b["section"], b["offset"]) for b in data["bodies"]]
        self.assertEqual(len(keys), len(set(keys)))
        body = catalog.find("coex_core_lock", "libcoexist.a")
        self.assertEqual((body["section"], body["offset"], body["named"]), (".text.coex_core_lock", 8, False))
        self.assertEqual(catalog.identity(body), ["4e41ca6e20760f240bdb8e06a64def407c82947efdd48a3ff6b1881021421dc0",
                                                  "coexist_core.o", ".text.coex_core_lock", 8])
        self.assertEqual(catalog.c_name("coex_core_unlock$isra$0"), "coex_core_unlock_isra_0")
        with self.assertRaises(KeyError):
            catalog.body("libcoexist.a", "coexist_core.o", ".text.coex_core_lock", 0)     # the literal pool is not a body

    def test_aliases_share_one_entry(self):
        shared = [b for b in catalog.load()["bodies"] if len(b["names"]) > 1]
        self.assertTrue(shared, "the pinned archives have aliased bodies")
        for body in shared[:20]:
            for name in body["names"]:
                self.assertIs(catalog.find(name, body["archive"], body["member"]), body)

    @need_archives
    def test_checked_in_catalog_matches_the_archives(self):
        self.assertEqual(catalog.dumps(catalog.build_catalog()), catalog.CATALOG.read_text())

    @need_archives
    def test_wrong_archive_digest_is_refused(self):
        saved = catalog.PINNED_ARCHIVES["libbtbb.a"]
        catalog.archive_blob.cache_clear()
        catalog.PINNED_ARCHIVES["libbtbb.a"] = (saved[0], "0" * 64)
        try:
            with self.assertRaises(ValueError):
                catalog.archive_blob("libbtbb.a")
        finally:
            catalog.PINNED_ARCHIVES["libbtbb.a"] = saved
            catalog.archive_blob.cache_clear()


class Ledger(unittest.TestCase):
    def row(self, **changes):
        body = catalog.find("coex_core_pti_get", "libcoexist.a")
        row = dict(archive="libcoexist.a", archive_sha256=catalog.PINNED_ARCHIVES["libcoexist.a"][1], member=body["member"],
                   section=body["section"], offset=body["offset"], source="x.c", source_kind="worker", coverage="candidate",
                   contract="c", evidence="e.json", branch_coverage="2/2", evidence_strength="single-engine", notes="n",
                   provisional_questions=[], engines=["xtemu"], dual_engine=engines.PENDING, mutation_survivors=[],
                   survivor_approval="none", strength_blockers=["dual-engine"])
        row.update(changes)
        return row

    def test_namespace_never_collides_with_c3(self):
        c3 = json.loads(ledger.C3_LEDGER.read_text())
        self.assertNotEqual(c3["target"], catalog.TARGET)
        self.assertNotEqual(ledger.LEDGER.resolve(), ledger.C3_LEDGER.resolve())
        c3_pins = {line.split()[0] for line in (layout.REPO / "sdk/c3-radio-archives.sha256").read_text().splitlines()
                   if line.strip() and not line.startswith("#")}
        self.assertFalse(c3_pins & {digest for _, digest in catalog.PINNED_ARCHIVES.values()})
        book = ledger.empty()
        with self.assertRaises(ValueError):
            ledger.save(book, ledger.C3_LEDGER)
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaises(ValueError):
                ledger.save(book, Path(work) / "replacements.json")
            other = Path(work) / "s3-replacements.json"
            other.write_text(json.dumps(dict(c3, entries={})))
            with self.assertRaises(ValueError):
                ledger.load(other)                      # a C3 ledger under the S3 name is refused
            ledger.save(book, other)
            self.assertEqual(ledger.load(other)["target"], "ESP32-S3 ESP-IDF v6.1.1")

    def test_entry_rules(self):
        book = ledger.empty()
        book["entries"]["coex_core_pti_get"] = self.row()
        self.assertEqual(ledger.check(book), 1)
        for bad in (dict(archive_sha256="ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"),   # a C3 archive
                    dict(offset=0), dict(coverage="done"), dict(source_kind="coordinator-smoke"),
                    dict(source="coordinator-smoke:x.c"), dict(provisional_questions="none")):
            book["entries"]["coex_core_pti_get"] = self.row(**bad)
            with self.assertRaises((ValueError, KeyError), msg=str(bad)):
                ledger.check(book)
        book["entries"]["coex_core_pti_get"] = self.row(source="coordinator-smoke:x.c", source_kind="coordinator-smoke",
                                                        notes=ledger.SMOKE_NOTE + " by the coordinator")
        self.assertEqual(ledger.check(book), 1)
        del book["entries"]["coex_core_pti_get"]["provisional_questions"]
        with self.assertRaises(ValueError):
            ledger.check(book)

    def test_checked_in_ledger_is_valid(self):
        book = ledger.load()
        ledger.check(book)
        for name, row in book["entries"].items():
            self.assertTrue((layout.REPO / ledger.source_path(row)).is_file(), name)
            self.assertTrue((layout.REPO / row["evidence"]).is_file(), name)


class Revocation(unittest.TestCase):
    def test_a_claude_writer_entry_is_revoked_with_its_evidence_and_a_smoke_entry_is_not(self):
        entry = dict(source_kind="claude-writer", evidence_strength="strong", strength_blockers=[], notes="n.")
        ledger.revoke(entry, "s3-lane/result-policy-01/x", "behavior_failure", "retail 255, candidate 0")
        self.assertEqual((entry["evidence_strength"], entry["revoked"]["was"], entry["revoked"]["diagnostic"]),
                         ("revoked", "strong", "retail 255, candidate 0"))
        self.assertIn(ledger.REVOKED, entry["strength_blockers"])
        with self.assertRaises(ValueError):
            ledger.revoke(dict(source_kind="coordinator-smoke", evidence_strength="strong", strength_blockers=[], notes=""),
                          "r", "behavior_failure")
        with self.assertRaises(ValueError):
            ledger.revoke(dict(source_kind="claude-writer", evidence_strength="strong", strength_blockers=[], notes=""), "r", "accepted")


class SurvivorGate(unittest.TestCase):
    """Integrator rule: a surviving retail mutation is (a) equivalent or (b) outside the documented
    domain, with its argument, and a reviewer other than its author approves the class."""

    ROW = dict(offset="0xd", original="273811", replacement="273821", was="bltu a8, a3, 0x40380021", now="blt a8, a3, 0x40380021")

    def receipt(self, survivors, dual=engines.PENDING, questions=()):
        classes = {name: sum(row.get("class") == name for row in survivors) for name in survivors_classes()}
        return dict(outcome="accepted", function="coex_core_pti_set", archive="libcoexist.a", member="coexist_core.o",
                    archive_sha256=catalog.PINNED_ARCHIVES["libcoexist.a"][1], section=".text.coex_core_pti_set", offset=4,
                    source_sha256="0" * 64, engines=["xtemu"], dual_engine=dual, provisional_questions=list(questions),
                    branch_outcomes={"0x8": dict(need=["taken", "fall"], seen=["fall", "taken"])},
                    mutation_sweep=dict(tried=13, caught=13 - len(survivors), survivors=survivors, unreviewed_survivors=0,
                                        survivor_classes=classes, survivor_approval=survivors_status(survivors)))

    def classified(self, approval="pending", cls="equivalent"):
        return dict(self.ROW, **{"class": cls}, argument="a3 was zero-extended from 8 bits, so both compares agree", approval=approval)

    def test_spec_shape(self):
        spec = TARGETS["coex_schm_status_bit_set"]
        survivors.check_spec(spec)
        saved = dict(spec.survivors)
        try:
            for bad in (dict(mutant="1c14", cls="fixture-gap", argument="x" * 60),                 # (c) is never a class
                        dict(mutant="1c14", cls="equivalent", argument="too short"),
                        dict(mutant="1c14", cls="outside-domain", argument="x" * 60),              # names no limit
                        dict(mutant="1c14", cls="outside-domain", argument="x" * 60, limit="no-such-limit"),
                        dict(mutant="1c14", cls="equivalent", argument="x" * 60, limit="loop_allowed_boolean"),
                        dict(mutant="1c14", cls="equivalent")):
                spec.survivors = {0x8a: bad}
                with self.assertRaises(ValueError, msg=str(bad)):
                    survivors.check_spec(spec)
        finally:
            spec.survivors = saved

    def test_approval_is_bound_to_class_and_argument_and_not_the_authors(self):
        identity = catalog.identity(TARGETS["coex_core_pti_set"].body)
        receipt = self.receipt([self.classified()])
        with tempfile.TemporaryDirectory() as work:
            book = Path(work) / "survivor-approvals.json"
            self.assertEqual(survivors.approval(identity, receipt["mutation_sweep"]["survivors"][0], book), "pending")
            for author in (survivors.AUTHOR, "Claude Fable 5.2", " "):
                with self.assertRaises(ValueError):
                    survivors.approve([receipt], author, book)
            self.assertEqual(survivors.approve([receipt], "integrator (review 1)", book), 1)
            self.assertEqual(survivors.approve([receipt], "integrator (review 1)", book), 0)
            row = receipt["mutation_sweep"]["survivors"][0]
            self.assertEqual(survivors.approval(identity, row, book)["by"], "integrator (review 1)")
            self.assertEqual(survivors.approval(identity, dict(row, argument=row["argument"] + " (edited)"), book), "pending")
            self.assertEqual(survivors.approval(identity, dict(row, **{"class": "outside-domain"}), book), "pending")
            self.assertEqual(survivors.approval(identity, dict(row, replacement="273831"), book), "pending")
        self.assertEqual(survivors.status([]), "none")
        self.assertEqual(survivors.status([self.classified()]), "pending")
        self.assertEqual(survivors.status([self.classified(dict(by="r", at="t"))]), "approved")
        self.assertEqual(survivors.status([self.classified(dict(by="r", at="t")), self.classified()]), "pending")

    def test_ledger_strength_needs_approved_classes(self):
        def entry(receipt):
            return ledger.entry_from_receipt(receipt, "x.c", "e.json", "contract")
        approved = dict(by="integrator", at="2026-12-04T00:00:00+00:00")
        pending = entry(self.receipt([self.classified()], dual="agree"))
        self.assertEqual((pending["evidence_strength"], pending["strength_blockers"], pending["survivor_approval"]),
                         ("survivors-pending", ["survivor-review-pending"], "pending"))
        self.assertEqual(pending["mutation_survivors"], [{"offset": "0xd", "replacement": "273821", "class": "equivalent", "approval": "pending"}])
        single = entry(self.receipt([self.classified()]))
        self.assertEqual((single["evidence_strength"], single["strength_blockers"]), ("single-engine", ["dual-engine", "survivor-review-pending"]))
        strong = entry(self.receipt([self.classified(approved)], dual="agree"))
        self.assertEqual((strong["evidence_strength"], strong["strength_blockers"], strong["survivor_approval"]), ("strong", [], "approved"))
        self.assertEqual(entry(self.receipt([], dual="agree"))["evidence_strength"], "strong")
        self.assertEqual(entry(self.receipt([], dual="agree", questions=["unaligned"]))["evidence_strength"], "provisional")
        with self.assertRaises(ValueError):                    # an unclassified survivor cannot enter the ledger at all
            entry(self.receipt([dict(self.ROW)], dual="agree"))
        with self.assertRaises(ValueError):
            entry(self.receipt([self.classified(cls="fixture-gap")], dual="agree"))
        book = ledger.empty()
        book["entries"]["coex_core_pti_set"] = dict(pending, source_kind="worker")
        self.assertEqual(ledger.check(book), 1)
        for forged in (dict(evidence_strength="strong"),                                           # strong while the review is pending
                       dict(strength_blockers=[]), dict(survivor_approval="approved"),
                       dict(mutation_survivors=[dict(pending["mutation_survivors"][0], **{"class": None})]),
                       dict(mutation_survivors=[dict(pending["mutation_survivors"][0], approval=survivors.AUTHOR)],
                            survivor_approval="approved", strength_blockers=[]),
                       dict(evidence_strength="excellent")):
            book["entries"]["coex_core_pti_set"] = dict(pending, source_kind="worker", **forged)
            with self.assertRaises(ValueError, msg=str(forged)):
                ledger.check(book)
        book["entries"]["coex_core_pti_set"] = dict(strong, source_kind="worker")
        self.assertEqual(ledger.check(book), 1)
        book["entries"]["coex_core_pti_set"] = dict(strong, source_kind="worker", dual_engine=engines.PENDING)
        with self.assertRaises(ValueError):
            ledger.check(book)

    def test_review_sheet(self):
        limited = dict(self.classified(cls="outside-domain"), limit="loop_allowed_boolean", limit_text="returns 0 or 1")
        text = survivors.review([self.receipt([self.classified(), limited])])
        for needle in ("## coex_core_pti_set", "(a) equivalent", "(b) outside-domain: loop_allowed_boolean", "Domain limit: returns 0 or 1",
                       "| pending |", "1 class (a) equivalent, 1 class (b)", survivors.AUTHOR, "| Mutation class | Tried |"):
            self.assertIn(needle, text)

    def test_approve_skips_survivors_without_a_class(self):
        """A held fixture's receipt lists survivors with no class: there is nothing to approve in them."""
        open_row = dict(offset="0x4bf", original="0c1d", replacement="0c0d", was="movi.n a13, 1", now="movi.n a13, 0", kind="immediate")
        receipt = self.receipt([self.classified(), open_row])
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "approvals.json"
            self.assertEqual((survivors.approve([receipt], "a reviewer", path=path), survivors.approve.skipped), (1, 1))
            self.assertEqual(len(json.loads(path.read_text())["approvals"]), 1)
            self.assertEqual((survivors.approve([receipt], "a reviewer", path=path), survivors.approve.skipped), (0, 1))

    def test_superseded_sheet_is_marked_and_cannot_be_approved(self):
        """evidence/pilot-libphy-01 is the round 2 sheet: its 124 rows are old wordings, not open questions."""
        old, current = layout.HERE / "evidence" / "pilot-libphy-01", layout.HERE / "evidence" / "pilot-libphy-03"
        self.assertEqual(survivors.SUPERSEDED["pilot-libphy-01"], "pilot-libphy-03")
        self.assertIn("superseded by evidence/pilot-libphy-03", survivors.superseded(old))
        self.assertIsNone(survivors.superseded(current))
        sheet = (old / "survivors-review.md").read_text()
        self.assertIn(survivors.SUPERSEDED_MARK, sheet.splitlines()[0])
        self.assertEqual((sheet.count("| pending |"), sheet.count("| superseded, not open |")), (0, 124))
        receipts = [json.loads(path.read_text()) for path in sorted((old / "preflight").glob("*.json"))]
        rows = [row for receipt in receipts for row in receipt["mutation_sweep"]["survivors"]]
        self.assertEqual((len(rows), sum("class" in row for row in rows)), (124, 124))
        with tempfile.TemporaryDirectory() as work:
            book = Path(work) / "approvals.json"
            with self.assertRaisesRegex(ValueError, "superseded"):
                survivors.approve(receipts, "a reviewer", path=book, evidence=old)
            self.assertFalse(book.exists())                                    # refused before anything is written
            # a copy of the sheet under another name is refused by its first line
            copy = Path(work) / "somewhere-else"
            copy.mkdir()
            (copy / "survivors-review.md").write_text(sheet)
            self.assertIn(survivors.SUPERSEDED_MARK, survivors.superseded(copy))
            with self.assertRaisesRegex(ValueError, "cannot be approved"):
                survivors.approve(receipts[:1], "a reviewer", path=book, evidence=copy)
            # the same receipts from a current directory are approved as before
            (copy / "survivors-review.md").write_text("# Retail-mutation survivors for review\n")
            self.assertIsNone(survivors.superseded(copy))
            self.assertEqual(survivors.approve([self.receipt([self.classified()])], "a reviewer", path=book, evidence=copy), 1)
        # the command refuses as well, for review and for approve
        for command in (["review"], ["approve", "--by", "a reviewer"]):
            with unittest.mock.patch.object(sys, "argv", ["survivors.py", command[0], "--evidence", str(old)] + command[1:]):
                with self.assertRaises(SystemExit) as stopped, unittest.mock.patch("sys.stderr"):
                    survivors.main()
            self.assertEqual(stopped.exception.code, 2)
        self.assertEqual((old / "survivors-review.md").read_text(), sheet)

    def test_checked_in_classifications_are_well_formed(self):
        total = 0
        for spec in TARGETS.values():
            survivors.check_spec(spec)
            total += sum(len(survivors.entries_for(spec, offset)) for offset in spec.survivors)
        self.assertGreater(total, 30)
        book = survivors.load_approvals()
        self.assertEqual(book["target"], catalog.TARGET)
        for item in book["approvals"]:
            self.assertNotIn("fable", item["approved_by"].casefold())


EQUIV_REDERIVED = 28        # of the 50 approved pilot survivors (22 before the bound on sums, 26 before branch edges, 27 before rule R4)


def machine_u16(value):
    return struct.pack("<H", value)


def survivors_classes():
    return survivors.CLASSES


def survivors_status(rows):
    return survivors.status(rows)


class Instructions(unittest.TestCase):
    def test_every_conditional_branch_xtemu_knows_is_a_site(self):
        formats = engines.xtemu().FORMAT
        conditional = {name for name, fmt in formats.items() if fmt.endswith("t") and name not in ("l32r", "j")
                       and not name.startswith("call") and not name.startswith("loop")}
        self.assertEqual(conditional, set(insn.BRANCHES))
        for name in ("beqz.n", "bnez.n", "bbci", "bbsi", "bany", "bnone", "ball", "bnall", "bbc", "bbs", "bt", "bf"):
            self.assertIn(name, insn.BRANCHES)
        self.assertEqual(insn.LOOPS, {"loop", "loopnez", "loopgtz"})

    def test_sweep_decodes_two_and_three_byte_forms(self):
        blob = code("004136", "920b", "982c", "073897", "f01d")
        got = insn.sweep(blob, 0x100, 0x100, 0x100 + len(blob))
        self.assertEqual([(i.pc, i.size, i.name) for i in got],
                         [(0x100, 3, "entry"), (0x103, 2, "addi.n"), (0x105, 2, "movi.n"), (0x107, 3, "bltu"), (0x10A, 2, "retw.n")])
        self.assertEqual(got[3].ops[-1], 0x107 + 4 + 7)

    def test_branch_and_loop_sites(self):
        # 0: beqz.n a3, 5   2: loopnez a2, 0xd   5: addi.n   7: bnez.n a9, 0xd   9: movi.n   b: nop.n   d: retw.n
        blob = code("138c", "079276", "920b", "29cc", "982c", "f03d", "f01d")
        got = insn.sweep(blob, 0, 0, len(blob))
        self.assertEqual([(i.pc, i.name) for i in got], [(0, "beqz.n"), (2, "loopnez"), (5, "addi.n"), (7, "bnez.n"),
                                                         (9, "movi.n"), (0xB, "nop.n"), (0xD, "retw.n")])
        self.assertEqual((got[0].ops[-1], got[1].ops[-1], got[3].ops[-1]), (5, 0xD, 0xD))
        sites = insn.sites(got)
        self.assertEqual({pc: site["kind"] for pc, site in sites.items()}, {0: "branch", 2: "loop-skip", 7: "branch", 0xB: "loop-end"})
        self.assertEqual(sites[0xB]["need"], ("back", "exit"))
        self.assertEqual([insn.outcome(sites[0], n) for n in (5, 2, 9)], ["taken", "fall", None])
        self.assertEqual([insn.outcome(sites[2], n) for n in (5, 0xD)], ["fall", "taken"])
        self.assertEqual([insn.outcome(sites[0xB], n) for n in (5, 0xD)], ["back", "exit"])
        # a conditional branch that is also the last instruction of a loop has three outcomes:
        # 0: loopnez a2, 9   3: addi.n   5: movi.n   7: bnez.n a9, 0xc   9: movi a2, 255   c: retw.n
        blob = code("059276", "920b", "982c", "19cc", "ffa022", "f01d")
        got = insn.sweep(blob, 0, 0, len(blob))
        self.assertEqual((got[0].ops[-1], got[3].pc, got[3].ops[-1]), (9, 7, 0xC))
        sites = insn.sites(got)
        self.assertEqual(sites[7]["need"], ("taken", "back", "exit"))
        self.assertEqual([insn.outcome(sites[7], n) for n in (0xC, 3, 9)], ["taken", "back", "exit"])

    def test_mutations_keep_width_and_targets(self):
        blob = code("004136", "920b", "982c", "ffa022", "073897", "fffb81", "889a", "000822", "f01d")
        body = insn.sweep(blob, 0x40380004, 0x40380004, 0x40380004 + len(blob))
        found = insn.mutations(body)
        self.assertTrue(found)
        widths = set()
        decode, formats = engines.xtemu().decode, engines.xtemu().FORMAT
        for mutation in found:
            old, new = bytes.fromhex(mutation["original"]), bytes.fromhex(mutation["replacement"])
            self.assertEqual(len(old), len(new))
            self.assertEqual(bin(int.from_bytes(old, "little") ^ int.from_bytes(new, "little")).count("1"), 1)
            widths.add(len(new))
            was = decode(*(old + b"\0")[:3], mutation["pc"])
            now = decode(*(new + b"\0")[:3], mutation["pc"])
            self.assertNotIn(now[1], insn.NEVER_MUTATE)
            self.assertNotIn(now[1], insn.FP_MNEMONICS)
            for kind, a, b in zip(formats[was[1]], was[2], now[2]):
                if kind == "t":
                    self.assertEqual(a, b, "a mutation never moves a branch or literal target")
        self.assertEqual(widths, {2, 3})
        self.assertNotIn(0x40380004, {m["pc"] for m in found})          # entry is left alone
        self.assertEqual(insn.mutations(body), found)                    # deterministic

    def test_args_read_follows_branches_and_calls(self):
        # entry; mov.n a10, a3; callx8 a8; beqz.n a10 -> ret; add.n a2, a2, a5; retw.n
        blob = code("004136", "03ad", "0008e0", "0a8c", "225a", "f01d")
        body = insn.sweep(blob, 0, 0, len(blob))
        self.assertEqual(insn.args_read(body, 0), ([2, 3, 5], True))
        # a register written on every path before it is read is not an argument
        blob = code("004136", "020c", "222a", "f01d")                   # movi.n a2, 0; add.n a2, a2, a2
        self.assertEqual(insn.args_read(insn.sweep(blob, 0, 0, len(blob)), 0), ([], True))

    def test_caveats(self):
        self.assertEqual(insn.caveats({"add", "l32i", "bbsi"}), [])
        self.assertEqual(insn.caveats({"rsil", "rsr.ccount", "rsr.sar"}), ["entry_state:ccount", "entry_state:ps"])
        self.assertIn("madd_rounding", insn.caveats({"madd.s"}))
        self.assertIn("divsqrt_nan", insn.caveats({"divn.s"}))
        known = {q["name"] for q in engines.xtemu().SILICON_QUESTIONS}
        for questions in insn.FP_QUESTIONS.values():
            self.assertLessEqual(set(questions), known)
        self.assertEqual(insn.uses_fp({"add", "float.s"}), ["float.s"])

    @need_archives
    def test_args_read_follows_jump_tables(self):
        body = catalog.find("coex_schm_status_bit_clear", "libcoexist.a")
        self.assertEqual(insn.args_read(catalog.instructions(body), body["offset"]), ([2], False))   # jx not followed
        self.assertIn(0x31, catalog.branch_targets(body))
        self.assertEqual(catalog.args_read(body), ([2, 3], True))
        self.assertEqual(catalog.args_read(catalog.find("coex_hw_timer_set", "libcoexist.a")), ([2, 3, 4, 5, 6], True))

    @need_archives
    def test_libcoexist_has_no_fp_or_entry_state_instructions(self):
        for body in catalog.load()["bodies"]:
            if body["archive"] == "libcoexist.a":
                names = {i.name for i in catalog.instructions(body)}
                self.assertNotIn(None, names, body["names"])
                self.assertFalse(insn.uses_fp(names) or insn.caveats(names), body["names"])


class Models(unittest.TestCase):
    LO, HI = layout.MMIO_LO, layout.MMIO_HI

    def test_mmio_sequence_repeats_its_last_value(self):
        reads = models.Reads({0x60035000: [1, 2, 3]}, self.LO, self.HI)
        self.assertEqual([reads.word(0x60035000, 99) for _ in range(5)], [1, 2, 3, 3, 3])
        self.assertIsNone(reads.word(0x60035004, 99))
        self.assertEqual(models.Reads({0x60035000: [7]}, self.LO, self.HI).word(0x60035002, 0), 7)   # keyed by the word

    def test_tick(self):
        reads = models.Reads({0x60035000: ("TICK", 0xFFFFFFFE, 3)}, self.LO, self.HI)
        self.assertEqual([reads.word(0x60035000, 0) for _ in range(3)], [0xFFFFFFFE, 1, 4])

    def test_bits_sets_the_mask_after_n_polls_and_keeps_the_register(self):
        reads = models.Reads({0x6000E000: ("BITS", 2, 0x10)}, self.LO, self.HI)
        self.assertEqual([reads.word(0x6000E000, 0xFF) for _ in range(4)], [0xEF, 0xEF, 0xFF, 0xFF])

    def test_busy_counts_only_while_the_bit_is_set(self):
        reads = models.Reads({0x6000E000: [("BUSY", 3, 0x1), ("BUSY", 2, 0x100)]}, self.LO, self.HI)
        current, seen = 0x101, []
        for _ in range(4):
            current = reads.word(0x6000E000, current)
            seen.append(current)
        self.assertEqual(seen, [0x101, 0x001, 0x000, 0x000])
        self.assertEqual(reads.word(0x6000E000, 0x001), 0x001)      # armed again: the count restarted
        self.assertEqual(reads.word(0x6000E000, 0x000), 0x000)      # found clear: reset

    def test_read_models_are_validated(self):
        for bad in ({0x60035001: [1]}, {0x50000000: [1]}, {0x60035000: [("MMIO", [1]), ("TICK", 0, 1)]},
                    {0x60035000: ("TICK", 1)}, {0x60035000: ("MMIO", [])}):
            with self.assertRaises(ValueError, msg=str(bad)):
                models.Reads(bad, self.LO, self.HI)

    def test_callee_models(self):
        memory = bytearray(64)

        def write(address, data):
            memory[address:address + len(data)] = data
        poked = []
        calls = models.Calls({"take": [("OUT", 1, 2, 4, [0x1234, 0x5678]), ("SNAP", 0, 3, 1)], "fill": [("FILL", 0, 2, b"abc")],
                              "mag": [("ABS",)], "poll": [("RUNS", [(2, 0), (1, 7), (1, 9)])],
                              "unlock": [("POKE", "sym+4", b"\x01")]}, {"ret": [5, 6], "one": 3})
        memory[9:12] = b"xyz"
        self.assertEqual(calls.snapshots("take", [8, 0], lambda a, n: bytes(memory[a:a + n])), [("snap", 0, b"xyz".hex())])
        self.assertIsNone(calls.apply("take", [0, 16], write))
        calls.apply("take", [0, 32], write)
        calls.apply("take", [0, 40], write)
        self.assertEqual((memory[20:22], memory[36:38], memory[44:46]), (b"\x34\x12", b"\x78\x56", b"\x78\x56"))
        calls.apply("fill", [50], write)
        self.assertEqual(memory[52:55], b"abc")
        self.assertEqual([calls.apply("mag", [value], write) for value in (5, 0xFFFFFFFB, 0x80000000)], [5, 5, 0x80000000])
        self.assertEqual([calls.apply("poll", [], write) for _ in range(6)], [0, 0, 7, 9, 9, 9])
        self.assertEqual([calls.apply("ret", [], write) for _ in range(3)], [5, 6, 6])
        self.assertEqual(calls.apply("one", [], write), 3)
        calls.apply("unlock", [], write, lambda key, data: poked.append((key, data)))
        self.assertEqual(poked, [("sym+4", b"\x01")])
        with self.assertRaises(ValueError):
            models.Calls({"f": [("JUMP",)]}, None)
        with self.assertRaises(ValueError):
            models.Calls({"f": [("RET", [1])]}, {"f": 2})


class MachineHelpers(unittest.TestCase):
    def test_arena_fill_is_the_prototype_sequence(self):
        fill = machine.arena_fill(5)
        state = (5 * 0x9E3779B1 + 0x7F4A7C15) & 0xFFFFFFFF
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        self.assertEqual((len(fill), fill[:4]), (layout.ARENA_BYTES, struct.pack("<I", state)))
        self.assertIs(machine.arena_fill(5), fill)
        self.assertNotEqual(machine.arena_fill(6), fill)

    def test_digest_and_fault_class(self):
        one = dict(ret=1, calls=(("f", 1, "ab"),), loads=(), window="restored")
        self.assertEqual(machine.digest(one), machine.digest(dict(reversed(list(one.items())))))
        self.assertNotEqual(machine.digest(one), machine.digest(dict(one, ret=2)))
        self.assertEqual(machine.fault_class("LoadStoreAlignment at pc=0x403800b5 address=0x3fca0001"), "LoadStoreAlignment")
        self.assertEqual(machine.digest({"fault": "InstrFetchProhibited at 0x803ffff0"}),
                         machine.digest({"fault": "InstrFetchProhibited at 0x0"}))
        self.assertNotEqual(machine.digest({"fault": "IllegalInstruction at 0x0"}), machine.digest({"fault": "InstrFetchProhibited at 0x0"}))

    def test_difference_reports_the_first_differing_element(self):
        want = dict(ret=1, calls=(("a",), ("b",)), stores=())
        self.assertIsNone(machine.difference(want, dict(want)))
        key, retail, candidate = machine.difference(want, dict(want, calls=(("a",), ("c",), ("d",))))
        self.assertEqual((key, retail["position"], candidate["item"]), ("calls", 1, ["c"]))
        self.assertEqual(machine.difference(want, {"fault": "x"})[0], "fault")
        self.assertEqual(machine.difference(want, dict(want, extra=1))[0], "extra")

    def test_unaligned_stack_access_with_evidence_clears_the_question(self):
        shift = layout.SPD - layout.SP0
        stack = layout.SP0 - 0x21
        expected = dict(clean=[dict(unaligned=((stack, 2),)), dict(unaligned=())],
                        deep=[dict(unaligned=((stack + shift, 2),)), dict(unaligned=())],
                        forced=[dict(unaligned=((stack + shift, 2),)), dict(unaligned=())])
        provisional, evidence = verify.unaligned_evidence(expected)
        self.assertFalse(provisional)
        self.assertEqual((evidence["region"], evidence["accesses"]), ("stack", 1))
        self.assertEqual(verify.unaligned_evidence(dict(clean=[{}], deep=[{}], forced=[{}])), (False, None))

    def test_unaligned_access_whose_region_the_fixture_chose_stays_provisional(self):
        arena = layout.ARENA + 0x101          # an arena pointer from the case: the same address in every pass
        expected = {mode: [dict(unaligned=((arena, 2),))] for mode in layout.MODES}
        self.assertEqual(verify.unaligned_evidence(expected), (True, None))
        # a stack address that does not move with the stack pointer was not put there by the frame
        stack = layout.SP0 - 0x21
        expected = {mode: [dict(unaligned=((stack, 2),))] for mode in layout.MODES}
        self.assertEqual(verify.unaligned_evidence(expected), (True, None))
        # an access only the deep pass makes is not proven either
        shift = layout.SPD - layout.SP0
        expected = dict(clean=[dict(unaligned=())], deep=[dict(unaligned=((stack + shift, 2),))], forced=[dict(unaligned=())])
        self.assertEqual(verify.unaligned_evidence(expected), (True, None))

    def test_receipt_result_basis_keeps_only_the_caller_scan_counts(self):
        from oracle import receipt
        evidence = {"basis": "callers-discard", "calls": 3, "callers_reading_a10": 0, "address_taken": False,
                    "declared": ["C3 reconstruction: uint32_t"], "callers": ["pocket_sar_power"]}
        self.assertEqual(receipt.result_basis(evidence),
                         {"basis": "callers-discard", "calls": 3, "callers_reading_a10": 0, "address_taken": False})
        self.assertEqual(receipt.result_basis({"basis": "declared-void"}), {"basis": "declared-void"})

    def test_preempt_points(self):
        self.assertEqual(verify.preempt_points(5), [0, 1, 2, 3, 4])
        points = verify.preempt_points(1000)
        self.assertEqual((points[0], points[-1], len(points)), (0, 999, 20))
        self.assertEqual(len(verify.preempt_points(10 ** 6)), verify.PREEMPT_MIN)

    def test_engine_registry(self):
        chosen, dual = engines.select()
        self.assertIn("xtemu", [engine.name for engine in chosen])
        if [engine.name for engine in chosen] == ["xtemu"]:
            self.assertEqual(dual, engines.PENDING)
        self.assertEqual(engines.missing(engines.get("xtemu").create()), [])
        self.assertEqual(engines.get("xtemu").create().unaligned, "silicon")
        with self.assertRaises(engines.EngineUnavailable):
            engines.get("no-such-engine")
        same = {"a": {"retail/clean/0": "x", "verdict": "0"}, "b": {"retail/clean/0": "x", "verdict": "0"}}
        self.assertIsNone(engines.compare_digests(same))
        same["b"]["retail/clean/0"] = "y"
        self.assertEqual(engines.compare_digests(same)["observation"], "retail/clean/0")
        same["b"] = {"verdict": "0"}
        self.assertEqual(engines.compare_digests(same)["reason"], "different observation sets")


class DualEngineValidation(unittest.TestCase):
    """A grade that ran on one engine (Unicorn "pending") or with the engines disagreeing validates nothing."""

    def test_record_refuses_a_single_engine_receipt(self):
        from . import validations
        book = dict(target="t", validations={})
        for dual in ("pending: Unicorn adapter not landed (agent/s3-unicorn); xtemu only", "disagree"):
            receipt = dict(outcome="accepted", source_sha256="0" * 64, engines=["xtemu"], dual_engine=dual)
            with self.assertRaisesRegex(ValueError, "both engines"):
                validations.record(book, None, [], "c3-unchanged", "x.c", receipt)
        self.assertEqual(book["validations"], {})

    def test_status_ignores_a_single_engine_row(self):
        from . import validations
        import tempfile, json as _json
        spec = type("S", (), {"name": "f"})()
        saved = validations.fixture_digest
        validations.fixture_digest = lambda spec, cases: "d"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "v.json"
                row = dict(kind="c3-unchanged", source="x.c", source_sha256="0" * 64, fixture="d", engines=["xtemu"],
                           dual_engine="pending")
                path.write_text(_json.dumps(dict(target=validations.catalog.TARGET, validations={"f": [row]})))
                self.assertFalse(validations.status(spec, [], path)[0])
                row.update(engines=["xtemu", "unicorn"], dual_engine="agree")
                path.write_text(_json.dumps(dict(target=validations.catalog.TARGET, validations={"f": [row]})))
                self.assertTrue(validations.status(spec, [], path)[0])
        finally:
            validations.fixture_digest = saved


class GradedSourceValidation(unittest.TestCase):
    """The graded-source validation kind (ruling 2026-12-06): base accepted and every wrong-C mutant rejected."""
    SOURCE = ("#include <stdint.h>\n"
              "extern uint8_t table[];\n"
              "extern void note(uint32_t);\n"
              "/* a comment with 7 < 8 that the operators leave alone */\n"
              "uint32_t pick(uint32_t a)\n"
              "{\n"
              "    uint32_t d = a & 0xff;\n"
              "    note(d);\n"
              "    if (d == 5)\n"
              "        return 1;\n"
              "    table[2] = (uint8_t)(d + 3);\n"
              "    return d < 9 ? 2 : 0;\n"
              "}\n")

    def _run(self, accept, listing=lambda path, work: None):
        from oracle import graded_validation
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "pick.c"
            path.write_text(self.SOURCE)
            def fake(name, candidate, engine_names=None):
                text = Path(candidate).read_text()
                ok = text == self.SOURCE or accept(text)
                return (0 if ok else 22), dict(outcome="accepted" if ok else "behavior_failure", source_sha256="x")
            with unittest.mock.patch.object(graded_validation.verify, "run", fake), \
                 unittest.mock.patch.object(graded_validation, "object_listing", listing), \
                 unittest.mock.patch.object(graded_validation.ledger, "load", lambda: dict(entries={})):
                return graded_validation.validate("pick", path)

    def test_operators_edit_only_the_function_body(self):
        from oracle import graded_validation
        labels = [label for label, _ in graded_validation.operators(self.SOURCE, "pick")]
        kinds = {label.split()[0] for label in labels}
        self.assertEqual(kinds, {"return-0", "constant", "compare", "arith", "delete"})
        self.assertFalse(any("@L4" in label or "@L1:" in label for label in labels))     # comment, include
        self.assertTrue(any("`note(d);` -> `;`" in label for label in labels))
        self.assertFalse(any("uint32_t d" in label and label.startswith("delete") for label in labels))   # a declaration

    def test_a_passing_base_with_every_mutant_rejected_validates(self):
        result = self._run(lambda text: False)
        self.assertTrue(result["passed"])
        self.assertEqual(result["holes"], [])
        self.assertGreater(len(result["mutants"]), 10)
        self.assertTrue(all(row["outcome"] == "behavior_failure" for row in result["mutants"].values()))

    def test_a_mutant_that_compiles_to_the_same_object_is_not_graded(self):
        # the constant 0xff -> 0x100 compiles (say) to the base's object: listed, not graded, not a hole even if accepted
        same = lambda path, work: "base" if Path(path).read_text() in (self.SOURCE, self.SOURCE.replace("0xff", "0x100")) else Path(path).read_text()
        result = self._run(lambda text: "0x100" in text, same)
        self.assertTrue(result["passed"])
        self.assertEqual([label.split()[0] for label in result["identical_object"]], ["constant"])
        self.assertFalse(any("0x100" in row["label"] for row in result["mutants"].values()))

    def test_a_reviewed_equivalent_mutant_is_not_a_hole_but_a_self_approved_one_is(self):
        from oracle import graded_validation
        hole = lambda text: "    ;\n    if (d == 5)" in text          # deleting note(d) is accepted
        mutated = self.SOURCE.replace("    note(d);\n", "    ;\n")
        argument = "note() is never observed in this test fixture, so deleting its call changes nothing observed (test)."
        row = dict(function="pick", source_sha256=hashlib.sha256(self.SOURCE.encode()).hexdigest(),
                   mutated_sha256=graded_validation.mutated_sha256(mutated), argument=argument,
                   argument_sha256=hashlib.sha256(argument.encode()).hexdigest(), author=graded_validation.AUTHOR)
        for approved_by, passes in ((graded_validation.AUTHOR, False), ("independent reviewer", True)):
            with tempfile.TemporaryDirectory() as work, unittest.mock.patch.object(graded_validation, "EQUIVALENTS", Path(work) / "eq.json"):
                (Path(work) / "eq.json").write_text(json.dumps(dict(equivalents=[dict(row, approved_by=approved_by)])))
                result = self._run(hole)
            self.assertEqual(result["passed"], passes, approved_by)
            self.assertEqual(len(result["reviewed_equivalent"]), 1 if passes else 0)
        with tempfile.TemporaryDirectory() as work, unittest.mock.patch.object(graded_validation, "EQUIVALENTS", Path(work) / "eq.json"):
            (Path(work) / "eq.json").write_text(json.dumps(dict(equivalents=[dict(row, approved_by="reviewer", argument=argument + " edited")])))
            self.assertFalse(self._run(hole)["passed"])           # an edited argument voids the approval

    def test_two_edits_with_the_same_words_are_two_mutants_and_each_hole_is_kept(self):
        # review 02: on `if (atten < 0) atten = 0;` both zeros become `1`; one mutant is equivalent, the other wrong
        from oracle import graded_validation
        source = self.SOURCE.replace("    note(d);\n", "    if (d < 0) d = 0;\n    note(d);\n")
        ops = [(label, text) for label, text in graded_validation.operators(source, "pick") if "`0` -> `1`" in label]
        self.assertEqual(len({label for label, _ in ops}), len(ops))        # labels name the column too
        self.assertGreaterEqual(len(ops), 2)
        original = self.SOURCE
        try:
            self.SOURCE = source
            result = self._run(lambda text: text != source and "if (d < 1) d = 0;" in text)   # one of the two is a hole
        finally:
            self.SOURCE = original
        same_line = [row for row in result["mutants"].values() if "`0` -> `1`" in row["label"]]
        self.assertGreaterEqual(len(same_line), 2)                               # both graded and counted
        self.assertEqual(len(result["holes"]), 1)
        self.assertEqual(len(result["hole_sha256"]), 1)

    def test_a_fixture_with_a_known_hole_fails_and_is_not_recorded(self):
        from oracle import graded_validation, validations
        # the fixture never looks at what note() receives: deleting the call is accepted (a hole)
        result = self._run(lambda text: "    ;\n    if (d == 5)" in text)
        self.assertFalse(result["passed"])
        self.assertEqual(len(result["holes"]), 1)
        self.assertIn("note(d);", result["holes"][0])
        with self.assertRaises(ValueError):
            graded_validation.record(validations.load(), result)
        with self.assertRaises(ValueError):          # the record itself refuses a graded-source row without its mutants
            validations.record(dict(validations={}), types.SimpleNamespace(name="pick"), [], "graded-source", "pick.c",
                               dict(outcome="accepted", source_sha256="x", engines=[], dual_engine="agree"))


class CalleeKinds(unittest.TestCase):
    """Callee argument kinds follow the code real callers reach (s3-lane finding, 2026-12-06)."""

    @unittest.skipUnless(layout.have_toolchain() and catalog.CATALOG.is_file(), "tier 3: toolchain and s3-catalog.json")
    def test_a_callee_esp_idf_overrides_gets_its_esp_idf_kinds(self):
        from oracle import rom
        kinds = rom.callee_kinds("libphy.a")
        self.assertEqual(kinds["phy_exit_critical"], "i")          # librftest.a's stub reads nothing; ESP-IDF's reads level
        self.assertEqual(kinds["phy_set_pwdet_power"], "i")        # libphy.a's weak stub reads nothing; ESP-IDF's reads en
        self.assertEqual(kinds["phy_enter_critical"], "")
        self.assertEqual(kinds["esp_phy_efuse_get_mac"], "p6")
        self.assertIn("coex_pti_print", kinds)                       # libbtbb.a, which the application links

    @unittest.skipUnless(layout.have_toolchain() and catalog.CATALOG.is_file(), "tier 3: toolchain and s3-catalog.json")
    def test_a_callee_only_an_rf_test_archive_defines_gets_no_kinds_and_fails_closed(self):
        from oracle import rom
        try:
            with unittest.mock.patch.dict(rom.IDF_OVERRIDES, clear=True):
                rom.callee_kinds.cache_clear()
                kinds = rom.callee_kinds("libphy.a")
            self.assertNotIn("phy_exit_critical", kinds)             # not borrowed from librftest.a
            self.assertIn("coex_pti_print", kinds)                   # a linked archive still counts
        finally:
            rom.callee_kinds.cache_clear()


class Proxy:
    """An engine object that exposes engines.INTERFACE and nothing else."""
    ALLOWED = set(engines.INTERFACE["methods"]) | set(engines.INTERFACE["attributes"]) | {"br", "fcr", "fsr", "scompare1",
                                                                                           "threadptr", "lbeg", "lend"}

    def __init__(self, xt):
        object.__setattr__(self, "_xt", xt)

    def __getattr__(self, name):
        if name not in Proxy.ALLOWED:
            raise AttributeError(f"the Machine used {name!r}, which is not in engines.INTERFACE")
        return getattr(self._xt, name)

    def __setattr__(self, name, value):
        if name not in Proxy.ALLOWED:
            raise AttributeError(f"the Machine set {name!r}, which is not in engines.INTERFACE")
        setattr(self._xt, name, value)


def proxy_engine():
    base = engines.get("xtemu")
    return engines.Engine("proxy", lambda: Proxy(base.create()), base.faults, "proxy of " + base.version)


def masking_engine():
    """A deliberately different engine: unaligned accesses ignore the low address bits (QEMU's answer)."""
    base = engines.get("xtemu")

    def create():
        xt = base.create()

        class Masked(type(xt)):
            unaligned = property(lambda self: "mask", lambda self, value: None)
        xt.__class__ = Masked
        return xt
    return engines.Engine("masking", create, base.faults, "xtemu with unaligned=mask")


@need_tools
class Grading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engines.register("proxy", proxy_engine)
        engines.register("masking", masking_engine)

    @classmethod
    def tearDownClass(cls):
        engines.FACTORIES.pop("proxy", None)
        engines.FACTORIES.pop("masking", None)

    def grade(self, name, text=None, **kwargs):
        if text is None:
            return verify.run(name, **kwargs)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "candidate.c"
            path.write_text(text)
            return verify.run(name, path, **kwargs)

    def test_preflight_receipt(self):
        code_, receipt = self.grade("coex_schm_curr_phase_get")
        self.assertEqual((code_, receipt["outcome"]), (0, "preflight_pass"))
        for key in ("function", "archive_sha256", "member", "section", "offset", "emulator", "oracle_files", "retail_elf_sha256",
                    "cases", "negative_control_case", "conditional_branch_edges", "body_size", "engines", "dual_engine",
                    "provisional_questions", "mutation_sweep", "window_passes", "decode_gate", "body_sha256"):
            self.assertIn(key, receipt)
        # every available engine of the dual-engine rule grades: xtemu alone where the Unicorn build is absent
        expected = [engine.name for engine in engines.select()[0]]
        self.assertEqual(receipt["engines"], expected)
        self.assertEqual(receipt["dual_engine"], "agree" if expected == ["xtemu", "unicorn"] else engines.PENDING)
        self.assertEqual((receipt["section"], receipt["offset"], receipt["body_size"]),
                         (".text.coex_schm_curr_phase_get", 12, 45))
        self.assertEqual(len(receipt["conditional_branch_edges"]), 3)
        self.assertTrue(all(len(edges) == 2 for edges in receipt["conditional_branch_edges"].values()))
        self.assertEqual(receipt["provisional_questions"], [])
        self.assertGreater(receipt["window_passes"]["deep"]["overflows"], 0)
        self.assertGreater(receipt["window_passes"]["forced"]["forced_spills"], 0)
        self.assertEqual(receipt["mutation_sweep"]["unreviewed_survivors"], 0)
        self.assertNotIn("source_sha256", receipt)

    def test_accept_and_outcome_codes(self):
        source = Path(TARGETS["coex_core_pti_set"].smoke).read_text()
        code_, receipt = self.grade("coex_core_pti_set", source)
        self.assertEqual((code_, receipt["outcome"]), (0, "accepted"))
        self.assertEqual(receipt["source_sha256"], hashlib.sha256(source.encode()).hexdigest())
        self.assertEqual(self.grade("coex_core_pti_set", source.replace("return 0;", "return 0")), (20, unittest.mock.ANY))
        code_, receipt = self.grade("coex_core_pti_set", source.replace("coex_pti_tab[event] = pti;", "no_such_function(event, pti);")
                                    .replace("extern uint8_t coex_pti_tab[43];", "extern void no_such_function(uint32_t, uint8_t);"))
        self.assertEqual((code_, receipt["outcome"]), (21, "link_failure"))
        code_, receipt = self.grade("coex_core_pti_set", source.replace("pti > 15", "pti > 16"))
        self.assertEqual((code_, receipt["outcome"], receipt["diagnostic"]["key"]), (22, "behavior_failure", "ret"))
        self.assertEqual(receipt["case"], 3)

    def test_hidden_checks_reject_wrong_c(self):
        result = mutants.run("coex_core_lock")
        self.assertEqual(result["outcome"], "accepted")
        self.assertTrue(result["mutants"])
        for label, row in result["mutants"].items():
            self.assertEqual(row["outcome"], "behavior_failure", label)
        self.assertIn("forced", result["mutants"]["keeps the result below the stack pointer"]["detail"])

    def test_private_state_and_extra_calls_are_rejected(self):
        source = Path(TARGETS["coex_core_pti_get"].smoke).read_text()
        # state of its own: behaves like retail for the first thousand calls, which per-case runs would never exceed
        hidden = source.replace("    *pti = coex_pti_tab[event];", "    static uint32_t calls;\n    if (calls++ > 1000)\n        return 0x102;\n    *pti = coex_pti_tab[event];")
        code_, receipt = self.grade("coex_core_pti_get", hidden)
        self.assertEqual((code_, receipt["diagnostic"]["key"]), (22, "fault"))
        self.assertIn("image-private", receipt["diagnostic"]["candidate"])
        extra = source.replace("    *pti = coex_pti_tab[event];", "    memset(pti, 0, 1);\n    *pti = coex_pti_tab[event];").replace(
            "#include <stdint.h>", "#include <stdint.h>\nextern void *memset(void *, int, unsigned);")
        code_, receipt = self.grade("coex_core_pti_get", extra)
        self.assertEqual((code_, receipt["diagnostic"]["key"]), (22, "calls"))

    def test_machine_uses_only_the_engine_interface(self):
        source = Path(TARGETS["coex_core_lock"].smoke)
        code_, receipt = verify.run("coex_core_lock", source, ["proxy"])
        self.assertEqual((code_, receipt["engines"]), (0, ["proxy"]))
        code_, both = verify.run("coex_core_lock", source, ["xtemu", "proxy"])
        self.assertEqual((code_, both["dual_engine"]), (0, engines.PENDING))       # two engines, but not the required pair
        self.assertEqual(both["observation_digests"]["xtemu"], both["observation_digests"]["proxy"])

    def test_engine_disagreement_blocks(self):
        # coex_core_pti_get stores a byte through a caller pointer; an unaligned 32-bit candidate store shows the engines apart
        source = Path(TARGETS["coex_core_pti_get"].smoke).read_text().replace(
            "*pti = coex_pti_tab[event];", "*(uint32_t *)pti = (*(uint32_t *)pti & ~0xffu) | coex_pti_tab[event];")
        # (round 12 rejects the 32-bit store over a byte by its width on either engine; this test is about the engines,
        # so the width check is set aside for it)
        with unittest.mock.patch.object(verify, "ram_mismatch", lambda retail, candidate: []):
            code_, receipt = self.grade("coex_core_pti_get", source, engine_names=["xtemu", "masking"])
        self.assertEqual((code_, receipt["outcome"], receipt["dual_engine"]), (1, "infrastructure_failure", "disagreement"))
        self.assertIn("engines disagree", receipt["diagnostic"])

    def test_decode_gate_refuses_a_disagreeing_decoder(self):
        xt = engines.xtemu()
        real = xt.decode

        def wrong(b0, b1, b2, pc):
            got = real(b0, b1, b2, pc)
            return (got[0], "bnez.n", got[2]) if got and got[1] == "beqz.n" else got
        xt.decode = wrong
        try:
            code_, receipt = self.grade("coex_core_pti_get")
        finally:
            xt.decode = real
        self.assertEqual(code_, 1)
        self.assertIn("decode gate", receipt["diagnostic"])

    def test_pinned_bytes_are_checked(self):
        spec = TARGETS["wait_freq_set_busy"]
        obj = catalog.members(spec.archive)[spec.member]
        section = obj.section(spec.section)
        pinned = section.data[spec.offset:spec.offset + spec.body["size"]]
        relocs = obj.relocs(section)
        linked = bytearray(pinned)
        linked[0x26] ^= 0x40                                 # inside the relocated direct call8: allowed to differ
        self.assertIsNone(build.pinned_difference(pinned, bytes(linked), spec.body, relocs, layout.CODE))
        linked[0x10] ^= 0x01                                 # movi a12, 1000: not relocated
        self.assertIn("byte 0x10", build.pinned_difference(pinned, bytes(linked), spec.body, relocs, layout.CODE))
        linked = bytearray(pinned)
        linked[0x25] ^= 0x10                                 # the relocated instruction is no longer call8
        self.assertIn("relocated instruction", build.pinned_difference(pinned, bytes(linked), spec.body, relocs, layout.CODE))

    def test_fixture_errors_are_infrastructure_failures(self):
        spec = TARGETS["coex_schm_curr_phase_get"]
        saved = spec.cases, dict(spec.callees), dict(spec.exempt)
        try:
            spec.cases = lambda: saved[0]()[:1]                      # one case cannot take both edges
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("outcomes of retail branch", receipt["diagnostic"])
            spec.cases = saved[0]
            del spec.callees["coex_schm_unlock"]                     # an undeclared callee is an unchecked one
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("without declared argument kinds", receipt["diagnostic"])
            spec.callees.update(saved[1])
            spec.callees["coex_schm_lock"] = "x"                     # still declared, still fine: lock takes no argument
            self.assertEqual(self.grade(spec.name)[0], 0)
            spec.callees.update(saved[1])
            spec.exempt = {0x3: ("taken", "not a branch, so this exemption is stale")}
            code_, receipt = self.grade(spec.name)
            self.assertIn("exempt offsets", receipt["diagnostic"])
        finally:
            spec.cases, spec.exempt = saved[0], saved[2]
            spec.callees.clear()
            spec.callees.update(saved[1])

    def test_declarations_must_cover_the_argument_registers(self):
        spec = TARGETS["coex_core_request"]
        saved = spec.params, dict(spec.callees)
        try:
            spec.params = "uint32_t mode, uint32_t event"            # the body reads a5: four parameters
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("reads a5", receipt["diagnostic"])
            spec.params = saved[0]
            spec.callees["coex_hw_timer_set"] = "ii"                 # the pinned callee reads a2..a6
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("coex_hw_timer_set reads a6", receipt["diagnostic"])
        finally:
            spec.params = saved[0]
            spec.callees.clear()
            spec.callees.update(saved[1])

    def test_unclassified_and_stale_survivors_fail_the_preflight(self):
        spec = TARGETS["coex_core_pti_set"]
        saved = dict(spec.survivors)
        try:
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 0)
            sweep = receipt["mutation_sweep"]
            # the committed survivor-approvals.json holds the integrator's reviews: of the instruction mutant (19ab4c0c),
            # and of the survivor the extended gate added under the argument's domain (b198b949)
            self.assertEqual((len(sweep["survivors"]), sweep["survivor_classes"], sweep["survivor_approval"]),
                             (2, {"equivalent": 1, "outside-domain": 1}, "approved"))
            first = next(row for row in sweep["survivors"] if row["class"] == "equivalent")
            other = next(row for row in sweep["survivors"] if row["class"] == "outside-domain")
            self.assertEqual((first["kind"], first["approval"]["by"]), ("instruction", "claude-integrator"))
            self.assertEqual((other["kind"], other["limit"]), ("immediate", "arg1"))
            self.assertNotEqual(other["approval"], "pending")
            self.assertIn("every pinned caller extends a3", other["limit_text"])
            # without that review the same survivor is pending
            survivor_rules = sys.modules["oracle.survivors"]
            identity = [receipt["archive_sha256"], receipt["member"], receipt["section"], receipt["offset"]]
            with tempfile.TemporaryDirectory() as empty:
                self.assertEqual(survivor_rules.approval(identity, first, path=Path(empty) / "none.json"), "pending")
            self.assertIn("extui a3, a3, 0, 8", first["argument"])
            spec.survivors = {}
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("without a class", receipt["diagnostic"])
            self.assertIn("blt a8, a3", receipt["diagnostic"])
            spec.survivors = {**saved, 0x1c: dict(mutant="0c12", cls="equivalent", argument="x" * 60)}   # that mutant is caught
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("did not survive", receipt["diagnostic"])
        finally:
            spec.survivors = saved

    def test_held_fixture_grades_only_with_the_flag_and_records_fixture_held(self):
        """A held fixture (its only problem: survivors without a class) is graded with held=True / --held: every other
        preflight check still applies, the unclassified survivors are listed, and the grade records as fixture-held."""
        from oracle import targets
        import copy
        name = "coex_core_pti_set"
        ready = TARGETS[name]
        held = copy.copy(ready)
        held.survivors, held.held = {}, True             # its two classified survivors become unclassified ones
        source = Path(ready.smoke).read_text()
        del TARGETS[name]
        targets.HELD[name] = held
        try:
            with self.assertRaises(KeyError):            # refused without the flag
                self.grade(name, source)
            code_, receipt = self.grade(name, source, held=True)
            self.assertEqual((code_, receipt["outcome"], receipt["fixture_held"], receipt["evidence_ceiling"]),
                             (0, "accepted_held", True, "fixture-held"))
            self.assertEqual(len(receipt["unclassified_survivors"]), 2)
            self.assertEqual(receipt["mutation_sweep"]["unreviewed_survivors"], 2)
            self.assertIn("never strong", receipt["held_notice"])
            entry = ledger.entry_from_receipt(receipt, "x.c", "e.json", held.contract)
            self.assertEqual(entry["evidence_strength"], "fixture-held")
            self.assertIn(ledger.HELD, entry["strength_blockers"])
            self.assertEqual(len(entry["unclassified_survivors"]), 2)
            book = ledger.empty()
            book["entries"][name] = entry
            self.assertEqual(ledger.check(book), 1)
            for forged in (dict(evidence_strength="strong", strength_blockers=[]), dict(evidence_strength="single-engine")):
                book["entries"][name] = dict(entry, **forged)
                with self.assertRaises(ValueError, msg=str(forged)):
                    ledger.check(book)
            for forged in (dict(outcome="accepted"), dict(fixture_held=False, evidence_ceiling=None, outcome="accepted")):
                with self.assertRaises(ValueError, msg=str(forged)):      # a held grade relabelled as a plain one
                    ledger.entry_from_receipt(dict(receipt, **forged), "x.c", "e.json", held.contract)
            # a wrong answer is still rejected, and labelled held
            code_, receipt = self.grade(name, source.replace("pti > 15", "pti > 16"), held=True)
            self.assertEqual((code_, receipt["outcome"], receipt["fixture_held"]), (22, "behavior_failure", True))
            # every other preflight check stands: with too few cases a branch outcome is not taken
            saved_cases = held.cases
            held.cases = lambda: saved_cases()[:1]
            try:
                code_, receipt = self.grade(name, held=True)
            finally:
                held.cases = saved_cases
            self.assertEqual((code_, receipt["outcome"], receipt["fixture_held"]), (1, "infrastructure_failure", True))
            self.assertIn("not taken", receipt["diagnostic"])
        finally:
            del targets.HELD[name]
            TARGETS[name] = ready
        with self.assertRaises(KeyError):                 # --held on a ready fixture is refused
            self.grade(name, source, held=True)
        code_, receipt = self.grade(name, source)         # and without it nothing changed
        self.assertEqual((code_, receipt["outcome"]), (0, "accepted"))
        self.assertNotIn("fixture_held", receipt)
        self.assertNotEqual(ledger.entry_from_receipt(receipt, "x.c", "e.json", ready.contract)["evidence_strength"], "fixture-held")

    @need_archives
    def test_held_phy_fixtures_are_held_targets_only(self):
        from oracle import targets
        from oracle.families import phy_auto
        self.assertFalse(set(targets.HELD) & set(TARGETS))
        self.assertTrue(all(spec.held for spec in targets.HELD.values()))
        self.assertFalse(any(spec.held for spec in TARGETS.values()))
        for name in phy_auto.HELD_TARGETS:
            row = json.loads((phy_auto.SEARCHED / f"{name}.json").read_text())
            self.assertEqual((row["status"], bool(row["unclassified"])), (phy_auto.HELD_STATUS, True), name)
        if targets.HELD:
            name = sorted(targets.HELD)[0]
            with self.assertRaises(KeyError):
                verify.run(name)
            self.assertIn(name, packet.render(targets.HELD[name]))

    def test_return_domains_label_cases_and_limit_survivors(self):
        code_, receipt = self.grade("coex_core_release")
        self.assertEqual(code_, 0)
        self.assertIn("timer_index", receipt["domain_limits"])
        beyond = receipt["beyond_domain_cases"]
        self.assertTrue(beyond and all("coex_core_timer_idx_get returned" in reason for reason in beyond.values()))
        self.assertIn("0x1ff", " ".join(beyond.values()))
        code_, receipt = self.grade("coex_schm_status_bit_set")
        self.assertEqual(code_, 0)
        limited = [row for row in receipt["mutation_sweep"]["survivors"] if row["class"] == "outside-domain"]
        self.assertEqual({row["limit"] for row in limited}, {"loop_allowed_boolean"})
        self.assertTrue(all(row["limit_text"] == receipt["domain_limits"]["loop_allowed_boolean"] for row in limited))
        text = packet.render(TARGETS["coex_schm_status_bit_set"])
        self.assertIn("Domain limit (loop_allowed_boolean): coex_schm_is_loop_allowed returns 0 or 1", text)
        self.assertNotIn("Domain limit", packet.render(TARGETS["coex_core_timer_idx_get"]))
        self.assertIn("Domain limit (arg1): argument 1 (a3) is below 2^8", packet.render(TARGETS["coex_core_pti_set"]))
        spec = TARGETS["coex_schm_status_bit_set"]
        saved = dict(spec.return_domains)
        try:                # without the limit, the same mutants are killed by the out-of-range answers: the class would be stale
            spec.return_domains = {name: value for name, value in saved.items() if name != "coex_schm_is_loop_allowed"}
            spec.cases, cases = (lambda: saved_cases() + [dict(args=(1, 0x10), memory={"coex_schm_env+6": machine_u16(1)},
                                                                  returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [17, 1]}),
                                                             dict(args=(1, 0x10), memory={"coex_schm_env+6": machine_u16(1)},
                                                                  returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [0, 2]})]), spec.cases
            saved_cases = cases
            code_, receipt = self.grade(spec.name)
            self.assertEqual(code_, 1)
            self.assertIn("did not survive", receipt["diagnostic"])
        finally:
            spec.return_domains, spec.cases = saved, cases

    def test_string_results_and_static_names(self):
        own = '#include <stdint.h>\nconst char *coex_version_get(void)\n{\n    return "%s";\n}\n'
        text = catalog.members("libcoexist.a")["coexist_api.o"].section(".rodata.coex_version_str").data.rstrip(b"\0").decode()
        self.assertEqual(self.grade("coex_version_get", own % text)[0], 0)             # its own copy of the same text
        code_, receipt = self.grade("coex_version_get", own % (text + "x"))
        self.assertEqual((code_, receipt["diagnostic"]["key"]), (22, "ret"))
        named = ("#include <stdint.h>\nextern void (*s_set_lpclk_source_cb)(void);\n"
                 "void coex_wifi_register_update_lpclk_callback(void (*callback)(void))\n{\n    s_set_lpclk_source_cb = callback;\n}\n")
        self.assertEqual(self.grade("coex_wifi_register_update_lpclk_callback", named)[0], 0)   # the static's own name links
        self.assertEqual(TARGETS["coex_set_gpio_debug_cb"].arity(), 1)                 # commas inside a function-pointer type

    def test_searched_cases(self):
        cases = case_search.load("coex_schm_status_change")
        self.assertGreater(len(cases), 100)
        case = dict(args=(1, 2), memory={"coex_schm_env+6": b"\x01\x00", 0x100: b"ab"}, returns={"f": [1, 2]}, seed=3)
        self.assertEqual(case_search.decode(json.loads(json.dumps(case_search.encode(case)))), case)
        self.assertEqual(case_search.load("no_such_function"), [])

    def soundness(self, name):
        """Over every mutant of the gate for one body: a proof (in every domain, or under one of the fixture's
        domain limits) is only ever found for a mutant the cases do not catch.  Returns the proven identities."""
        spec = TARGETS[name]
        code_, receipt = self.grade(name, engine_names=["xtemu"])
        self.assertIn("mutation_sweep", receipt, f"{name}: {receipt.get('diagnostic')}")
        survived = {(int(row["offset"], 16), row["replacement"]) for row in receipt["mutation_sweep"]["survivors"]}
        with tempfile.TemporaryDirectory() as work:
            built = build.build(Path(work), spec)
            image = built.retail
            body, entry = image.body(), image.entry
            literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
            indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
            limits = [({2 + position: (1 << bits) - 1}, None) for position, (kind, bits) in spec.arg_domains.items() if kind == "z"]
            limits += [(None, calls) for calls in sweep.call_domains(spec, built, image).values()]
            proven = set()
            for mutation in sweep.mutations(spec, image):
                key = (mutation["at"], mutation["key"])
                for ones, calls in [(None, None)] + limits:
                    proof = equiv.prove_mutation(body, entry, mutation, literal, indirect, not spec.void, ones, calls)
                    if proof:
                        self.assertIn(key, survived, f"{name}: proved a mutant the cases catch: {mutation['was']} -> {mutation['now']}")
                        self.assertRegex(proof, r"^Rule R[123] \(")
                        if ones is None and calls is None:
                            proven.add((mutation["kind"],) + key)
        return proven

    def test_mechanical_equivalence_proofs_are_sound_on_the_pilot(self):
        """equiv must never prove a mutant the cases catch, and must re-derive these approved survivors."""
        expected = {"coex_hw_timer_set": {0x1b, 0x49, 0x64}, "coex_core_pti_set": {0xd}, "hal_set_extern_pti": {0x39, 0x4f, 0x64, 0x85, 0xa3, 0xbe},
                    "coex_schm_status_bit_clear": set(), "coex_schm_change_phase": {0x2e, 0x7f}, "coex_core_lock": set()}
        for name, proven_offsets in expected.items():
            proven = self.soundness(name)
            self.assertEqual({offset for kind, offset, _ in proven if kind == "instruction"}, proven_offsets, name)
        for name in ("ant_bttx_cfg", "phy_set_tsens_power", "txcal_debuge_mode", "get_iq_value", "rom_index_to_txbbgain", "phy_fft_scale_force"):
            self.soundness(name)                     # libphy: argument domains, callee result domains, literals, table bytes

    def test_equiv_on_every_pilot_mutant(self):
        """The full standing check (integrator rule): over every automatic mutant of the 97 libcoexist bodies, equiv.prove
        proves NONE of the 2,308 the cases catch, and re-derives the recorded number of the 50 approved survivors.
        Which mutants survive is read from the committed, approved pilot receipts."""
        evidence = layout.HERE / "evidence" / "pilot-coexist-01" / "preflight"
        caught = wrongly = proven = survivors_total = 0
        for path in sorted(evidence.glob("*.json")):
            receipt = json.loads(path.read_text())
            spec = TARGETS[receipt["function"]]
            if spec.mutation:                     # the three libphy regression bodies use one pinned mutation
                continue
            survived = {(int(row["offset"], 16), row["replacement"]) for row in receipt["mutation_sweep"]["survivors"]}
            survivors_total += len(survived)
            with tempfile.TemporaryDirectory() as work:
                image = build.build(Path(work), spec).retail
            body, entry = image.body(), image.entry
            literal = lambda address, image=image: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
            indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
            for mutation in insn.mutations(body):
                mutant = insn.decode_at(bytes.fromhex(mutation["replacement"]) + b"\0\0", 0, mutation["pc"])
                proof = equiv.prove(body, entry, mutation["pc"], mutant, literal, indirect)
                if (mutation["pc"] - entry, mutation["replacement"]) in survived:
                    proven += bool(proof)
                else:
                    caught += 1
                    wrongly += bool(proof)
        self.assertEqual((caught, wrongly, survivors_total), (2308, 0, 50))
        self.assertEqual(proven, EQUIV_REDERIVED)

    def gate_soundness(self, directory):
        """Over every mutant of the gate for the bodies with a receipt in `directory`: how many the cases catch, and
        for how many of those a rule (R1 to R5, in every domain or under a domain limit of the fixture) gives an argument."""
        caught = wrongly = known = 0
        tried = collections.Counter()
        for path in sorted((layout.HERE / "evidence" / directory / "preflight").glob("*.json")):
            receipt = json.loads(path.read_text())
            spec = TARGETS.get(receipt["function"]) or HELD[receipt["function"]]      # s3-oracle-fix: some are held now
            if spec.mutation:
                continue
            survived = {(int(row["offset"], 16), row["replacement"]) for row in receipt["mutation_sweep"]["survivors"]}
            with tempfile.TemporaryDirectory() as work:
                built = build.build(Path(work), spec)
                image = built.retail
                body, entry = image.body(), image.entry
                literal = lambda address, image=image: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
                indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
                limits = [({2 + position: (1 << bits) - 1}, None) for position, (kind, bits) in spec.arg_domains.items() if kind == "z"]
                limits += [(None, calls) for calls in sweep.call_domains(spec, built, image).values()]
                outgoing = sweep.outgoing_bytes(spec, built, image)
                known += outgoing is not None
                for mutation in sweep.mutations(spec, image):
                    tried[mutation["kind"]] += 1
                    if (mutation["at"], mutation["key"]) in survived:
                        continue
                    caught += 1
                    wrongly += any(equiv.prove_mutation(body, entry, mutation, literal, indirect, not spec.void, ones, calls, outgoing)
                                   for ones, calls in [(None, None)] + limits)
        self.assertEqual(set(tried), set(sweep.KINDS))
        self.assertGreater(known, 20)                 # bodies whose outgoing-argument area is known: R5 can apply there
        return caught, wrongly

    def test_equiv_on_every_mutant_of_the_extended_gate(self):
        """The standing check for the extended gate and for rules R1 to R5: no argument is found for any mutant of the
        97 libcoexist bodies that the cases catch.  Which mutants survive is read from the receipts of pilot-coexist-02."""
        caught, wrongly = self.gate_soundness("pilot-coexist-02")
        self.assertEqual(wrongly, 0)
        self.assertGreater(caught, 14000)

    def test_equiv_on_every_mutant_of_the_extended_gate_libphy(self):
        """The same over the libphy bodies with a receipt in pilot-libphy-03."""
        caught, wrongly = self.gate_soundness("pilot-libphy-03")
        self.assertEqual(wrongly, 0)
        self.assertGreater(caught, 26000)

    def test_only_call8_is_modelled(self):
        """A body with any other call is never proven, and the dataflows know nothing after such a call."""
        at = 0x40380000
        code4 = bytes.fromhex("364100" "0c16" "d00800" "0c06" "1df0")     # entry a1, 32; movi.n a6, 1; callx4 a8; movi.n a6, 0; retw.n
        code8 = bytes.fromhex("364100" "0c16" "e00800" "0c06" "1df0")     # the same with callx8
        body4, body8 = insn.sweep(code4, at, at, at + len(code4)), insn.sweep(code8, at, at, at + len(code8))
        self.assertEqual([one.name for one in body4], ["entry", "movi.n", "callx4", "movi.n", "retw.n"])
        self.assertEqual(body8[2].name, "callx8")
        mutant = insn.decode_at(bytes.fromhex("0c26") + b"\0\0", 0, body4[1].pc)                 # movi.n a6, 2
        literal = lambda address: 0
        # under callx8, a6 is the caller's own register and is rewritten after the call: equivalent.  Under callx4 it
        # is the callee's first argument, and the old model (every call a call8) would have proven it as well.
        self.assertRegex(equiv.prove(body8, at, body8[1].pc, mutant, literal), r"^Rule R3 ")
        self.assertIsNone(equiv.prove(body4, at, body4[1].pc, mutant, literal))
        self.assertIsNone(equiv.prove_range(body4, at, body4[1].pc, mutant, literal))
        self.assertIsNone(equiv.prove_literal(body4, at, [], 1, 2, literal))
        after4, after8 = body4[3].pc, body8[3].pc
        self.assertEqual(equiv.possible_ones(body4, at, literal, (), {2: 0xFF})[after4][2], 0xFFFFFFFF)
        self.assertEqual(equiv.possible_ones(body8, at, literal, (), {2: 0xFF})[after8][2], 0xFF)
        self.assertEqual((equiv.certain_ones(body4, at, literal)[after4][6], equiv.certain_ones(body8, at, literal)[after8][6]), (0, 1))
        self.assertEqual((equiv.ranges(body4, at, literal)[after4][6], equiv.ranges(body8, at, literal)[after8][6]), (equiv.TOP, (1, 1)))
        result4 = insn.sweep(bytes.fromhex("364100" "0c12" "d00800" "1df0"), at, at, at + 10)    # movi.n a2, 1; callx4 a8; retw.n
        result8 = insn.sweep(bytes.fromhex("364100" "0c12" "e00800" "1df0"), at, at, at + 10)
        self.assertEqual((rom._mask_of(result4, at, literal), rom._mask_of(result8, at, literal)), (0xFFFFFFFF, 1))
        # every call in the pinned archives is a call8 or callx8, so no argument made so far rested on the old model
        others = collections.Counter(one.name for body in catalog.load()["bodies"] for one in catalog.instructions(body)
                                     if one.name in insn.CALLS and one.name not in equiv.CALL8)
        self.assertEqual(others, collections.Counter())

    def test_range_rule_proves_a_planted_loop_counter(self):
        """R4: the poll counter of wait_rfpll_cal_end is 1..100 where it is truncated to a byte."""
        name = "wait_rfpll_cal_end"
        spec = phy_prepare.make_spec(name, phy_prepare.derive(name), [])
        with tempfile.TemporaryDirectory() as work:
            image = build.build(Path(work), spec).retail
            body, entry = image.body(), image.entry
            literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
            known = equiv.ranges(body, entry, literal)
            self.assertEqual((known[entry + 0x5][2], known[entry + 0x37][2]), ((0, 99), (1, 100)))
            proofs = {mutation["now"]: equiv.prove_mutation(body, entry, mutation, literal)
                      for mutation in sweep.mutations(spec, image, ("immediate",)) if mutation["at"] == 0x37}
        self.assertEqual(set(proofs), {"extui a2, a2, 1, 8", "extui a2, a2, 0, 7", "extui a2, a2, 0, 9"})
        self.assertIsNone(proofs["extui a2, a2, 1, 8"])                    # shifting the counter is not equivalent
        for text in ("extui a2, a2, 0, 7", "extui a2, a2, 0, 9"):
            self.assertRegex(proofs[text], r"^Rule R4 \(same-over-range\)\. Facts: before the instruction a2 in \[0x1, 0x64\]")
        self.assertIn("R4", equiv.RULES)
        # loop and loopnez differ only for a count of 0: get_max_power loops 13 times
        spec = TARGETS["get_max_power"]
        with tempfile.TemporaryDirectory() as work:
            image = build.build(Path(work), spec).retail
            body, entry = image.body(), image.entry
            literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
            loops = [equiv.prove_mutation(body, entry, mutation, literal) for mutation in sweep.mutations(spec, image, ("instruction",))
                     if mutation["now"].startswith("loopnez")]
        self.assertEqual(len(loops), 1)
        self.assertRegex(loops[0], r"^Rule R4 \(same-over-range\)\. Facts: before the instruction a9 in \[0xd, 0xd\]")
        # the evaluator the rule runs both instructions with
        values = {register: 0 for register in range(16)}
        values[2] = 0x1FF
        one = lambda raw: insn.decode_at(bytes.fromhex(raw) + b"\0\0", 0, 0)
        self.assertEqual(equiv.evaluate(one("202084"), values), ("write", 2, 0x1FF))             # extui a2, a2, 0, 9
        self.assertEqual(equiv.evaluate(one("202074"), values), ("write", 2, 0xFF))              # extui a2, a2, 0, 8
        self.assertIsNone(equiv.evaluate(one("e00800"), values))                                # a call is never run

    def test_loop_clause_is_loop_against_loopnez_only_and_labelled_r4_loop(self):
        """R4's loop clause: loop and loopnez with a count of 13 are the same; no pairing with loopgtz is proven
        (it also skips for a count with bit 31 set, and the intervals are unsigned).  Sheets count it as R4-loop."""
        at = 0x40380000
        literal = lambda address: 0
        forms = {"loop": "768902", "loopnez": "769902", "loopgtz": "76a902"}

        def body(name, count="0cd9"):                                       # entry a1, 32; movi.n a9, 13; <loop> a9, end; addi.n a2, a2, 1; retw.n
            raw = bytes.fromhex("364100" + count + forms[name] + "1b22" "1df0")
            return insn.sweep(raw, at, at, at + len(raw))
        proofs = {}
        for retail in forms:
            code_ = body(retail)
            self.assertEqual([one.name for one in code_], ["entry", "movi.n", retail, "addi.n", "retw.n"])
            self.assertEqual(equiv.ranges(code_, at, literal)[at + 5][9], (13, 13))
            for other in forms:
                if other != retail:
                    mutant = insn.decode_at(bytes.fromhex(forms[other]) + b"\0\0", 0, at + 5)
                    self.assertEqual(mutant.name, other)
                    proofs[retail, other] = equiv.prove(code_, at, at + 5, mutant, literal)
        self.assertEqual({pair for pair, proof in proofs.items() if proof}, {("loop", "loopnez"), ("loopnez", "loop")})
        for pair in (("loop", "loopgtz"), ("loopgtz", "loop"), ("loopnez", "loopgtz"), ("loopgtz", "loopnez")):
            self.assertIsNone(proofs[pair], pair)
        text = proofs["loop", "loopnez"]
        self.assertRegex(text, r"^Rule R4 \(same-over-range\)\. Facts: before the instruction a9 in \[0xd, 0xd\]")
        self.assertIn(equiv.LOOP_CLAUSE, text)
        # a count that may be 0 is not proven either way
        zero = body("loop", "0c09")                                         # movi.n a9, 0
        self.assertIsNone(equiv.prove(zero, at, at + 5, insn.decode_at(bytes.fromhex(forms["loopnez"]) + b"\0\0", 0, at + 5), literal))
        # the label: R4-loop for this clause, R4 for the rest of R4, the rule itself for the others, None for a hand-written argument
        self.assertEqual(equiv.rule_of(text), "R4-loop")
        self.assertEqual(equiv.rule_of("With the possible ones of a2 as the domain limit allows (0xff): " + text), "R4-loop")
        self.assertEqual(equiv.rule_of("Rule R4 (same-over-range). Facts: before the instruction a2 in [0x1, 0x64] (interval dataflow); for each "
                                       "of the 100 combination(s) of those values `extui a2, a2, 0, 8` and `extui a2, a2, 0, 9` write the same "
                                       "value to the same register."), "R4")
        self.assertEqual(equiv.rule_of("Rule R3 (differing-bits-die). Facts: the two constants differ in bits 0x3 of a6."), "R3")
        self.assertIsNone(equiv.rule_of("a3 was zero-extended from 8 bits, so both compares agree"))
        self.assertNotIn("R4-loop", equiv.RULES)                             # a label of R4's clause, not another rule
        # the sheet and the pilot's statistics count it apart, without touching the argument an approval is bound to
        row = dict(SurvivorGate.ROW, **{"class": "equivalent"}, argument=text, approval="pending", kind="instruction")
        other = dict(row, replacement="273822", argument="Rule R3 (differing-bits-die). Facts: the two constants differ in bits 0x3 of a6.",
                     approval=dict(by="integrator", at="2026-12-04T00:00:00+00:00"))
        receipt = dict(function="f", mutation_sweep=dict(tried=2, caught=0, survivors=[row, other]))
        self.assertEqual(survivors.rule_counts([receipt]), {"R3": (1, 0), "R4-loop": (1, 1)})
        sheet = survivors.review([receipt])
        self.assertIn("| R4-loop same-over-range, loop/loopnez clause | 1 | 1 |", sheet)
        self.assertIn("| R4 same-over-range | 0 | 0 |", sheet)
        self.assertIn("| (a) equivalent | R4-loop | Rule R4 (same-over-range).", sheet)

    def test_frame_dataflow_follows_copies_of_the_stack_pointer(self):
        """equiv.frame: which registers may hold a frame address, what escapes, and which frame bytes are accessed."""
        at = 0x40380000

        def facts(*pieces):
            raw = bytes.fromhex("364100" + "".join(pieces) + "1df0")                       # entry a1, 32; ...; retw.n
            body = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in body))
            return equiv.frame(body, at), [one.text for one in body[1:-1]], body
        plain, text, body = facts("8901", "9811")                                         # s32i.n a8, a1, 0; l32i.n a9, a1, 4
        self.assertEqual(text, ["s32i.n a8, a1, 0", "l32i.n a9, a1, 4"])
        self.assertEqual((plain["size"], plain["fixed"], plain["escapes"], plain["unknown"]), (32, True, [], []))
        self.assertEqual((list(plain["stores"].values()), list(plain["loads"].values())), ([(frozenset({0}), 4)], [(frozenset({4}), 4)]))
        self.assertEqual(equiv.incoming_stack_words(body, at), 0)
        copied, text, body = facts("a2c108", "981a")                                      # addi a10, a1, 8; l32i.n a9, a10, 4
        self.assertEqual(text, ["addi a10, a1, 8", "l32i.n a9, a10, 4"])
        self.assertEqual((copied["escapes"], list(copied["loads"].values())), ([], [(frozenset({12}), 4)]))          # a1 + 8 + 4
        passed, text, _ = facts("a2c108", "e00800")                                       # addi a10, a1, 8; callx8 a8
        self.assertEqual([how for _, how in passed["escapes"]], ["passed in a10"])
        stored, text, _ = facts("a2c108", "a902")                                         # addi a10, a1, 8; s32i.n a10, a2, 0
        self.assertEqual((text[-1], [how for _, how in stored["escapes"]]), ("s32i.n a10, a2, 0", ["stored"]))
        returned, text, _ = facts("22c108")                                               # addi a2, a1, 8
        self.assertEqual((text, [how for _, how in returned["escapes"]]), (["addi a2, a1, 8"], ["returned in a2"]))
        direct, text, _ = facts("1902")                                                   # s32i.n a1, a2, 0: the stack pointer itself
        self.assertEqual((text, [how for _, how in direct["escapes"]]), (["s32i.n a1, a2, 0"], ["stored"]))
        indexed, text, body = facts("9a81", "220800")                                     # add.n a8, a1, a9; l8ui a2, a8, 0
        self.assertEqual(text, ["add.n a8, a1, a9", "l8ui a2, a8, 0"])
        self.assertEqual(list(indexed["loads"].values()), [(equiv.ANY, 1)])                # an indexed frame access: any byte
        self.assertIsNone(equiv.incoming_stack_words(body, at))
        moved, _, body = facts("12c1f0")                                                  # addi a1, a1, -16
        self.assertFalse(moved["fixed"])
        self.assertIsNone(equiv.incoming_stack_words(body, at))
        above, text, body = facts("8891", "9821")                                         # l32i.n a8, a1, 36; l32i.n a9, a1, 8
        self.assertEqual((text[0], equiv.incoming_stack_words(body, at)), ("l32i.n a8, a1, 36", 2))                  # the second stack argument
        other, _, body = facts("d00800")                                                  # callx4 a8: not modelled
        self.assertTrue(other["unknown"])
        self.assertIsNone(equiv.incoming_stack_words(body, at))
        # R5 on a leaf with a 64-byte frame (locals [0, 32)): another width or slot of a dead store, never the save areas
        raw = bytes.fromhex("368100" "826100" "1df0")                                     # entry a1, 64; s32i a8, a1, 0; retw.n
        leaf = insn.sweep(raw, at, at, at + len(raw))
        self.assertEqual([one.text for one in leaf], ["entry a1, 64", "s32i a8, a1, 0", "retw.n"])
        proofs = {}
        for replacement in ("825100", "824103", "926100", "826107", "826108", "82610f", "826110", "8901", "822100", "826200"):
            mutant = insn.decode_at(bytes.fromhex(replacement) + b"\0\0", 0, at + 3)
            proofs[mutant.text] = equiv.prove(leaf, at, at + 3, mutant, lambda address: 0)
        self.assertEqual({text for text, proof in proofs.items() if proof},
                         {"s16i a8, a1, 0", "s8i a8, a1, 3", "s32i a9, a1, 0", "s32i a8, a1, 28", "l32i a8, a1, 0"})   # a8 dies at the return
        self.assertEqual({text for text, proof in proofs.items() if not proof},
                         {"s32i a8, a1, 32", "s32i a8, a1, 60", "s32i a8, a1, 64", "s32i.n a8, a1, 0", "s32i a8, a2, 0"})
        self.assertRegex(proofs["s16i a8, a1, 0"], r"differ in the frame bytes \[0x0, 0x2\), \[0x0, 0x4\) they store; the body makes no call")

    def test_r4_loop_clause_bounds_an_induction_register(self):
        """Round 10 (2a's conditions).  A register stepped by one addi/addi.n of a constant in the body of a
        zero-overhead loop whose count interval is known lies in init + step * [0, count - 1] up to its addi, and in
        init + step * [0, count] after it and on every exit; no fact where any condition fails."""
        at = 0x40380000
        nothing = lambda address: None

        def run(hexed):
            raw = bytes.fromhex(hexed)
            body = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in body))
            known = equiv.ranges(body, at, nothing)
            a3 = lambda offset: known[at + offset][3] if at + offset in known else None
            return a3, [one.text for one in body], body, known
        # planted positive: movi.n a3, 0; movi.n a4, 8; loop a4; add.n a5, a1, a3; l8ui a5, a5, 0; addi.n a3, a3, 1
        a3, text, body, _ = run("3641000c030c847684063a515205001b332d031df0")
        self.assertEqual(text[3:7], ["loop a4, 0x40380011", "add.n a5, a1, a3", "l8ui a5, a5, 0", "addi.n a3, a3, 1"])
        self.assertEqual((a3(0xa), a3(0xf), a3(0x11)), ((0, 7), (0, 7), (0, 8)))                 # use, addi, after the body
        self.assertEqual(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing), 0)
        # an early exit (beqz a5 past the end) only shortens the run: the same bounds
        a3, text, _, _ = run("3641000c030c847684093a515205001635001b332d036d031df0")
        self.assertEqual((text[6], a3(0xa), a3(0x12), a3(0x14), a3(0x16)), ("beqz a5, 0x40380016", (0, 7), (0, 7), (0, 8), (0, 8)))
        # nested: the inner count a6 is the outer branch loop's counter, [1, 4] at the loop on every outer pass
        a3, text, _, known = run("3641000c160c037686063a515205001b331b66b656ee1df0")
        self.assertEqual((text[3], text[-2], known[at + 7][6], a3(0xa), a3(0x11)),
                         ("loop a6, 0x40380011", "bltui a6, 5, 0x40380005", (1, 4), (0, 3), (0, 4)))
        # nested with an outer counter no branch bounds: the inner count is not known per pass, so no fact
        a3, text, body, _ = run("3641000c160c037686063a515205001b331b6656e2fe1df0")
        self.assertEqual((text[-2], a3(0xa)), ("bnez a2, 0x40380005", equiv.TOP))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))
        # the body writes the count register (addi.n a4, a4, -1): no fact
        a3, text, body, _ = run("3641000c030c847684083a515205000b441b332d031df0")
        self.assertEqual((text[6], a3(0xa), equiv.loop_facts(body, at)), ("addi.n a4, a4, -1", equiv.TOP, {}))
        # the step comes from a load (add.n a3, a3, a7 after l8ui a7, a2, 0): no fact, and the indexed frame read stays unknown
        a3, text, body, _ = run("3641000c030c847684093a51520500720200" "7a332d031df0")
        self.assertEqual((text[7], a3(0xa)), ("add.n a3, a3, a7", equiv.TOP))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))
        # a count in [0, 7]: loop runs 2^32 times at 0, so no fact; loopnez skips the body at 0 (the join with init);
        # loopgtz only with a count of 1 or more
        a3, text, _, _ = run("3641000c032040247684063a515205001b332d031df0")
        self.assertEqual((text[3], a3(0xb)), ("loop a4, 0x40380012", equiv.TOP))
        a3, text, _, _ = run("3641000c032040247694063a515205001b332d031df0")
        self.assertEqual((text[3], a3(0xb), a3(0x12)), ("loopnez a4, 0x40380012", (0, 6), (0, 7)))
        a3, text, _, _ = run("3641000c0320402476a4063a515205001b332d031df0")
        self.assertEqual((text[3], a3(0xb)), ("loopgtz a4, 0x40380012", equiv.TOP))
        a3, text, _, _ = run("3641000c030c8476a4063a515205001b332d031df0")
        self.assertEqual((text[3], a3(0xa), a3(0x11)), ("loopgtz a4, 0x40380011", (0, 7), (0, 8)))
        # a call in the body (callx8 a8 before the addi): no fact, a callee may change LCOUNT
        a3, text, body, _ = run("3641000c030c847684093a51520500e008001b332d031df0")
        self.assertEqual((text[6], a3(0xa), equiv.loop_facts(body, at)), ("callx8 a8", equiv.TOP, {}))
        # the value before the loop grows over an outer pass (mov.n a3, a6 with a6 in [0, 1]): [0, 1 + 7] at the use
        a3, text, _, _ = run("3641000c063d060c847684063a515205001b331b66b626ec1df0")
        self.assertEqual((text[2], a3(0xc), a3(0x13)), ("mov.n a3, a6", (0, 8), (0, 9)))
        # two addi of the induction register in one pass: no fact
        a3, text, body, _ = run("3641000c030c847684083a515205001b331b332d031df0")
        self.assertEqual((text[6:8], a3(0xa), equiv.loop_facts(body, at)[at + 7][4]), (["addi.n a3, a3, 1"] * 2, equiv.TOP, {}))
        # a branch back inside the body (bnez a2 to the addi): a pass is not one run of the addi, no fact
        a3, text, body, _ = run("3641000c030c847684093a515205001b3356a2ff2d031df0")
        self.assertEqual((text[7], a3(0xa), equiv.loop_facts(body, at)), ("bnez a2, 0x4038000f", equiv.TOP, {}))
        # a jump into the body from before the loop instruction (LCOUNT not set by it): no fact
        a3, text, body, _ = run("3641000c030c841672007684063a515205001b332d031df0")
        self.assertEqual((text[3], a3(0xd), equiv.loop_facts(body, at)), ("beqz a2, 0x40380012", equiv.TOP, {}))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))
        # padding after a jump inside the body (j over one byte): followed from the entry, the body has a fact;
        # a linear sweep decodes the padding as instructions, and then there is none
        raw = bytes.fromhex("3641000c030c8476840a3a51060000ff5205001b332d031df0")
        followed = insn.follow(raw, at, at, at + len(raw))
        self.assertEqual([one.text for one in followed][4:7], ["add.n a5, a1, a3", "j 0x40380010", "l8ui a5, a5, 0"])
        self.assertEqual(equiv.ranges(followed, at, nothing)[at + 0x10][3], (0, 7))
        swept = insn.sweep(raw, at, at, at + len(raw))
        self.assertEqual((equiv.loop_facts(swept, at), equiv.ranges(swept, at, nothing)[at + 0xa][3]), ({}, (0, 0)))
        # a frame pointer stepped by 4: 4 passes stay in a 32-byte frame, 9 passes reach past it
        _, text, body, _ = run("3641001081200c49768903a8084b882d0a1df0")
        self.assertEqual((text[3:5], equiv.frame_bounds(body, at, nothing)[at + 0xb]), (["loop a9, 0x4038000f", "l32i.n a10, a8, 0"], (0, 12)))
        self.assertEqual(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing), 0)
        _, _, body, _ = run("3641001081200c99768903a8084b882d0a1df0")
        self.assertEqual(equiv.frame_bounds(body, at, nothing)[at + 0xb], (0, 32))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))
        self.assertIn("loop clause", equiv.RULES["R4"][1])

    def test_r4_loop_clause_holds_when_a_pass_skips_the_addi(self):
        """Round 11 (2a).  A forward branch in the body that skips the induction register's addi on some passes only
        makes the register smaller than the bound: the register value and a frame pointer a1 + k (frame_bounds) keep
        the loop clause's bound.  A second writer of the register on the skipping path removes the fact."""
        at = 0x40380000
        nothing = lambda address: None

        def run(hexed):
            raw = bytes.fromhex(hexed)
            body = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in body))
            return body, [one.text for one in body], equiv.ranges(body, at, nothing)
        # register: movi.n a3, 0; movi.n a4, 8; loop a4; add.n a5, a1, a3; l8ui a5, a5, 0; beqz a5 over the addi; addi.n a3, a3, 1
        body, text, known = run("3641000c030c8476840b3a515205001615001b337d052d031df0")
        self.assertEqual(text[3:9], ["loop a4, 0x40380016", "add.n a5, a1, a3", "l8ui a5, a5, 0", "beqz a5, 0x40380014",
                                     "addi.n a3, a3, 1", "mov.n a7, a5"])
        self.assertEqual([known[at + offset][3] for offset in (0xa, 0x12, 0x14, 0x16)], [(0, 7), (0, 7), (0, 8), (0, 8)])
        self.assertEqual(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing), 0)
        # frame pointer: or a8, a1, a1; movi.n a9, 8; loop a9; l8ui a10, a8, 0; beqz a10 over the addi; addi.n a8, a8, 1
        body, text, _ = run("3641001081200c89768909a20800161a001b887d0a2d071df0")
        self.assertEqual(text[3:7], ["loop a9, 0x40380015", "l8ui a10, a8, 0", "beqz a10, 0x40380013", "addi.n a8, a8, 1"])
        self.assertEqual(equiv.frame_bounds(body, at, nothing), {at + 0xb: (0, 7)})
        self.assertEqual(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing), 0)
        # negatives: the skipping path writes the register too (addi.n a3, a3, 2 / addi.n a8, a8, 2): no fact
        body, text, known = run("3641000c030c847684103a515205001645001b334600002b337d052d031df0")
        self.assertEqual((text[7:10], equiv.loop_facts(body, at)[at + 7][4], known[at + 0xa][3]),
                         (["addi.n a3, a3, 1", "j 0x40380019", "addi.n a3, a3, 2"], {}, equiv.TOP))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))
        body, text, _ = run("3641001081200c8976890ea20800164a001b884600002b887d0a2d071df0")
        self.assertEqual((text[6:9], equiv.frame_bounds(body, at, nothing)), (["addi.n a8, a8, 1", "j 0x40380018", "addi.n a8, a8, 2"],
                                                                              {at + 0xb: equiv.ANY}))
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True, literal=nothing))

    def test_an_indexed_frame_access_counts_only_where_its_bound_stays_in_the_frame(self):
        """Round 9 (2a's ruling).  A callee that indexes its own frame gets a stack-word count only where the R4
        interval dataflow bounds every byte the indexed access can touch inside [a1, a1 + N) for `entry a1, N`;
        anything unbounded keeps the count unknown."""
        at = 0x40380000
        nothing = lambda address: None                  # no literal words in these bodies

        def words(pieces, entry="364100", **kw):        # entry a1, 32 unless given; ...; retw.n
            raw = bytes.fromhex(entry + "".join(pieces) + "1df0")
            body = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in body))
            return equiv.incoming_stack_words(body, at, **kw), [one.text for one in body[1:-1]], body
        # planted positive: a2 < 6 on both paths (bltui), so a1 + a2 reads one of the bytes [0, 6) of a 32-byte frame
        found, text, body = words(["b66201", "0c02", "2a81", "220800", "9891"], own_locals=True, literal=nothing)
        self.assertEqual(text, ["bltui a2, 6, 0x40380008", "movi.n a2, 0", "add.n a8, a1, a2", "l8ui a2, a8, 0", "l32i.n a9, a1, 36"])
        self.assertEqual(equiv.frame_bounds(body, at, nothing)[at + 10], (0, 5))
        self.assertEqual(found, 2)                                                       # the count from l32i.n a9, a1, 36
        self.assertIsNone(equiv.incoming_stack_words(body, at))                          # rule R5 keeps the strict form
        self.assertIsNone(equiv.incoming_stack_words(body, at, own_locals=True))         # no literal function: no intervals
        found, text, _ = words(["209024", "9a81", "220800"], own_locals=True, literal=nothing)
        self.assertEqual((text[0], found), ("extui a9, a2, 0, 3", 0))                    # [0, 7]
        # planted negative, unbounded: a9 is any value at entry
        found, text, _ = words(["9a81", "220800"], own_locals=True, literal=nothing)
        self.assertEqual((text, found), (["add.n a8, a1, a9", "l8ui a2, a8, 0"], None))
        # planted negative, the bound passes the frame: a1 + 8 + [0, 31] reaches byte 39 of a 32-byte frame ...
        exceeds = ["209044", "82c108", "9a88", "220800"]
        found, text, body = words(exceeds, own_locals=True, literal=nothing)
        self.assertEqual(text, ["extui a9, a2, 0, 5", "addi a8, a1, 8", "add.n a8, a8, a9", "l8ui a2, a8, 0"])
        self.assertEqual((equiv.frame_bounds(body, at, nothing)[at + 11], found), ((8, 39), None))
        self.assertEqual(words(exceeds, entry="368100", own_locals=True, literal=nothing)[0], 0)     # ... but not of a 64-byte one
        # a pointer advanced in a 4-pass loop: since round 10, R4's loop clause bounds it to [0, 4]
        found, text, _ = words(["0c49", "108120", "768904", "a20800", "1b88"], own_locals=True, literal=nothing)
        self.assertEqual((text[3:], found), (["l8ui a10, a8, 0", "addi.n a8, a8, 1"], 0))
        # ... and an index counted by an 8-pass loop (wr_rx_gain_mem's form) to [0, 7]
        found, text, _ = words(["0c03", "0c84", "768406", "3a51", "520500", "1b33"], own_locals=True, literal=nothing)
        self.assertEqual((text[3], found), ("add.n a5, a1, a3", 0))
        # the stack pointer moves (an alloca): unknown even with a bounded index
        found, _, _ = words(["12c1f0", "209024", "9a81", "220800"], own_locals=True, literal=nothing)
        self.assertIsNone(found)

    PLANTED = """/* COORDINATOR-AUTHORED TEST SOURCE (Claude, 2026-12-04): coex_core_pti_get with two planted dead frame
 * stores and a call8 chain nine frames deep between them.  Not a worker submission. */
#include <stdint.h>

extern uint8_t coex_pti_tab[43];

static __attribute__((noinline, noclone)) uint32_t deep(uint32_t n)
{
    volatile uint32_t keep = n;            /* keeps a frame, and the sum after the call stops tail recursion */
    if (n == 0)
        return 0;
    return deep(n - 1) + keep;
}

int coex_core_pti_get(uint32_t event, uint8_t *pti)
{
    volatile uint32_t dead;                /* written, never read, address never taken */
    dead = event;                          /* before the chain: every older window is spilled after this store */
    if (deep(9) != 45)
        return 0x101;
    dead = event + 1;                      /* after the chain: the older frames are in their save areas now */
    if (pti == 0)
        return 0x102;
    *pti = coex_pti_tab[event];
    return 0;
}
"""
    LAYOUT = """/* COORDINATOR-AUTHORED TEST SOURCE (Claude, 2026-12-04): where GCC puts stack arguments and locals. */
extern int eight(int, int, int, int, int, int, int, int);

int takes_eight(int a, int b, int c, int d, int e, int f, int g, int h)
{
    return a + g + h;
}

int caller(int x)
{
    volatile int local[2];
    local[0] = x;
    local[1] = x + 2;
    return eight(1, 2, 3, 4, 5, 6, x, x + 1) + local[0];
}
"""

    @need_tools
    def test_dead_frame_store_rule_on_a_planted_store_and_under_forced_spills(self):
        """R5.  A planted dead store in the function's own locals: a mutant of it is proven only where the rule's
        conditions hold, and the proven mutants change nothing in the clean, deep and forced passes.  A call8 chain
        nine frames deep runs between the two planted stores, so every older window, and the planted frame's own,
        is spilled and filled again: no spill or fill touches the slot, and what the store wrote is still there."""
        spec = TARGETS["coex_core_pti_get"]
        engine = engines.get("xtemu")
        literal_of = lambda image: (lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little"))
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "planted.c"
            source.write_text(self.PLANTED)
            built = build.build(Path(work), spec, source)
            image = built.candidate
            body, entry, literal = image.body(), image.entry, literal_of(image)
            facts = equiv.frame(body, entry)
            self.assertEqual((facts["size"], facts["fixed"], facts["escapes"], facts["loads"], facts["unknown"]), (48, True, [], {}, []))
            stores = sorted(facts["stores"])
            self.assertEqual([(by.text, facts["stores"][by.pc]) for by in body if by.pc in facts["stores"]],
                             [("s32i.n a2, a1, 0", (frozenset({0}), 4)), ("s32i.n a8, a1, 0", (frozenset({0}), 4))])
            first, second = stores
            # the callee of the planted function is its own static function: one register argument, no stack words
            lo, size, _ = image.symbols["deep"]
            deep = image.instructions(lo, lo + size)
            self.assertEqual(equiv.incoming_stack_words(deep, lo), 0)
            self.assertIsNone(sweep.outgoing_bytes(spec, built, image))                    # not a callee the fixture resolves: unknown

            def prove(pc, raw, outgoing=0):
                mutant = insn.decode_at(bytes.fromhex(raw) + b"\0\0", 0, pc)
                return mutant.text, equiv.prove(body, entry, pc, mutant, literal, (), True, None, None, outgoing)
            proven = {}
            for pc, register in ((first, 2), (second, 8)):
                # another value register, another slot of the locals [0, 16): all dead
                for raw in ("3901", f"{register:x}911", f"{register:x}921", f"{register:x}931"):
                    text, proof = prove(pc, raw)
                    self.assertRegex(proof or "", r"^Rule R5 \(dead-frame-store\)\. Facts: `entry a1, 48`", (hex(pc - entry), text))
                    self.assertIn("the save areas are [0x10, 0x30)", proof)
                    proven[pc, raw] = text
                # the save areas [16, 48), the caller's frame, an unknown or larger outgoing-argument area, another base
                for raw in (f"{register:x}941", f"{register:x}971", f"{register:x}981", f"{register:x}9b1", f"{register:x}9c1"):
                    text, proof = prove(pc, raw)
                    self.assertIsNone(proof, (hex(pc - entry), text))
                self.assertIsNone(prove(pc, "3901", None)[1])
                self.assertIsNone(prove(pc, "3901", 4)[1])
                self.assertIsNone(prove(pc, f"{register:x}903")[1])                         # s32i.n aX, a3, 0: not the frame
                self.assertIsNone(prove(pc, "1901")[1])                                    # s32i.n a1, a1, 0: stores the stack pointer
            self.assertEqual([proven[first, raw] for raw in ("3901", "2911", "2921", "2931")],
                             ["s32i.n a3, a1, 0", "s32i.n a2, a1, 4", "s32i.n a2, a1, 8", "s32i.n a2, a1, 12"])
            self.assertEqual((prove(first, "2941")[0], prove(first, "2981")[0], prove(first, "29c1")[0]),
                             ("s32i.n a2, a1, 16", "s32i.n a2, a1, 32", "s32i.n a2, a1, 48"))
            self.assertEqual(prove(first, "225100"), ("s16i a2, a1, 0", None))             # three bytes for two: not a replacement in place
            # the store turned into a load: a2 is read afterwards (not proven); a9 dies at the call (proven)
            self.assertEqual(prove(first, "2801"), ("l32i.n a2, a1, 0", None))
            text, proof = prove(first, "9801")
            self.assertEqual(text, "l32i.n a9, a1, 0")
            self.assertRegex(proof, r"^Rule R5 .* a9, which only the load form writes, differs in every bit; followed along every path")
            self.assertEqual(equiv.rule_of(proof), "R5")
            # with a load of the slot anywhere after the store the rule gives nothing: plant one in a copy of the body
            raw = bytearray(image.text[entry - image.text_base:entry - image.text_base + image.size])
            at = next(one for one in body if one.text == "mov.n a2, a8")                    # two bytes: l32i.n a9, a1, 0 fits
            raw[at.pc - entry:at.pc - entry + 2] = bytes.fromhex("9801")
            read = insn.sweep(bytes(raw), entry, entry, entry + len(raw))
            self.assertEqual(next(one.text for one in read if one.pc == at.pc), "l32i.n a9, a1, 0")
            for pc in (first, second):
                self.assertIsNone(equiv.prove(read, entry, pc, insn.decode_at(bytes.fromhex("3901") + b"\0\0", 0, pc), literal, (), True, None, None, 0))
            self.assertIsNone(equiv.prove(read, entry, first, insn.decode_at(bytes.fromhex("2921") + b"\0\0", 0, first), literal, (), True, None, None, 0))
            wide = bytearray(raw)                                                         # a byte load of the slot's last byte reads it too
            wide[at.pc - entry:at.pc - entry + 2] = bytes.fromhex("0c09")                  # (keep the length: movi.n a9, 0)
            self.assertIsNotNone(equiv.prove(insn.sweep(bytes(wide), entry, entry, entry + len(wide)), entry, first,
                                             insn.decode_at(bytes.fromhex("3901") + b"\0\0", 0, first), literal, (), True, None, None, 0))

            # ---- the passes: proven mutants change nothing; spills and fills never touch the locals
            runner = machine.Machine(built, "candidate", engine, spec)
            xt = runner.xt
            touched = []                               # (address, size, "store" or "load") of every access a spill or fill makes
            real_store, real_load = xt.store, xt.load

            def store(address, size, value, hooked=True):
                if not hooked:
                    touched.append((address, size, "store"))
                return real_store(address, size, value, hooked)

            def load(address, size, hooked=True):
                if not hooked:
                    touched.append((address, size, "load"))
                return real_load(address, size, hooked)
            xt.store, xt.load = store, load
            cases = [case for case in spec.cases() if not case.get("beyond_domain")][:3]
            self.assertTrue(cases)
            passes = [("clean", None), ("deep", None), ("forced", None)] + [("forced", step) for step in (2, 4, 6, 40, 100, 160)]
            base, slot_seen = {}, {}
            for index, case in enumerate(cases):
                for mode, preempt in passes:
                    del touched[:]
                    seen = machine.observe(runner, case, index, mode, preempt)
                    self.assertNotIn("fault", seen, (mode, preempt))
                    base[index, mode, preempt] = machine.digest(seen)
                    frame = (layout.SP0 if mode == "clean" else layout.SPD) - 48
                    spilled = {address + i for address, size, kind in touched if kind == "store" for i in range(size)}
                    filled = {address + i for address, size, kind in touched if kind == "load" for i in range(size)}
                    locals_ = set(range(frame, frame + 16))
                    self.assertFalse(spilled & locals_, (mode, preempt))                  # no spill clobbers the locals
                    self.assertFalse(filled & locals_, (mode, preempt))                   # no fill reads them
                    if mode != "clean":
                        # the positive control: the planted frame's own a4..a7 went to its extra save area and the
                        # caller's caller's a0..a3 to its base save area, and both were read back
                        self.assertTrue(set(range(frame + 16, frame + 48)) <= spilled, (mode, preempt))
                        self.assertTrue(set(range(frame + 16, frame + 48)) <= filled, (mode, preempt))
                    event = runner.value(case["args"][0])
                    slot_seen[index, mode, preempt] = int.from_bytes(xt.mem_read(frame, 4), "little")
                    if seen.get("ret") == 0:
                        self.assertEqual(slot_seen[index, mode, preempt], (event + 1) & 0xFFFFFFFF)   # what the last store wrote
            self.assertTrue(any(seen == (runner.value(cases[i]["args"][0]) + 1) & 0xFFFFFFFF for (i, _, _), seen in slot_seen.items()))
            for (pc, raw), text in sorted(proven.items()) + [((first, "9801"), "l32i.n a9, a1, 0")]:
                original = bytes(image.text[pc - image.text_base:pc - image.text_base + len(bytes.fromhex(raw))])
                runner.mutation = (pc, original, bytes.fromhex(raw))
                for index, case in enumerate(cases):
                    for mode, preempt in passes:
                        self.assertEqual(machine.digest(machine.observe(runner, case, index, mode, preempt)), base[index, mode, preempt],
                                         (text, mode, preempt))
            # the negative control: the second store moved into the base save area damages the caller's caller's
            # saved registers, which are in memory once the chain has run, and the deep and forced passes see it
            original = bytes(image.text[second - image.text_base:second - image.text_base + 2])
            runner.mutation = (second, original, bytes.fromhex("8981"))                   # s32i.n a8, a1, 32
            damaged = {(mode, preempt): machine.observe(runner, cases[0], 0, mode, preempt) for mode, preempt in passes}
            runner.mutation = None
            self.assertEqual(machine.digest(damaged["clean", None]), base[0, "clean", None])      # nothing older is in memory in the clean pass
            self.assertIn("caller window not restored", damaged["deep", None].get("fault", ""))
            self.assertIn("caller window not restored", damaged["forced", None].get("fault", ""))

    REACH = """/* COORDINATOR-AUTHORED TEST SOURCE (Claude, 2026-12-04): what a callee can reach of the caller's frame.
 * Not coex_core_lock and not a worker submission: it only borrows that fixture's stubs. */
#include <stdint.h>

extern uint32_t coex_env[4];
extern void **g_coa_funcs_p;
#define in_isr() (((int (*)(void))g_coa_funcs_p[0x20 / 4])())
#define take_from_isr(m, w) (((int (*)(void *, int *))g_coa_funcs_p[0x10 / 4])((m), (w)))
#define yield_from_isr() (((void (*)(void))g_coa_funcs_p[0x04 / 4])())

int coex_core_lock(void)
{
    volatile uint32_t kept = coex_env[1];  /* a private slot: reloaded after the calls, its address never taken */
    int woken = 0;
    int isr;
ESCAPE
    isr = in_isr();                        /* a later call: it can change woken only if the address escaped */
    if (woken)
        yield_from_isr();
    return isr + (int)kept;
}
"""

    @need_tools
    def test_callee_modified_memory_is_what_the_callee_can_reach(self):
        """POKE trials of the memory search: a frame slot whose address the body passed to an earlier call, or
        stored, is changed through that pointer; a slot whose address never escapes gets no trial, though the body
        reloads it after the same calls; and a model cannot name the stack any other way."""
        spec = TARGETS["coex_core_lock"]
        engine = engines.get("xtemu")
        case = dict(memory={"coex_env": family_helpers.u32(0x3FC00200) + family_helpers.u32(7)},
                    returns={"coa_slot_0x20": 1, "coa_slot_0x10": 1, "coa_slot_0x4": 0})
        escapes = {"passed": "    (void)take_from_isr((void *)coex_env[0], &woken);    /* the address goes to an earlier call */",
                   "stored": "    coex_env[2] = (uint32_t)&woken;                      /* the address is stored in a global */",
                   "never": "    woken = (int)coex_env[3] & 1;                         /* the address goes nowhere */"}
        for how, line in escapes.items():
            with self.subTest(how), tempfile.TemporaryDirectory() as work:
                source = Path(work) / "reach.c"
                source.write_text(self.REACH.replace("ESCAPE", line))
                built = build.build(Path(work), spec, source)
                runner = machine.Machine(built, "candidate", engine, spec)
                reach = phy_prepare.Reach(runner)
                image = built.candidate
                facts = equiv.frame(image.body(), image.entry)
                seen = reach.observe(case, 0)
                self.assertNotIn("fault", seen)
                low, high = reach.bounds()
                self.assertEqual(high - low, facts["size"])
                # the body reloads frame slots after its calls in every variant: at least the private one
                loaded_after_calls = {address - low for address in reach.seen}
                self.assertTrue(loaded_after_calls, how)
                reachable = sorted(address - low for address in reach.frame)
                trials = [trial for trial in reach.trials(case, 192) if any(model[0] == "POKE" and isinstance(model[1], tuple)
                                                                           for models_ in trial.get("calls", {}).values() for model in models_)]
                if how == "never":
                    self.assertEqual((reachable, trials, reach.stored), ([], [], {}))
                    self.assertGreaterEqual(len(loaded_after_calls), 4)                   # the private slot was loaded after a call
                    # and no model can name it: an absolute stack address is not a key a callee has
                    private = min(reach.seen)
                    with self.assertRaisesRegex(ValueError, "only through an address the body gave away"):
                        machine.observe(runner, dict(case, calls={"coa_slot_0x20": [("POKE", private, b"\x01")]}), 0)
                    continue
                self.assertEqual(len(reachable), 4, (how, reachable))                       # the four bytes of woken
                self.assertTrue(set(reachable) < loaded_after_calls)                        # the private slot is loaded too, and is not among them
                self.assertEqual(len(trials), 32)                                           # one per bit
                keys = {model[1] for trial in trials for model in trial["calls"]["coa_slot_0x20"] if model[0] == "POKE"}
                if how == "passed":
                    self.assertEqual(keys, {("arg", "coa_slot_0x10", 0, 1, offset) for offset in range(4)})
                else:
                    word = runner.resolve("coex_env+8") - layout.ARENA
                    self.assertEqual(keys, {("at", word, offset) for offset in range(4)})
                    self.assertEqual(list(reach.stored.values()), [low + reachable[0]])
                # the trial does what the rule allows: the later callee changes woken through the escaped pointer
                calls = lambda seen: [call[0] for call in seen["calls"]]
                self.assertNotIn("coa_slot_0x4", calls(seen))                               # woken stayed 0: no yield
                flipped = next(trial for trial in trials if trial["calls"]["coa_slot_0x20"][-1][2] == b"\x01")
                changed = machine.observe(runner, flipped, 0)
                self.assertEqual(calls(changed)[-1], "coa_slot_0x4")                        # woken was changed inside in_isr()
                self.assertEqual(changed["ret"], seen["ret"])                               # the private slot kept its value
                # the stored round trip of a case keeps the key
                self.assertEqual(family_helpers.decode_exact(json.loads(json.dumps(family_helpers.encode_exact(flipped)))), flipped)
        # the model itself: an "arg" key needs a declared stack pointer and a call that was made
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "reach.c"
            source.write_text(self.REACH.replace("ESCAPE", escapes["passed"]))
            built = build.build(Path(work), spec, source)
            runner = machine.Machine(built, "candidate", engine, spec)
            plain = machine.observe(runner, case, 0)
            for key in (("arg", "coa_slot_0x10", 0, 0, 0), ("arg", "coa_slot_0x20", 0, 0, 0)):      # the mutex handle; no such argument
                with self.assertRaisesRegex(ValueError, "not a pointer into the caller's memory"):
                    machine.observe(runner, dict(case, calls={"coa_slot_0x20": [("POKE", key, b"\x01")]}), 0)
            later = dict(case, calls={"coa_slot_0x20": [("POKE", ("arg", "coa_slot_0x10", 1, 1, 0), b"\x01")]})   # a second take is never made
            self.assertEqual(machine.digest(machine.observe(runner, later, 0)), machine.digest(plain))

    @need_tools
    def test_gcc_frame_layout_puts_stack_arguments_below_the_locals(self):
        """The frame layout rule R5 relies on, as the pinned toolchain produces it: arguments past the sixth at
        a1 + 0, locals above them, the top 32 bytes untouched; the callee finds them just above its own frame."""
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / "layout.c").write_text(self.LAYOUT)
            done = subprocess.run([str(layout.tool("gcc")), *layout.CFLAGS, "-c", "layout.c", "-o", "layout.o"], cwd=work, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            obj = objfile.Obj((Path(work) / "layout.o").read_bytes())
            bodies = {}
            for name in ("takes_eight", "caller"):
                data = obj.section(".text." + name).data
                bodies[name] = insn.sweep(data, 0, 0, len(data))
        callee, caller = equiv.frame(bodies["takes_eight"], 0), equiv.frame(bodies["caller"], 0)
        # the callee loads its seventh and eighth argument at its own a1 + N and a1 + N + 4
        self.assertEqual(sorted(offset - callee["size"] for offsets, _ in callee["loads"].values() for offset in offsets), [0, 4])
        self.assertEqual(equiv.incoming_stack_words(bodies["takes_eight"], 0), 2)
        # the caller stores them at a1 + 0 and a1 + 4, never loads them, and keeps its locals above them and below N - 32
        stored = sorted(offset for offsets, _ in caller["stores"].values() for offset in offsets)
        loaded = sorted(offset for offsets, _ in caller["loads"].values() for offset in offsets)
        size = caller["size"]
        self.assertEqual((stored[:2], [offset for offset in stored if offset < 8]), ([0, 4], [0, 4]))
        self.assertTrue(all(8 <= offset < size - 32 for offset in stored[2:] + loaded), (stored, loaded, size))
        self.assertEqual((caller["escapes"], caller["fixed"]), ([], True))
        self.assertTrue(set(loaded) < set(stored) and len(stored) == 4)                     # local[1] is stored and never loaded
        dead = next(offset for offset in stored[2:] if offset not in loaded)
        by_offset = {next(iter(offsets)): pc for pc, (offsets, _) in caller["stores"].items()}
        literal = lambda address: 0

        def prove(offset, outgoing):
            one = next(one for one in bodies["caller"] if one.pc == by_offset[offset])
            other = (one.ops[0] ^ 1) if (one.ops[0] ^ 1) != 1 else one.ops[0] ^ 2          # the store with another value register
            mutant = insn.decode_at(bytes([other << 4 | 9, (offset // 4) << 4 | 1]) + b"\0\0", 0, one.pc)
            self.assertEqual(mutant.text, f"s32i.n a{other}, a1, {offset}")
            return equiv.prove(bodies["caller"], 0, one.pc, mutant, literal, (), True, None, None, outgoing)
        self.assertRegex(prove(dead, 8), r"^Rule R5 .*the outgoing-argument area is \[0x0, 0x8\)")       # the dead local
        self.assertIsNone(prove(dead, None))                                               # the callee's stack words are not known
        for offset in (0, 4):
            self.assertIsNone(prove(offset, 8), offset)                                    # an outgoing argument: the callee reads it
        self.assertIsNotNone(prove(0, 0))          # which is why the area must come from the callee: with 0 the rule would be wrong here
        self.assertIsNone(prove(next(offset for offset in stored[2:] if offset in loaded), 8))             # local[0] is loaded after the call

    def test_only_phy_get_romfunc_addr_writes_the_function_table(self):
        """Slot result domains are the union of the ROM function and the libphy override only because nothing
        else in the pinned archives or the ROM can put a function in the table."""
        found = rom.slot_writers()
        self.assertEqual(found["unknown"], [])
        self.assertEqual({(row["where"], row["function"]) for row in found["writes"]}, {("libphy.a", "phy_get_romfunc_addr")})
        self.assertEqual({row["offset"]: row["value"] for row in found["writes"]}, rom.overrides())      # the known positive: its 30 stores
        self.assertEqual((found["getters"], found["scanned"][0]), (["phy_get_romfuncs"], 5052))
        mask = rom.result_mask("phyfun_slot_0xdc")
        self.assertNotEqual(mask, 0xFFFFFFFF)
        try:                                           # a use the scan cannot follow: every slot's result is unknown
            rom.result_mask.cache_clear()
            with unittest.mock.patch.object(rom, "slot_writers", return_value=dict(found, unknown=["the table is passed on"])):
                self.assertEqual(rom.result_mask("phyfun_slot_0xdc"), 0xFFFFFFFF)
            rom.result_mask.cache_clear()
            extra = dict(where="libphy.a", function="another_writer", offset=0xdc, value=None)
            with unittest.mock.patch.object(rom, "slot_writers", return_value=dict(found, writes=found["writes"] + [extra])):
                self.assertEqual(rom.result_mask("phyfun_slot_0xdc"), 0xFFFFFFFF)
                self.assertNotEqual(rom.result_mask("phyfun_slot_0x194"), 0xFFFFFFFF)
        finally:
            rom.result_mask.cache_clear()
        self.assertEqual(rom.result_mask("phyfun_slot_0xdc"), mask)

    def test_receipt_says_who_reads_storage_the_body_only_points_at(self):
        code_, receipt = self.grade("coex_schm_init", engine_names=["xtemu"])
        self.assertEqual(code_, 0)
        note = receipt["data_scope"][0]
        self.assertEqual((note["storage"], note["callee_in_catalog"]), ("coex_schm_all_default", False))
        self.assertIn("address stored to memory", note["use"])
        self.assertNotIn("data_scope", self.grade("coex_core_timer_idx_get", engine_names=["xtemu"])[1])       # it reads its table
        self.assertEqual((sweep._owner("phy_set_most_tpw"), sweep._owner("ets_delay_us"), sweep._owner(None)),
                         ("libphy.a:phy_set_most_tpw", None, None))

    def test_a_stored_address_is_a_read_unless_the_body_cannot_load_it_again(self):
        """Data scope, fail closed: storing the address of a table counts as reading the table unless no load of
        the body can read the stored word afterwards.  A spilled and reloaded table pointer is a read."""
        at = 0x40380000
        spec = types.SimpleNamespace(builtins=False, callees={}, ret_kind="i")
        literal = lambda address: {at - 8: 0x3C001000, at - 4: 0x3FC90000}[address]       # a table, a global

        def reads(*pieces):
            raw = bytes.fromhex("364100" "81fdff" + "".join(pieces) + "1df0")              # entry a1, 32; l32r a8, table; ...; retw.n
            body = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in body))
            stored = set()
            known = equiv.ranges(body, at, literal)
            return sweep.loads_through(spec, body, [at + 3], (), set(), stored, known), len(stored), [one.text for one in body[2:-1]]

        spill, clobber = "8901", "0c08"                                                   # s32i.n a8, a1, 0; movi.n a8, 0
        answer, stored, text = reads(spill, clobber, "9801")                              # l32i.n a9, a1, 0: the reload
        self.assertEqual((answer, text), (True, ["s32i.n a8, a1, 0", "movi.n a8, 0", "l32i.n a9, a1, 0"]))
        self.assertEqual(reads(spill, clobber, "9811")[:2], (False, 1))                   # l32i.n a9, a1, 4: another slot
        self.assertEqual(reads(spill, clobber)[:2], (False, 1))                           # never loaded again
        self.assertEqual(reads("9801", spill, clobber)[:2], (False, 1))                   # a load before the store does not read it
        answer, _, text = reads(spill, clobber, "921101")                                 # l16ui a9, a1, 2: half of the slot
        self.assertEqual((answer, text[-1]), (True, "l16ui a9, a1, 2"))
        answer, _, text = reads(spill, clobber, "920104")                                 # l8ui a9, a1, 4: the byte after it
        self.assertEqual((answer, text[-1]), (False, "l8ui a9, a1, 4"))
        # a loop brings a load that stands before the store after it
        answer, _, text = reads("9801", spill, clobber, "566aff")                         # bnez a10, back to the load
        self.assertEqual((answer, text[-1]), (True, f"bnez a10, {at + 6:#x}"))
        # the stack pointer is copied: a load through another register may read the slot
        answer, _, text = reads(spill, clobber, "a2c100", "981a")                         # addi a10, a1, 0; l32i.n a9, a10, 4
        self.assertEqual((answer, text[-2:]), (True, ["addi a10, a1, 0", "l32i.n a9, a10, 4"]))
        self.assertEqual(reads(spill, clobber, "9802")[:2], (False, 1))                   # l32i.n a9, a2, 0: no pointer reaches a private frame
        # a global: a3 holds its constant address
        var, store = "31fdff", "8903"                                                     # l32r a3, global; s32i.n a8, a3, 0
        answer, _, text = reads(var, store, clobber, "9803")                              # l32i.n a9, a3, 0
        self.assertEqual((answer, text), (True, [f"l32r a3, {at - 4:#x}", "s32i.n a8, a3, 0", "movi.n a8, 0", "l32i.n a9, a3, 0"]))
        self.assertEqual(reads(var, store, clobber, "9823")[:2], (False, 1))              # l32i.n a9, a3, 8: another word of it
        self.assertEqual(reads(var, store, clobber, "9801")[:2], (False, 1))              # a frame load is not the global
        self.assertEqual(reads(var, store, clobber, "9802")[:2], (True, 0))               # l32i.n a9, a2, 0: a pointer may hold its address
        self.assertEqual(reads("8902", clobber, "9811")[:2], (False, 1))                  # stored through a pointer; only a private frame slot is loaded
        self.assertEqual(reads(var, "8902", clobber, "9803")[:2], (True, 0))              # stored through a pointer, then a global is loaded
        # a body that moves its stack pointer has no fixed slots
        self.assertEqual(sweep.frame_facts(insn.sweep(bytes.fromhex("364100" "12c1f0" "1df0"), at, at, at + 8)), (False, False))    # addi a1, a1, -16
        self.assertEqual(sweep.frame_facts(insn.sweep(bytes.fromhex("364100" "9801" "1df0"), at, at, at + 7)), (True, True))
        self.assertEqual(sweep.frame_facts(insn.sweep(bytes.fromhex("364100" "a2c100" "1df0"), at, at, at + 8)), (True, False))

    @need_tools
    def test_the_two_coex_bodies_that_store_table_addresses_do_not_load_them_again(self):
        """coex_schm_init and coex_schm_status_change store scheme-table addresses to coex_schm_env+0 and load no
        byte of that word afterwards, so the tables stay outside their data class (105 stores)."""
        stores = {}
        for name in ("coex_schm_init", "coex_schm_status_change"):
            spec = TARGETS[name]
            with tempfile.TemporaryDirectory() as work:
                image = build.build(Path(work), spec).retail
                rows = [row for row in sweep.literals(spec, image) if "bytes" in row]
                self.assertFalse(any(row["loads"] for row in rows), name)
                stores[name] = sum(len(row["stored"]) for row in rows)
                self.assertFalse(any(mutation["kind"] == "data" for mutation in sweep.mutations(spec, image)))
        self.assertEqual(stores, {"coex_schm_init": 1, "coex_schm_status_change": 104})

    def test_retired_smoke_mutants_return_when_their_argument_domain_goes(self):
        from oracle.families import phy_smoke
        self.assertEqual(len(phy_smoke.RETIRED), 7)
        in_force = phy_smoke.mutants()
        for name, rows in phy_smoke.RETIRED.items():
            stored = json.loads((phy_prepare.OUT / f"{name}.json").read_text())
            for label, row in rows.items():
                self.assertEqual(stored["spec"]["arg_basis"][str(row["argument"])], row["basis"], name)   # the evidence it rests on
                self.assertNotIn(label, in_force[name])
                self.assertIn(row["edit"][0], phy_smoke.SMOKE[name].read_text())
        with tempfile.TemporaryDirectory() as work:
            for name in phy_smoke.RETIRED:
                stored = json.loads((phy_prepare.OUT / f"{name}.json").read_text())
                if name == "ant_bttx_cfg":
                    stored["status"] = "reopened"                          # phy_prepare --recheck found a raw-bits caller
                elif name == "set_chanfreq":
                    stored["spec"]["arg_basis"], stored["spec"]["arg_domains"] = {}, {}        # prepared again without the domain
                elif name == "phy_get_adc_rand":
                    stored["spec"]["arg_basis"]["0"] = "every pinned caller extends a2 (2 call(s): l8ui 8 x2); address never taken"
                (Path(work) / f"{name}.json").write_text(json.dumps(stored))
            back = phy_smoke.mutants(Path(work))
        returned = {name for name, rows in phy_smoke.RETIRED.items() for label in rows if label in back[name]}
        self.assertEqual(returned, {"ant_bttx_cfg", "set_chanfreq", "phy_get_adc_rand"})
        self.assertEqual(back["ant_bttx_cfg"]["argument not truncated (the C3 reconstruction)"], ("uint8_t x = (uint8_t)a;", "uint32_t x = a;"))

    def test_rom_facts_and_the_automatic_phy_family(self):
        table = rom.phyfuns()
        self.assertEqual((len(table), table[0][:2], dict((o, n) for o, n, _ in table)[0x1c0]), (165, (0, "rom_disable_agc"), "rom_pbus_xpd_rx_on"))
        kinds = rom.slot_kinds()
        self.assertEqual((kinds["phyfun_slot_0x1c0"], kinds["phyfun_slot_0x1b0"], kinds["phyfun_slot_0x100"]), ("i", "", "ii"))
        self.assertEqual(rom.args_read("ets_delay_us"), ([2], True))
        self.assertIsNone(rom.args_read("no_such_rom_function"))
        self.assertEqual(rom.callee_kinds("libphy.a")["phy_printf"], "f")
        auto = [name for name, spec in TARGETS.items() if spec.family == "phy_auto"]
        self.assertGreater(len(auto), 20)
        code_, receipt = self.grade("phy_i2c_enter_critical", engine_names=["xtemu"])       # entry; retw.n: nothing to mutate
        self.assertEqual((code_, receipt["negative_control"]["now"], receipt["mutation_sweep"]["tried"]), (0, "ret.n", 1))
        with_survivors = next(name for name in auto if TARGETS[name].survivors)
        code_, receipt = self.grade(with_survivors, engine_names=["xtemu"])
        self.assertEqual(code_, 0)
        self.assertTrue(all(re.search(r"\bRule R[123] \(", row["argument"]) for row in receipt["mutation_sweep"]["survivors"]))

    def test_overridden_slots_keep_the_rom_prototype_and_the_packet_says_so(self):
        """Integrator decision: slots 0x80 and 0x208 keep the ROM prototype; affected callers carry the remark."""
        from oracle.families import phy_auto
        kinds, blocked = rom.slots()
        self.assertEqual((kinds["phyfun_slot_0x80"], kinds["phyfun_slot_0x208"]), ("i", "iiii"))
        self.assertFalse({"phyfun_slot_0x80", "phyfun_slot_0x208"} & set(blocked))
        self.assertEqual(rom.NOTES["phyfun_slot_0x80"], "slot 0x80 (rom_set_noise_floor): override ignores args; retail passes 1")
        self.assertEqual(rom.NOTES["phyfun_slot_0x208"], "slot 0x208 (rom_pll_vol_cal): override ignores args; retail passes 4")
        for name, slot in (("rom_noise_check_loop", "phyfun_slot_0x80"), ("rom_set_chan_reg", "phyfun_slot_0x80")):
            row = json.loads((phy_prepare.OUT / f"{name}.json").read_text())
            self.assertNotEqual(row["status"], "not-prepared", row.get("reason"))       # no longer blocked by the slot
            self.assertIn(slot, row["stats"]["callees"])
            self.assertIn(rom.NOTES[slot], phy_auto._target(row)["declarations"])        # what packet.render prints

    def test_result_evidence_is_stated_and_a_catalog_change_reopens_it(self):
        rows = {path.stem: json.loads(path.read_text()) for path in sorted(phy_prepare.OUT.glob("*.json"))}
        specs = {name: row["spec"] for name, row in rows.items() if row.get("spec")}
        self.assertGreater(len(specs), 250)
        now = phy_prepare.catalog_digest()
        for name, spec in specs.items():
            self.assertNotIn("is void", spec["ret_basis"], name)
            self.assertEqual(spec["evidence_catalog"], now, name)
            if spec["ret"] == "void":
                self.assertRegex(spec["ret_basis"], r"^(callers discard a10 \(every pinned caller: \d+ call\(s\)|declared void \()", name)
                self.assertIn(spec["ret_evidence"]["basis"], ("callers-discard", "declared-void"), name)
                self.assertEqual(spec["ret_evidence"]["callers_reading_a10"], 0, name)
        self.assertIn("the body writes a2 immediately before a return", specs["rfpll_cap_init_cal"]["ret_basis"])
        read = next(name for name, spec in sorted(specs.items()) if spec["ret_evidence"]["callers_reading_a10"])
        held = next(name for name, spec in sorted(specs.items()) if spec["ret_evidence"]["basis"] == "callers-discard")
        with tempfile.TemporaryDirectory() as work:
            # prepared against another catalog: one whose evidence still holds, and one that was compared
            # as void when no caller read a10, while a caller in the catalog of today does
            old = dict(rows[held], spec=dict(specs[held], evidence_catalog="another catalog"))
            stale = dict(rows[read], spec=dict(specs[read], ret="void", evidence_catalog="another catalog",
                                               ret_basis="callers discard a10 (every pinned caller: 1 call(s) in the pinned archives and the ROM); address never taken",
                                               ret_evidence=dict(specs[read]["ret_evidence"], basis="callers-discard", callers_reading_a10=0)))
            for row in (old, stale):
                (Path(work) / f"{row['function']}.json").write_text(json.dumps(row))
            kept, reopened = phy_prepare.recheck(work)
            self.assertEqual((kept, sorted(reopened)), ([held], [read]))
            self.assertIn("ret: was 'void'", reopened[read])
            self.assertEqual(json.loads((Path(work) / f"{held}.json").read_text())["spec"]["evidence_catalog"], now)
            self.assertEqual(json.loads((Path(work) / f"{read}.json").read_text())["status"], "reopened")
            self.assertEqual(phy_prepare.recheck(work), ([], {}))

    def test_search_keeps_wide_inputs_and_table_entries(self):
        """The holes the libphy smoke mutants found: narrow values and unread switch-table entries."""
        case = dict(args=(16, ("ptr", 64)), seed=1)
        slots = phy_prepare._slots(case, ["callee"], {0x60000000}, [("phy_param", 8)])
        self.assertEqual(slots, [("args", None, 0), ("args", None, 1), ("reads", 0x60000000, None), ("returns", "callee", 0),
                                 ("memory", "phy_param", 8)])
        self.assertEqual(phy_prepare._with(case, slots[0], 0xFFFFFFFF)["args"], (0xFFFFFFFF, ("ptr", 64)))
        self.assertEqual(phy_prepare._with(case, slots[2], 5)["reads"], {0x60000000: [5]})
        self.assertEqual(phy_prepare._with(case, slots[3], 7)["returns"], {"callee": [7]})
        self.assertEqual(phy_prepare._with(case, slots[4], 0x04030201)["memory"], {"phy_param": bytes([1, 2, 3, 4, 1, 2, 3, 4])})
        self.assertEqual((phy_prepare._current(case, slots[0]), phy_prepare._current(case, slots[1])), (16, None))
        self.assertEqual((phy_prepare.WIDE["high"](0, 0x12), phy_prepare.WIDE["alternate"](1, 0), phy_prepare.WIDE["byte-zero"](0, 1)),
                         (0xFFFFFF12, 0, 0xFFFFFF00))
        self.assertTrue(any(isinstance(case["args"][0], int) and case["args"][0] > 0xFF for case in TARGETS["phy_rx_rifs_en"].cases()))
        entries = {(value if isinstance(value, int) else value[1]) & 0xFF            # ("ptr", offset): the arena base ends in 00
                   for value in (case["args"][0] for case in TARGETS["rom_index_to_txbbgain"].cases())}
        self.assertLessEqual({0, 1, 2, 3, 4}, entries)
        # round 6: a mode that only ends in 02 takes another path than mode 2, so it is kept on whatever path it takes
        stored = json.loads((phy_prepare.OUT / "stop_tx_tone.json").read_text())
        self.assertGreater(stored["stats"]["upper_bit_cases"], 0)
        self.assertTrue(any(case["args"][0] & 0xFF == 2 and case["args"][0] != 2 for case in TARGETS["stop_tx_tone"].cases()))
        # round 6: a callee changes a word the body reloads after the call (a POKE model found by the memory search)
        reload = json.loads((phy_prepare.OUT / "phy_wakeup_init.json").read_text())
        self.assertEqual(reload["status"], "ready")
        self.assertTrue(any(model[0] == "POKE" for case in TARGETS["phy_wakeup_init"].cases()
                            for models in case.get("calls", {}).values() for model in models))
        # round 7: every call a run makes to a callee is a separate input (a body that reads a register ten times had its
        # later results all equal, so two of them could be swapped unseen: a wrong-C mutant of the pbus_print smoke source)
        later = phy_prepare._with(dict(returns={"reader": [1, 2]}), ("returns", "reader", 5), 9)
        self.assertEqual(later["returns"], {"reader": [1, 2, 2, 2, 2, 9]})                 # the calls before it keep what they returned
        self.assertEqual(phy_prepare._current(later, ("returns", "reader", 9)), 9)
        printed = json.loads((phy_prepare.OUT / "pbus_print.json").read_text())
        self.assertGreater(printed["stats"]["distinct_result_cases"], 0)
        reads = [call for call in TARGETS["pbus_print"].cases() if len(set(call.get("returns", {}).get("phyfun_slot_0x1ac", ()))) >= 10]
        self.assertTrue(reads)                                                              # ten reads, ten different words
        # round 7: a word the body loads again after a call, changed by that callee, in every fixture whose body does so
        # (`flags = *p; f(); *p = flags | bit` for `f(); *p |= bit`: a wrong-C mutant of the pwdet_code_cal smoke source)
        changed = json.loads((phy_prepare.OUT / "pwdet_code_cal.json").read_text())
        self.assertGreater(changed["stats"]["callee_changed_cases"], 0)
        self.assertTrue(any(model[0] == "POKE" for case in TARGETS["pwdet_code_cal"].cases()
                            for models in case.get("calls", {}).values() for model in models))
        # round 8, the mirror: a word the body loads before a call and never again, changed by that callee.  The retail run
        # is the same; a source that reads the word after the call is not (`diff = p[507] - p[154]` moved behind the call:
        # a wrong-C mutant of the ram_wifi_set_tx_gain smoke source, accepted until these cases were kept)
        kept_value = json.loads((phy_prepare.OUT / "ram_wifi_set_tx_gain.json").read_text())
        self.assertGreater(kept_value["stats"]["kept_value_cases"], 0)
        # s3-oracle-fix: ram_wifi_set_tx_gain is held.  Its `addi a12, a1, 32` +-1 mutants (the out-buffer handed to slot
        # 0x228, whose ROM body walks it in a loop: no OUT model) were caught only by the string dump of frame garbage
        # (`sp` read as `s`); a run that reads that buffer back reads stack nobody wrote and is layout-dependent.
        held = json.loads((phy_prepare.OUT / "ram_wifi_set_tx_gain.json").read_text())
        self.assertEqual(held["status"], "unclassified-survivors")
        self.assertIn("addi a12, a1, 32", held["reason"])
        for name in ("phy_rx_rifs_en", "rom_index_to_txbbgain", "phy_set_tx_seed", "stop_tx_tone", "pwdet_code_cal", "pbus_print"):
            result = mutants.run(name, engine_names=["xtemu"])
            self.assertEqual(result["outcome"], "accepted", name)
            self.assertGreaterEqual(len(result["mutants"]), 2)
            self.assertEqual({row["outcome"] for row in result["mutants"].values()}, {"behavior_failure"}, name)

    def test_boundary_mutants_are_the_nearest_immediates(self):
        body = catalog.find("get_iq_value", "libphy.a")
        rows = insn.neighbours(catalog.instructions(body))
        pairs = {(row["was"], row["now"]) for row in rows}
        self.assertLessEqual({("movi.n a9, 15", "movi.n a9, 14"), ("movi.n a9, 15", "movi.n a9, 16"),
                              ("srli a8, a3, 6", "srli a8, a3, 5"), ("extui a4, a4, 0, 8", "extui a4, a4, 0, 9")}, pairs)
        for row in rows:                                                  # same instruction, same width, one operand
            self.assertEqual((row["rank"], len(row["original"]), row["was"].split()[0]),
                             (2, len(row["replacement"]), row["now"].split()[0]))
        self.assertFalse(any("entry" in row["was"] or "retw" in row["was"] for row in rows))
        stored = json.loads((phy_prepare.OUT / "get_iq_value.json").read_text())
        # `i > 16` for `i > 15` needs its 16: the search added that case once; since s3-oracle-fix the stored cases are
        # carried into each new search, so it now kills the boundary mutants as a kept case
        immediate = stored["stats"]["sweep"]["immediate"]
        self.assertGreater(immediate["cases_added"] + (immediate["killed_by_kept"] if stored["stats"].get("carried") else 0), 0)
        self.assertEqual(immediate["unclassified"], 0)
        self.assertEqual(sum(row["unclassified"] for row in stored["stats"]["sweep"].values()), len(stored["unclassified"]))

    def test_c3_adaptation_is_names_only_and_counts_with_rejected_mutants(self):
        pairs = c3trial._pairs("libphy.a")
        self.assertEqual(pairs["rom1_tsens_temp_read"], ("ram_tsens_temp_read", "renamed pair"))
        self.assertEqual(pairs["tsens_temp_read1"], ("ram_tsens_temp_read_new", "version pair"))       # names only, like the renamed pairs
        book = validations.load()["validations"]
        adapted = [(name, row) for name, rows in book.items() for row in rows if row["kind"] == "c3-adapted" and name in TARGETS
                   and validations.status(TARGETS[name])[0] and row["fixture"] == validations.fixture_digest(TARGETS[name], list(TARGETS[name].cases()))]
        self.assertTrue(any(TARGETS[name].family == "phy_auto" for name, _ in adapted))
        for name, row in adapted:                                     # an adapted source counts only with its wrong-C mutants rejected
            self.assertGreaterEqual(len(c3_mutants.MUTANTS.get(name, {})), 2, name)
            self.assertTrue(row.get("substitutions") and all(re.fullmatch(r"\S+ -> \S+ \((static alias|renamed pair|version pair)\)", one)
                                                             for one in row["substitutions"]), name)

    def test_every_libphy_smoke_source_is_labelled_and_has_mutants(self):
        from oracle.families import phy_smoke
        self.assertEqual(set(phy_smoke.SMOKE), set(phy_smoke.MUTANTS))
        for name, path in phy_smoke.SMOKE.items():
            self.assertIn("COORDINATOR-AUTHORED SMOKE SOURCE", path.read_text()[:400], name)  # after the SPDX block
            self.assertGreaterEqual(len(phy_smoke.MUTANTS[name]), 2, name)

    def test_gate_has_four_mutation_classes(self):
        """sweep.py: instruction, immediate, literal and data mutants, each with a stable identity."""
        spec = TARGETS["coex_core_timer_idx_get"]
        with tempfile.TemporaryDirectory() as work:
            image = build.build(Path(work), spec).retail
            rows, found = sweep.mutations(spec, image), sweep.literals(spec, image)
        kinds = collections.Counter(row["kind"] for row in rows)
        self.assertEqual(set(kinds), set(sweep.KINDS))
        self.assertEqual(kinds["data"], 42 * 8)                       # the event-to-timer table: every bit of every byte
        self.assertTrue(next(row for row in found if row.get("label") == "rodata_CSWTCH_26")["loads"])
        self.assertEqual(len({(row["at"], row["key"]) for row in rows}), len(rows))
        self.assertTrue(all(len(row["key"]) == 8 and row["pc"] < image.entry and row["at"] >= 0 for row in rows if row["kind"] == "literal"))
        self.assertFalse(any(row["kind"] == "code" for row in found if any(m["pc"] == row["address"] for m in rows)))
        # storage whose address the body only stores or passes by value is another body's data
        spec = TARGETS["coex_schm_status_change"]
        with tempfile.TemporaryDirectory() as work:
            image = build.build(Path(work), spec).retail
            rows, found = sweep.mutations(spec, image, ("data",)), sweep.literals(spec, image)
        self.assertEqual(rows, [])
        self.assertTrue(any("bytes" in row and not row["loads"] for row in found))
        # a returned string is read by the comparison: its bytes are in the class and caught
        code_, receipt = self.grade("coex_version_get", engine_names=["xtemu"])
        self.assertEqual((code_, receipt["mutation_sweep"]["by_kind"]["data"]["survivors"]), (0, 0))
        self.assertGreater(receipt["mutation_sweep"]["by_kind"]["data"]["caught"], 0)

    def test_unclassified_survivor_of_a_new_class_fails_the_preflight(self):
        spec = TARGETS["phy_rx_rifs_en"]
        saved = spec.cases
        try:
            spec.cases = lambda: [dict(args=(16,), seed=1)]           # no bit above the 8-bit truncation: `extui ..., 9` survives
            code_, receipt = self.grade(spec.name, engine_names=["xtemu"])
        finally:
            spec.cases = saved
        self.assertEqual(code_, 1)
        self.assertIn("without a class", receipt["diagnostic"])
        swept = receipt["mutation_sweep"]
        self.assertGreater(swept["unreviewed_survivors"], 0)
        self.assertTrue(any(row["kind"] == "immediate" and "class" not in row for row in swept["survivors"]))
        sheet = survivors.review([receipt])
        self.assertIn("Survivors without a class", sheet)
        self.assertIn("| phy_rx_rifs_en |", sheet)
        code_, receipt = self.grade(spec.name, engine_names=["xtemu"])
        self.assertEqual((code_, set(receipt["mutation_sweep"]["by_kind"])), (0, set(sweep.KINDS)))

    def test_pointer_arguments_and_stack_words_from_code(self):
        """s3-phy-cases: a register or stack word used as a memory base is drawn as a pointer; the stack words a body
        reads at constant offsets are drawn even where its frame address escapes; callees compare the words they load."""
        # freq_i2c_write_set: a2 through l8ui, stack word 2 (l32i a7, a1, 56) as the base of the loop's l8ui
        self.assertTrue({0, 8} <= phy_prepare.pointer_args("freq_i2c_write_set"))
        self.assertNotIn(7, phy_prepare.pointer_args("freq_i2c_write_set"))                  # stack word 1: the count (l8ui)
        self.assertEqual(phy_prepare.pointer_args("wr_rf_freq_mem"), frozenset({1}))        # data_addr
        self.assertEqual(phy_prepare.pointer_args("tsens_dac_to_index"), frozenset())       # a value
        # wr_rx_gain_mem passes a frame address on (stack_words None), and still reads a1+96 and a1+100
        self.assertIsNone(rom.stack_words("wr_rx_gain_mem", "libphy.a", True))
        self.assertEqual((phy_prepare.stack_word_floor("wr_rx_gain_mem"), rom.stack_words_loaded("wr_rx_gain_mem")), (2, 2))
        self.assertEqual(rom.stack_words_loaded("set_rx_gain_cal_dc"), 3)
        self.assertEqual(rom.with_loaded_stack_words("i", "gen_rx_gain_table"), "ixxxxxi")
        self.assertEqual(rom.with_stack_words("i", "gen_rx_gain_table"), "i")             # the family's kinds stay (other fixtures)
        self.assertEqual(rom.with_loaded_stack_words("iiiiii", "freq_get_i2c_data"), "iiiiii")   # stack_words knows it: nothing more
        values = phy_prepare.branch_values("tsens_dac_to_index")
        self.assertTrue(values and set(values).isdisjoint(phy_prepare.VALUES))
        rng = phy_prepare.random.Random(1)
        cases = [phy_prepare.draw(rng, 6, set(), set(), [], stack_words=3, arg_pointers=frozenset({0, 8}), values=phy_prepare.VALUES + (9,), fresh=True)
                 for _ in range(200)]
        self.assertTrue(all(len(case["stack"]) == 3 for case in cases))
        region = phy_prepare.pointer_region(8)
        self.assertGreater(sum(isinstance(case["stack"][2], tuple) and region <= case["stack"][2][1] < region + 16 for case in cases), 120)
        self.assertEqual(phy_prepare.pointer_widths("wr_rf_freq_mem"), {1: 4})
        self.assertEqual(phy_prepare.pointer_widths("freq_i2c_write_set")[8], 1)                # the loop's l8ui only
        odd = [phy_prepare.draw(rng, 1, set(), set(), [], arg_pointers={0: 1}, values=phy_prepare.VALUES + (9,), fresh=True) for _ in range(100)]
        self.assertTrue(any(isinstance(case["args"][0], tuple) and case["args"][0][1] % 2 for case in odd))
        self.assertGreater(sum(isinstance(case["args"][0], tuple) for case in cases), 120)
        self.assertFalse(any(isinstance(case["stack"][0], tuple) for case in cases))         # not a pointer: never one on the stack
        self.assertTrue(any(phy_prepare.pointer_region(0) in case.get("memory", {}) for case in cases))
        # OUT models write what the callee's own code stores through the pointer: rxdc_est_min fills three words of a2
        self.assertEqual(phy_prepare.out_stores("rxdc_est_min", 2), frozenset({(0, 4), (4, 4), (8, 4)}))
        self.assertEqual(phy_prepare.out_stores("phyfun_slot_0x124", 0), frozenset({(0, 2)}))       # not the walked loop
        # a new search starts from the stored cases, decoded as the family decodes them
        from oracle.families import phy_auto
        self.assertEqual([case for _, case in phy_prepare.prior_cases("RFChannelSel")], list(phy_auto.TARGETS["RFChannelSel"]["cases"]()))
        self.assertIn(160, phy_prepare.branch_values("rom_txbbgain_to_index"))                 # `x - 160` compared
        old = phy_prepare.draw(phy_prepare.random.Random(5), 3, set(), set(), [], stack_words=1)
        self.assertEqual(old, phy_prepare.draw(phy_prepare.random.Random(5), 3, set(), set(), [], stack_words=1))

    def test_argument_domains_need_caller_evidence(self):
        """Integrator rule: every bit of an argument is in the domain unless every pinned caller extends it."""
        text = "every pinned caller extends a2 (1 call(s): extui 8 x1); address never taken"
        self.assertEqual(phy_prepare.narrow_arguments("ant_bttx_cfg", 1)[0]["basis"], text)
        got = phy_prepare.narrow_arguments("ant_bttx_cfg", 1, {0: "uint8_t (a header)"})[0]
        self.assertEqual((got["kind"], got["bits"], got["basis"]), ("z", 8, "declared uint8_t (a header) in the source and " + text))
        self.assertEqual(phy_prepare.narrow_arguments("ant_wifitx_cfg", 2), {})                         # one caller passes raw bits
        self.assertEqual(phy_prepare.narrow_arguments("ant_rx_cfg", 3, {0: "bool (a header)"}), {})      # no pinned caller: a type is not evidence
        self.assertEqual(phy_prepare.narrow_arguments("RFChannelSel", 2), {})                           # sign-extending callers: not narrowed
        spec = TARGETS["ant_bttx_cfg"]
        row = json.loads((phy_prepare.OUT / "ant_bttx_cfg.json").read_text())
        self.assertEqual((row["spec"]["arg_domains"], spec.arg_domains), ({"0": ["z", 8]}, {0: ("z", 8)}))
        self.assertTrue(all(case["args"][0] < 256 for case in spec.cases()))
        rendered = packet.render(spec)
        self.assertIn("Domain limit (arg0)", rendered)
        self.assertIn(text, rendered)
        saved = spec.cases
        try:                                                           # a case outside the domain earns nothing
            spec.cases = lambda: list(saved()) + [dict(args=(0x1FF,), seed=3)]
            code_, receipt = self.grade(spec.name, engine_names=["xtemu"])
        finally:
            spec.cases = saved
        self.assertIn("outside the domain limit 'arg0'", receipt["beyond_domain_cases"][str(len(list(saved())))])
        code_, receipt = self.grade(spec.name, engine_names=["xtemu"])
        outside = [one for one in receipt["mutation_sweep"]["survivors"] if one["class"] == "outside-domain"]
        self.assertTrue(outside and all(one["limit"] == "arg0" and "a2 0xff" in one["argument"] for one in outside))
        with tempfile.TemporaryDirectory() as work:                    # a new raw-bits caller reopens the fixture
            stored = json.loads((phy_prepare.OUT / "ant_wifitx_cfg.json").read_text())
            stale = dict(stored, spec=dict(stored["spec"], evidence_catalog="another catalog", arg_domains={"0": ["z", 8]},
                                           arg_basis={"0": text}, arg_evidence={"0": [["z", 8, "extui"]]}))
            (Path(work) / "ant_wifitx_cfg.json").write_text(json.dumps(stale))
            kept, reopened = phy_prepare.recheck(work)
            self.assertEqual((kept, list(reopened)), ([], ["ant_wifitx_cfg"]))
            self.assertIn("arg_domains: was {'0': ['z', 8]}, now {}", reopened["ant_wifitx_cfg"])

    def test_slot_0x1cc_pointer_kind_comes_from_the_rom_body(self):
        self.assertEqual(rom.pointer_reads("rom_pbus_set_dco"), (8, [(0, 2), (2, 2), (4, 2), (6, 2)]))
        self.assertIsNone(rom.pointer_reads("ets_delay_us"))
        self.assertEqual(rom.slot_kinds()["phyfun_slot_0x1cc"], "p8")
        self.assertIn("argument 0 points to 8 bytes the callee reads", TARGETS["txcal_debuge_mode"].declarations)
        stored = json.loads((phy_prepare.OUT / "txcal_debuge_mode.json").read_text())
        self.assertEqual((stored["status"], stored["stats"]["dropped_undeclared_pointer"]), ("ready", 0))

    def test_augmented_cases_round_trip_and_extend_the_family(self):
        case = dict(args=(1, ("ptr", "coex_schm_env+8")), memory={0x40: b"\x01\x02", "g_coa_funcs_p": [("fn", "cb_0")]},
                    reads={0x60000000: ("BITS", 2, 4)}, returns={"coa_slot_0x2c": [7]}, note="x")
        self.assertEqual(family_helpers.decode_exact(json.loads(json.dumps(family_helpers.encode_exact(case)))), case)
        for path in sorted((layout.HERE / "families" / "searched" / "libcoexist").glob("*.json")):
            row, spec = json.loads(path.read_text()), TARGETS[path.stem]
            self.assertEqual(len(list(spec.cases())), len(list(spec.base_cases())) + len(row["extra_cases"]), path.stem)
            self.assertTrue(all("added by augment.py" in case["note"] for case in list(spec.cases())[len(list(spec.base_cases())):]))

    def test_fixture_validation_gate(self):
        """A fixture is validated only by an accepted known-correct source, and only for the fixture it passed."""
        spec = TARGETS["coex_core_pti_get"]
        saved, saved_cases = validations.VALIDATIONS, spec.cases
        with tempfile.TemporaryDirectory() as work:
            validations.VALIDATIONS = Path(work) / "fixture-validations.json"
            try:
                code_, receipt = self.grade(spec.name)                      # the preflight passes, yet nothing is validated
                self.assertEqual((code_, receipt["fixture_validated"]), (0, False))
                self.assertIn("no known-correct implementation", receipt["fixture_validation"])
                self.assertIn("NOT VALIDATED", packet.render(spec, "NOT VALIDATED: " + receipt["fixture_validation"]))
                code_, graded = verify.run(spec.name, spec.smoke)
                self.assertEqual((code_, graded["fixture_validated"]), (0, False))   # a grade does not validate itself
                book = validations.load()
                with self.assertRaises(ValueError):                         # only an accepted grade counts
                    validations.record(book, spec, list(spec.cases()), "coordinator-smoke", "x.c", dict(graded, outcome="behavior_failure"))
                with self.assertRaises(ValueError):
                    validations.record(book, spec, list(spec.cases()), "worker", "x.c", graded)
                validations.record(book, spec, list(spec.cases()), "coordinator-smoke", "candidates/x.c", graded)
                validations.save(book)
                code_, receipt = self.grade(spec.name)
                self.assertTrue(receipt["fixture_validated"])
                self.assertEqual([row["kind"] for row in receipt["fixture_validation"]], ["coordinator-smoke"])
                spec.cases = lambda: saved_cases()[:-1]                      # the fixture changed: the record no longer counts
                validated, why = validations.status(spec)
                self.assertFalse(validated)
                self.assertIn("earlier version", why)
            finally:
                validations.VALIDATIONS, spec.cases = saved, saved_cases
        # every libcoexist fixture that passes the gate has accepted a known-correct source; one held by an
        # unclassified survivor is not ready, and nothing is graded under it
        summary = json.loads((layout.HERE / "evidence" / "pilot-coexist-02" / "summary.json").read_text())
        held = set(summary["held_by_unclassified_survivors"])
        unvalidated = [name for name, target in TARGETS.items() if target.family.startswith("coexist") and name not in held
                       and not validations.status(target)[0]]
        self.assertEqual(unvalidated, [], "every libcoexist fixture that passes the gate has accepted a known-correct source")
        self.assertEqual(summary["fixture_unvalidated"], [])

    def test_packets_name_no_source_provenance(self):
        """A dispatchable packet never names where a declaration or a validating source came from:
        a path such as c3:baseline/... would point a model with filesystem access at the C3 source."""
        for name, spec in TARGETS.items():
            text = packet.render(spec)
            for needle in ("c3:baseline", "c3-unchanged", "c3-adapted", "targets/esp32c3/baseline/main", "candidates/", "smoke", "Fixture:", "validated by"):
                self.assertNotIn(needle, text, f"{name}: blind packet contains {needle!r}")

    def test_packet_states_the_compile_flags(self):
        """The grader's exact CFLAGS and what -ffreestanding means for library calls are in every packet."""
        text = packet.render(TARGETS["coex_schm_get_phase_by_idx"])
        self.assertIn("xtensa-esp32s3-elf-gcc " + " ".join(layout.CFLAGS) + " -c", text)
        self.assertIn("library calls are real calls", text)
        self.assertIn("not memcpy", text)

    def test_sol_pilot_audit(self):
        """The blindness audit flags reads outside staging, including inside scripts fed by here-documents,
        and does not flag sed/grep patterns or C text written through a here-document."""
        from oracle import sol_pilot
        home = Path("/nonexistent/stage")
        clean = ["/bin/bash -lc 'for f in packets/*.txt; do sed '\"'/ABI notes/,/Literals/d'\"' \"$f\"; done'",
                 "/bin/bash -lc \"cat > s.c <<'EOF'\nx = ~y; /* /usr/a */\nEOF\ntools/cc.sh -c s.c\"",
                 "/bin/bash -lc './tools/child.sh one p.txt'", "/bin/bash -lc 'rg -n \"/foo/\" packets'"]
        for command in clean:
            self.assertEqual(sol_pilot._paths_outside(command, home), [], command)
        dirty = ["/bin/bash -lc 'ls ~/code'", "/bin/bash -lc 'cat ../x'", "/bin/bash -lc 'find / -name x'",
                 "/bin/bash -lc 'sed -n 1p /etc/passwd'", "/bin/bash -lc 'grep -e /a -r $HOME/code'",
                 "/bin/bash -lc \"python3 - <<'PY'\nopen('$HOME/code/x')\nPY\"",
                 "/bin/bash -lc \"python3 - <<'PY'\nimport os; os.path.expanduser('~')\nPY\""]
        for command in dirty:
            self.assertTrue(sol_pilot._paths_outside(command, home), command)

    @unittest.skipUnless(shutil.which("bwrap") and shutil.which("codex"),
                         "needs bubblewrap and the codex install the jail binds (grading hosts have neither codex nor ~/.codex)")
    def test_sol_pilot_jail_hides_the_repository(self):
        """Inside sol_pilot.jail() the repository (this checkout and the main one), ~/.codex and the hidden
        cases do not exist; staging is readable and the auth placeholder is the bound user auth file."""
        import subprocess
        from oracle import sol_pilot
        with tempfile.TemporaryDirectory(dir=Path.home()) as scratch:
            stage, home = Path(scratch) / "stage", Path(scratch) / "codex-home"
            stage.mkdir()
            (stage / "packet.txt").write_text("blind")
            sol_pilot._private_home(home)
            main_checkout = Path.home() / "code/local/esp32c3-prime/AGENTS.md"     # absent on build hosts
            hidden = [layout.REPO / "AGENTS.md", layout.HERE / "families", Path.home() / ".codex"]
            for path in hidden[:2]:
                self.assertTrue(path.exists(), path)        # the positive control: visible outside the jail
            if main_checkout.exists():
                hidden.append(main_checkout)
            script = "cat packet.txt; " + "; ".join(f"test -e {shlex.quote(str(path))} && echo VISIBLE {shlex.quote(str(path))}"
                                                     for path in hidden)
            if sol_pilot.AUTH.exists():
                script += f"; test -s {shlex.quote(str(home / 'auth.json'))} || echo NOAUTH"
            run = subprocess.run(sol_pilot.jail([stage], [home], stage, ["/bin/sh", "-c", script]), capture_output=True, text=True)
            self.assertEqual(run.stdout.strip(), "blind", run.stdout + run.stderr)

    def test_a_result_passed_to_the_next_call_is_read_only_if_that_callee_reads_it(self):
        """The caller scan behind the void decision (2a, round 7).  set_rfpll_freq calls write_rfpll_sdm and then
        restart_cal with a10 unchanged; restart_cal's first instruction overwrites a2, so nothing reads the result."""
        self.assertEqual(phy_prepare.passed_on("restart_cal"), (False, True, "restart_cal: writes a2 at +0x3 before any read"))
        facts, _ = phy_prepare.call_facts()
        notes = phy_prepare.call_notes()
        self.assertEqual(facts["write_rfpll_sdm"], [1, 0])
        self.assertEqual(notes["write_rfpll_sdm"], dict(readers=[], passed=[
            "libphy.a set_rfpll_freq+0x39: a10 reaches the call at libphy.a set_rfpll_freq+0x3f as its first argument; "
            "restart_cal: writes a2 at +0x3 before any read"]))
        fields = phy_prepare.derive("write_rfpll_sdm")
        self.assertEqual((fields["ret"], fields["ret_evidence"]["basis"], fields["ret_evidence"]["callers_reading_a10"]), ("void", "callers-discard", 0))
        self.assertEqual(fields["ret_evidence"]["callee_facts"], notes["write_rfpll_sdm"]["passed"])           # under the catalog digest
        self.assertIn("a10 reaches the next call, whose callee does not read a2", fields["ret_basis"])
        self.assertIn("ret_evidence", phy_prepare.RECHECKED)
        # the negative in the pinned code: after get_tone_sar_dout, get_fm_sar_dout calls get_sar_sig_ref, which reads a2
        self.assertTrue(phy_prepare.passed_on("get_sar_sig_ref")[0])
        self.assertIn("libphy.a get_fm_sar_dout+0x9: a10 reaches the call at libphy.a get_fm_sar_dout+0x13 as its first argument; "
                      "get_sar_sig_ref: reads a2 before writing it, or cannot be followed", notes["get_tone_sar_dout"]["readers"])
        self.assertGreater(facts["get_tone_sar_dout"][1], 0)
        self.assertEqual(phy_prepare.derive("get_tone_sar_dout")["ret_evidence"]["basis"], "compared")
        # fail closed: an unknown callee, a function without code, an unresolved slot
        for callee in (None, "no_such_function", "phy_printf", ("slot", 0x7ffc)):
            self.assertTrue(phy_prepare.passed_on(callee)[0], callee)
        # a callee that neither reads nor writes a2 hands the value back in a10: the walk goes on behind it
        self.assertEqual(phy_prepare.passed_on(("slot", 0x1b4))[:2], (False, False))
        # round 8: the walk follows every branch.  In librftest test_txtone_pwr the call of txcal_debuge_mode at +0x9 is
        # followed by `bnez.n a4`; every path behind it writes a10 before reading it, so no caller reads the result
        self.assertEqual(facts["txcal_debuge_mode"], [9, 0])
        self.assertNotIn("txcal_debuge_mode", {name for name, row in notes.items() if row["readers"]})
        caller = catalog.find("test_txtone_pwr", "librftest.a")
        texts = {one.pc - caller["offset"]: one.text for one in catalog.instructions(caller)}
        self.assertEqual((texts[0x9], texts[0xc].split(",")[0], texts[0x19]), ("callx8 a8", "bnez.n a4", "movi.n a10, 1"))
        fields = phy_prepare.derive("txcal_debuge_mode")
        self.assertEqual((fields["ret"], fields["ret_evidence"]["basis"]), ("void", "callers-discard"))
        # ---- the walk itself, on hand-made callers: entry; l32r a8, F1; callx8 a8; l32r a8, F2; <call> a8; movi.n a10, 0; retw.n
        at = 0x40380000
        callees = {"reads": "364100" "2d02" "1df0",              # entry; mov.n a2, a2 (reads a2); retw.n
                   "overwrites": "364100" "0c02" "1df0",         # entry; movi.n a2, 0; retw.n
                   "untouched": "364100" "1df0",                 # entry; retw.n
                   "sometimes": "364100" "8c03" "0c02" "1df0"}   # entry; beqz.n a3, over; movi.n a2, 0; retw.n: a path leaves a2 alone
        decoded = {}
        for name, raw in callees.items():
            blob = bytes.fromhex(raw)
            decoded[name] = [("test", insn.sweep(blob, at, at, at + len(blob)), at, ())]
            self.assertTrue(all(one.name for one in decoded[name][0][1]), name)
        self.assertEqual([one.text for one in decoded["sometimes"][0][1]], ["entry a1, 32", f"beqz.n a3, {at + 7:#x}", "movi.n a2, 0", "retw.n"])
        self.assertEqual([phy_prepare._incoming(rows[0][1], at)[:2] for rows in decoded.values()],
                         [(True, True), (False, True), (False, False), (False, False)])

        def walk(second, call="e00800", tail="0c0a" "1df0"):
            raw = bytes.fromhex("364100" "81fdff" "e00800" "81fcff" + call + tail)
            code_ = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in code_))
            events = []
            symbol = lambda one: {at - 8: "first", at - 4: second}.get(one.ops[1])
            phy_prepare._scan(code_, symbol, None, lambda one: None, events, set(), "caller", at)
            return [(callee, read, [text.split("; ", 1)[-1] if ";" in text else text for _, text in notes_]) for callee, read, _, notes_ in events]

        def branches(*pieces):
            """entry; l32r a8, first; callx8 a8; <pieces>: is the result of that call read on some path?"""
            raw = bytes.fromhex("364100" "81fdff" "e00800" + "".join(pieces))
            code_ = insn.sweep(raw, at, at, at + len(raw))
            self.assertTrue(all(one.name for one in code_), [one.text for one in code_])
            events = []
            phy_prepare._scan(code_, lambda one: "first" if one.ops[1] == at - 8 else None, None, lambda one: None, events, set(), "caller", at)
            return events[0][1], [one.text for one in code_[3:]], [text for _, text in events[0][3]]
        # both ways of a branch write a10 before any read: discarded.  One way reads it: read.
        read, text, _ = branches("8c23", "0c0a", "1df0", "0c1a", "1df0")       # beqz.n a3, L; movi.n a10, 0; retw.n; L: movi.n a10, 1; retw.n
        self.assertEqual((read, text), (False, [f"beqz.n a3, {at + 15:#x}", "movi.n a10, 0", "retw.n", "movi.n a10, 1", "retw.n"]))
        read, text, why = branches("8c23", "0c0a", "1df0", "2d0a", "1df0")     # ...; L: mov.n a2, a10; retw.n
        self.assertEqual((read, text[3]), (True, "mov.n a2, a10"))
        self.assertIn("a10 is read by `mov.n a2, a10` at caller+0xf", why[0])
        self.assertEqual(branches("8c23", "1df0", "1df0", "0c1a", "1df0")[0], False)    # a path returns: nothing reads it there
        # a loop is walked to a fixed point; a read inside it is found, and a loop without one ends
        read, text, _ = branches("0c09", "0b99", "56a9ff", "0c0a", "1df0")      # movi.n a9, 0; L: addi.n a9, a9, -1; bnez a9, L; movi.n a10, 0; retw.n
        self.assertEqual((read, text[2]), (False, f"bnez a9, {at + 11:#x}"))
        read, text, _ = branches("0c09", "9a9a", "56a9ff", "0c0a", "1df0")      # ...; L: add.n a9, a10, a9 (reads a10); bnez a9, L
        self.assertEqual((read, text[1]), (True, "add.n a9, a10, a9"))
        # fail closed: an indirect jump, and a branch out of the decoded code
        read, _, why = branches("a00900", "1df0")                               # jx a9
        self.assertEqual((read, "indirect jump" in why[0]), (True, True))
        read, _, why = branches("8c73", "0c0a", "1df0")                         # beqz.n a3, past the end of the code
        self.assertEqual((read, "leaves the decoded code" in why[0]), (True, True))
        try:
            phy_prepare.passed_on.cache_clear()
            with unittest.mock.patch.object(phy_prepare, "_definitions", side_effect=lambda name: decoded.get(name, [])):
                self.assertEqual(walk("reads")[0][:2], ("first", True))
                self.assertEqual(walk("overwrites")[0][:2], ("first", False))
                self.assertEqual(walk("untouched")[0][:2], ("first", False))                       # back in a10, then movi.n a10, 0
                self.assertEqual(walk("untouched", tail="2d0a" "1df0")[0][:2], ("first", True))     # back in a10, then mov.n a2, a10 reads it
                self.assertEqual(walk("sometimes", tail="2d0a" "1df0")[0][:2], ("first", True))
                self.assertEqual(walk("overwrites", tail="2d0a" "1df0")[0][:2], ("first", False))   # that a10 is the second call's result
                self.assertEqual(walk("nowhere")[0][:2], ("first", True))                          # no code for the callee
                self.assertEqual(walk("overwrites", call="d00800")[0][:2], ("first", True))         # callx4: not modelled
                self.assertIn("overwrites: writes a2 at +0x3 before any read", walk("overwrites")[0][2][0])
        finally:
            phy_prepare.passed_on.cache_clear()

    def test_packet_states_what_a2_holds_where_it_is_compared_and_not_computed(self):
        """ABI recovery for the worker: where a result is compared and a2 at the return is not a value the body
        computes, the packet says what it holds and how many pinned callers read it."""
        find = lambda name: catalog.find(name, "libphy.a")
        self.assertEqual(packet.result_register(find("txcal_debuge_mode")),
                         [("the slot function pointer loaded from g_phyFuns+0xe8 (loaded at +0x5c)", [0x62], True)])
        self.assertEqual(packet.result_register(find("pwdet_ref_code")), [("the literal 0x6000e05c (set at +0x19)", [0x6b], True)])
        self.assertEqual(packet.result_register(find("write_rfpll_sdm"))[0][0], "the slot function pointer loaded from g_phyFuns+0x190 (loaded at +0x52)")
        self.assertIn("the first argument register", packet.result_register(find("ram_bb_reg_init"))[0][0])
        self.assertEqual(packet.result_register(find("get_rc_dout")), [])                    # a computed result
        # a compared fixture with a real reader left: noise_check_loop returns with the caller's a10 still in a2
        spec = TARGETS["noise_check_loop"]
        self.assertFalse(spec.void)
        text = packet.render(spec)
        self.assertRegex(text, r"a2 at return: what the caller had in a10, the first argument register \(the body neither reads nor writes a2 "
                               r"on this path\) \[return at \+0x[0-9a-f]+\]; 1 of 4 pinned callers read it\. The result is compared: return exactly this\.")
        self.assertIn("on some paths", packet.result_lines(TARGETS["ram_pbus_force_mode"])[0])
        self.assertIn("no pinned caller is visible", packet.result_lines(TARGETS["ram_pbus_force_mode"])[0])
        # a body that computes its result, and a void one, get no such line
        self.assertEqual(packet.result_lines(TARGETS["coex_core_pti_get"]), [])
        self.assertNotIn("a2 at return", packet.render(TARGETS["coex_core_pti_get"]))
        for name in ("write_rfpll_sdm", "txcal_debuge_mode"):                                # void: no caller reads the result
            void = TARGETS[name]
            self.assertTrue(void.void, name)
            self.assertEqual(packet.result_lines(void), [])
            self.assertNotIn("a2 at return", packet.render(void))
        # the same body, were it compared: the line names the slot pointer and the readers
        void = TARGETS["txcal_debuge_mode"]
        saved = void.void, void.result_evidence
        try:
            void.void, void.result_evidence = False, dict(calls=9, callers_reading_a10=1)
            self.assertEqual(packet.result_lines(void), ["a2 at return: the slot function pointer loaded from g_phyFuns+0xe8 (loaded at +0x5c) "
                                                         "[return at +0x62]; 1 of 9 pinned callers read it. The result is compared: return exactly this."])
        finally:
            void.void, void.result_evidence = saved

    def test_a_computed_result_written_for_the_return_is_compared_and_a_leftover_is_not(self):
        """Review 03 (fail closed): a2 is compared when its last write on some return path reaches the return unread,
        whatever that write is (rfpll_cap_init_cal's `or a2, a4, a2` before `retw`); void needs an ESP-IDF void
        declaration or callers that discard a10 and an a2 the body only ever reads (a leftover) or passes through."""
        body = catalog.find("rfpll_cap_init_cal", "libphy.a")
        self.assertIsNone(packet.constant_returns(body))                       # not a movi: the old rule missed it
        self.assertIn(body["offset"] + 0xC1, packet.result_sources(body)["deliberate"])
        fields = phy_prepare.derive("rfpll_cap_init_cal")
        self.assertEqual((fields["ret"], fields["ret_evidence"]["basis"]), ("uint32_t", "compared"))
        sar = catalog.find("get_sar_sig_ref", "libphy.a")
        sources = packet.result_sources(sar)
        self.assertEqual(sources["deliberate"], [])
        self.assertTrue(sources["leftover"])
        self.assertEqual(phy_prepare.derive("get_sar_sig_ref")["ret"], "void")

    def test_a_constant_set_before_every_return_keeps_the_result_compared(self):
        """2a, round 8: callers that discard a10 make a result void only where a2 is not deliberately written.
        `movi a2, K` as the last write of a2 on every path to every return is an int return: compared, "returns K"."""
        for name in ("phy_change_channel", "rf_cal_data_backup"):
            body = catalog.find(name, "libphy.a")
            self.assertEqual(packet.constant_returns(body), [0], name)
            fields = phy_prepare.derive(name)
            self.assertEqual((fields["ret"], fields["ret_evidence"]["basis"], fields["ret_evidence"]["callers_reading_a10"],
                              fields["ret_evidence"]["returns_constants"]), ("uint32_t", "compared", 0, [0]), name)
            self.assertIn("compared: a2 is written for the return", fields["ret_basis"])
            self.assertIn("although every pinned caller discards a10", fields["ret_basis"])
            self.assertIn("returns 0", fields["ret_basis"])
        spec = TARGETS["phy_change_channel"]
        self.assertFalse(spec.void)
        self.assertIn("a2 at return: returns 0 (set by movi before every return, on every path). The result is compared.", packet.render(spec))
        # not deliberate: a slot pointer, a literal, a computed value, or a constant on some paths only
        for name in ("write_rfpll_sdm", "txcal_debuge_mode", "pwdet_ref_code", "bt_txiq_cal", "tx_pwctrl_init", "get_rc_dout"):
            self.assertIsNone(packet.constant_returns(catalog.find(name, "libphy.a")), name)
        self.assertEqual(phy_prepare.derive("write_rfpll_sdm")["ret"], "void")
        at = 0x40380000
        made = {}
        for label, raw in (("every path", "364100" "8c23" "0c02" "1df0" "0c12" "1df0"),         # beqz.n a3, L; movi.n a2, 0; retw.n; L: movi.n a2, 1; retw.n
                           ("one path", "364100" "8c23" "0c02" "1df0" "2d03" "1df0"),           # ...; L: mov.n a2, a3; retw.n
                           ("no write", "364100" "8c23" "0c02" "1df0" "0c03" "1df0"),           # ...; L: movi.n a3, 0; retw.n
                           ("overwritten", "364100" "0c02" "2a23" "1df0")):                     # movi.n a2, 0; add.n a2, a3, a2; retw.n
            blob = bytes.fromhex(raw)
            made[label] = insn.sweep(blob, at, at, at + len(blob))
            self.assertTrue(all(one.name for one in made[label]), label)
        self.assertEqual([one.text for one in made["overwritten"][1:]], ["movi.n a2, 0", "add.n a2, a3, a2", "retw.n"])
        fake = lambda label: dict(offset=at, archive="-", member="-", section="-", size=0, names=[label])
        with unittest.mock.patch.object(catalog, "instructions", side_effect=lambda body: made[body["names"][0]]), \
                unittest.mock.patch.object(catalog, "branch_targets", return_value=[]):
            self.assertEqual([packet.constant_returns(fake(label)) for label in ("every path", "one path", "no write", "overwritten")],
                             [[0, 1], None, None, None])

    def test_attempt_log_checkpoint(self):
        """The log at 21bd79b25 is the checkpoint acceptance starts from (2a, round 8): the working log begins with
        it byte for byte, and where git is at hand the recorded proof of what the merge did is recomputed."""
        doc = json.loads((layout.HERE / "evidence" / "attempt-log" / "checkpoint-21bd79b25.json").read_text())
        point = doc["refs"]["checkpoint"]
        now = ledger.ATTEMPTS.read_bytes()
        head = b"".join(now.splitlines(keepends=True)[:point["lines"]])
        self.assertEqual(hashlib.sha256(head).hexdigest(), point["sha256"])                     # the byte-prefix rule, from the checkpoint on
        self.assertEqual(len(doc["rows_appended_after_the_merge"]), 160)
        self.assertEqual(sum("regrade_of" in row for row in doc["rows_appended_after_the_merge"]), 2)
        ok, message = ledger.attempts_grow_only("21bd79b25")
        self.assertTrue(ok, message)
        import subprocess
        show = lambda ref: subprocess.run(["git", "-C", str(layout.REPO), "show", f"{ref}:oracle/xtensa/oracle/s3-attempts.jsonl"],
                                          capture_output=True).stdout
        logs = {key: show(row["commit"]) for key, row in doc["refs"].items()}
        if not all(logs.values()):
            self.skipTest("no git history here: the recorded digests stand as they are")
        for key, row in doc["refs"].items():
            self.assertEqual((hashlib.sha256(logs[key]).hexdigest(), logs[key].count(b"\n")), (row["sha256"], row["lines"]), key)
        base, theirs, mine, merged, checkpoint = (logs[key].splitlines() for key in ("base", "oracle", "harness_before_merge", "merge", "checkpoint"))
        self.assertEqual(checkpoint[:len(theirs)], theirs)                                      # 94cf226e's 490 rows come first
        self.assertEqual(merged, theirs + mine[len(base):])
        self.assertEqual(checkpoint[:len(merged)], merged)
        positions = [checkpoint.index(row) for row in mine]
        self.assertTrue(all(checkpoint.count(row) == 1 for row in mine) and positions == sorted(positions))    # once, unchanged, in order
        self.assertEqual([json.loads(row)["id"] for row in checkpoint[len(merged):]], [row["id"] for row in doc["rows_appended_after_the_merge"]])
        self.assertFalse(checkpoint[:len(mine)] == mine)                                         # which is why --since 52a8272d3 cannot pass

    STACK = """/* COORDINATOR-AUTHORED TEST SOURCE (Claude, 2026-12-04): arguments past the six registers.
 * Not phy_version_print and not a worker submission: it only borrows that fixture's stubs. */
#include <stdint.h>

extern int phy_printf(const char *format, ...);
extern uint32_t freq_get_i2c_data(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h, uint32_t i);

uint32_t phy_version_print(void)
{
    phy_printf("%d %d %d %d %d %d %d %s\\n", 1, 2, 3, 4, 5, SIXTH, 7, "eighth");
    return freq_get_i2c_data(11, 12, 13, 14, 15, 16, 17, EIGHTH, 19);
}
"""

    @need_tools
    def test_arguments_on_the_stack_are_compared(self):
        """Round 8.  The words a caller puts on its stack for a callee are compared where the callee's own code
        shows how many it reads, and printf arguments past the registers are compared from the format."""
        self.assertEqual(rom.stack_words("freq_get_i2c_data", "libphy.a", True), 3)
        self.assertEqual(rom.with_stack_words("iiiiii", "freq_get_i2c_data"), "iiiiiiiii")
        self.assertEqual(rom.with_stack_words("ii", "phyfun_slot_0x180"), "iixxxxii")             # the registers it does not read are not compared
        self.assertEqual(rom.with_stack_words("iii", "ets_delay_us"), "iii")                      # no stack words
        self.assertIsNone(rom.stack_words("wr_rx_gain_mem", "libphy.a", True))                    # it indexes its frame: not known, nothing added
        self.assertEqual(rom.with_stack_words("iiiiii", "wr_rx_gain_mem"), "iiiiii")
        self.assertIsNone(rom.stack_words("phy_printf", "libphy.a", True))
        kinds = rom.callee_kinds("libphy.a")
        self.assertEqual((kinds["freq_get_i2c_data"], kinds["phyfun_slot_0x180"], kinds["phy_printf"]), ("iiiiiiiii", "iiiiiiii", "f"))
        self.assertEqual(rom.stack_words("freq_get_i2c_data"), 3)                                 # rule R5 keeps the strict count
        spec = TARGETS["phy_version_print"]
        self.assertEqual(spec.callees["freq_get_i2c_data"], "iiiiiiiii")
        engine = engines.get("xtemu")
        seen = {}
        for label, sixth, eighth in (("as written", "6", "18"), ("sixth printf argument", "66", "18"), ("eighth callee argument", "6", "81")):
            with tempfile.TemporaryDirectory() as work:
                source = Path(work) / "stack.c"
                source.write_text(self.STACK.replace("SIXTH", sixth).replace("EIGHTH", eighth))
                built = build.build(Path(work), spec, source)
                runner = machine.Machine(built, "candidate", engine, spec)
                observed = machine.observe(runner, dict(args=()), 0)
                self.assertNotIn("fault", observed, label)
                seen[label] = [call[:-1] for call in observed["calls"]]
        printed, called = seen["as written"]
        self.assertEqual(printed, ("phy_printf", ("fmt", "%d %d %d %d %d %d %d %s\n", 1, 2, 3, 4, 5, 6, 7, ("str", "eighth"))))
        self.assertEqual(called, ("freq_get_i2c_data", 11, 12, 13, 14, 15, 16, 17, 18, 19))
        self.assertEqual(seen["sixth printf argument"][0][1][7], 66)                              # the first word on the stack
        self.assertEqual(seen["sixth printf argument"][1], called)
        self.assertEqual(seen["eighth callee argument"], [printed, called[:8] + (81,) + called[9:]])

    FRAME_INDEXED = ("esp_recover_efuse_data gen_rx_gain_table phy_analog_delay_cal phy_dig_ldo_cal phy_get_most_tpw "
                     "phy_rfcal_data_check_value pwr_limit_force ram_set_txcap_reg ram_wifi_tx_dig_gain rc_cal "
                     "register_chipv7_phy_init_param rfrx_sat_check rom_set_tx_gain_mem set_pbus_mem set_rx_gain_cal_dc "
                     "set_rx_gain_cal_iq set_rx_gain_table tx_gain_set wr_rx_gain_mem").split()

    FRAME_QUALIFIES = {"esp_recover_efuse_data": 0, "phy_get_most_tpw": 0, "rc_cal": 0,                     # round 10
                       "register_chipv7_phy_init_param": 0, "rom_set_tx_gain_mem": 0}

    @need_tools
    def test_real_callees_that_index_their_frame(self):
        """Rounds 9 and 10.  Of the 19 pinned libphy callees whose count round 8 left unknown because they index their
        own frame, none qualifies on the interval dataflow of round 9; with R4's loop clause (round 10) five do, each
        with count 0: esp_recover_efuse_data (a pointer stepped by 4 in an 8-pass loop, bytes [0, 32) of 64),
        phy_get_most_tpw (an index stepped by 1 in a 14-pass loop inside a branch loop, bytes [16, 30) of 64),
        rc_cal (pointers a1 + 8 and a1 + 0 stepped by 2 in two 4-pass loops, bytes [0, 16) of 64),
        register_chipv7_phy_init_param (a1 stepped by 1 in a 14-pass loop, read at +2: bytes [2, 16) of 64) and
        rom_set_tx_gain_mem (an index stepped by 2 in a 4-pass loop, bytes [0, 8) of 64).  The other 14 stay unknown.
        The ROM function behind g_phyFuns slot 0x104, rom_linear_to_db, qualifies: it copies a 16-byte table to
        [a1, a1 + 16) and reads one byte at a1 + extui(.., 0, 4), so its count is 0."""
        for name in self.FRAME_INDEXED:
            body = catalog.find(name, "libphy.a")
            facts = equiv.frame(catalog.instructions(body), body["offset"], catalog.branch_targets(body))
            self.assertTrue(any(offsets == equiv.ANY for offsets, _ in list(facts["loads"].values()) + list(facts["stores"].values())), name)
            self.assertEqual(rom.stack_words(name, "libphy.a", True), self.FRAME_QUALIFIES.get(name), name)
            self.assertIsNone(rom.stack_words(name, "libphy.a"), name)                            # rule R5 keeps the strict form
        body = catalog.find("wr_rx_gain_mem", "libphy.a")
        bounds = equiv.frame_bounds(catalog.instructions(body), body["offset"], rom._literal_words(body), catalog.branch_targets(body))
        self.assertEqual((bounds[0x62], bounds[0x97]), ((0, 7), (16, 0x7fffffff + 15)))           # the loop index is bounded; muluh's is not
        # set_rx_gain_table: a bound that passes its frame (entry a1, 544): bytes [484, 739]
        body = catalog.find("set_rx_gain_table", "libphy.a")
        bounds = equiv.frame_bounds(catalog.instructions(body), body["offset"], rom._literal_words(body), catalog.branch_targets(body))
        self.assertEqual(bounds[0x131], (484, 739))
        self.assertEqual(rom.stack_words("phyfun_slot_0x210", "libphy.a", True), 0)               # rom_set_tx_gain_mem, no override
        self.assertEqual(rom.stack_words("rom_linear_to_db", None, True), 0)
        self.assertIsNone(rom.stack_words("rom_linear_to_db", None))                              # rule R5 keeps the strict form
        self.assertEqual(rom.stack_words("phyfun_slot_0x104", "libphy.a", True), 0)
        self.assertEqual(rom.with_stack_words("iii", "phyfun_slot_0x104"), "iii")

    @need_tools
    def test_libcoexist_hole_sweep_closes_a_read_moved_across_a_call(self):
        """Round 8.  The hand-written libcoexist cases had no case in which coex_schm_lock changes the state the body
        loads after taking the lock, so a candidate that reads the phase index BEFORE the lock passed every one of
        them.  augment.py adds such cases (a value another case holds, so inside the hand-written domain)."""
        name = "coex_schm_curr_phase_get"
        row = json.loads((layout.HERE / "families" / "searched" / "libcoexist" / f"{name}.json").read_text())
        found = row["stats"]["hole_sweep"]
        self.assertGreaterEqual(found["callee_changed_cases"], 1)
        self.assertEqual(found["callee_changed_cases"], len(found["closed"]))
        spec = TARGETS[name]
        cases = list(spec.cases())
        swept = {index for index, case in enumerate(cases) if "hole sweep" in case.get("note", "")}
        self.assertEqual(len(swept), found["callee_changed_cases"] + found["distinct_result_cases"] + found["kept_value_cases"])
        added = {index for index in swept if "loads after the call" in cases[index]["note"]}      # the callee-changed ones
        self.assertEqual(len(added), found["callee_changed_cases"])
        self.assertTrue(all(any(model[0] == "POKE" for model in cases[index]["calls"]["coex_schm_lock"]) for index in added))
        source = Path(spec.smoke).read_text()
        read, lock = "    uint8_t index = coex_schm_env[4];\n", "    if (coex_schm_lock() != 0)\n"
        self.assertTrue(source.index(lock) < source.index(read))
        wrong = source.replace(read, "").replace(lock, read + lock)                    # the index is read before the lock is taken
        engine = engines.get("xtemu")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "wrong.c"
            path.write_text(wrong)
            built = build.build(Path(work), spec, path)
            retail, candidate = machine.Machine(built, "retail", engine, spec), machine.Machine(built, "candidate", engine, spec)
            differ = {index for index, case in enumerate(cases)
                      if machine.digest(machine.observe(retail, case, index)) != machine.digest(machine.observe(candidate, case, index))}
        self.assertTrue(differ)                                                        # caught now
        self.assertLessEqual(differ, added)                                            # and only by the cases the sweep added
        code_, receipt = self.grade(name, wrong, engine_names=["xtemu"])
        self.assertEqual((code_, receipt["outcome"]), (22, "behavior_failure"))
        self.assertEqual(self.grade(name, source, engine_names=["xtemu"])[0], 0)       # the correct source still passes
        # the sweep over all 97 fixtures (by field since round 9): every field the body loads again after a call is
        # covered by a hand-written case, closed by a case of the sweep, or listed open with the reason
        total = self.hole_sweep_totals()
        self.assertEqual(total["reloaded_fields"], total["covered_by_a_case"] + total["callee_changed_cases"] + total["no_other_value_in_the_cases"]
                         + total["no_visible_effect"] + total["not_tried_case_limit"])
        self.assertGreater(total["callee_changed_cases"], 100)

    def hole_sweep_totals(self):
        total = collections.Counter()
        for path in sorted((layout.HERE / "families" / "searched" / "libcoexist").glob("*.json")):
            found = json.loads(path.read_text())["stats"]["hole_sweep"]
            total.update({key: value for key, value in found.items() if isinstance(value, int)})
            total["open"] += len(found["open"])
            self.assertEqual(len(found["fields"]), found["reloaded_fields"], path.name)
        return total

    def differing_cases(self, name, wrong):
        """(the cases of the fixture, the indexes at which the source `wrong` differs from retail), xtemu."""
        spec = TARGETS[name]
        cases = list(spec.cases())
        engine = engines.get("xtemu")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "wrong.c"
            path.write_text(wrong)
            built = build.build(Path(work), spec, path)
            retail, candidate = machine.Machine(built, "retail", engine, spec), machine.Machine(built, "candidate", engine, spec)
            differ = {index for index, case in enumerate(cases)
                      if machine.digest(machine.observe(retail, case, index)) != machine.digest(machine.observe(candidate, case, index))}
        return cases, differ

    @need_tools
    def test_libcoexist_second_values_close_a_table_read_moved_before_the_call(self):
        """Round 9, item 2(a).  coex_core_request loads coex_pti_tab[event] after coex_core_timer_idx_get; the cases held
        one value in each byte it loads, so the sweep had nothing to have the callee put there.  With the retail table
        as a second value (hand cases) it adds cases in which the callee changes the byte, and a source that reads the
        table before the call is rejected, by those cases only."""
        name = "coex_core_request"
        member = catalog.members("libcoexist.a")["coexist_core.o"]
        symbol = next(one for one in member.symbols if one.name == "coex_pti_tab")
        self.assertEqual(bytes(member.sections[symbol.shndx].data[symbol.value:symbol.value + symbol.size]), coexist.RETAIL_PTI)
        self.assertTrue(all(value < 16 for value in coexist.RETAIL_PTI))
        found = json.loads((layout.HERE / "families" / "searched" / "libcoexist" / f"{name}.json").read_text())["stats"]["hole_sweep"]
        self.assertEqual((found["reloaded_fields"], found["callee_changed_cases"], len(found["open"])), (3, 3, 0))
        source = Path(TARGETS[name].smoke).read_text()
        call, use = "    uint32_t index = coex_core_timer_idx_get(event);\n", "(uint8_t)mode, coex_pti_tab[event], delay"
        self.assertTrue(call in source and use in source)
        wrong = source.replace(call, "    uint8_t pti = coex_pti_tab[event];\n" + call).replace(use, "(uint8_t)mode, pti, delay")
        cases, differ = self.differing_cases(name, wrong)
        added = {index for index, case in enumerate(cases) if "which the body loads after the call" in case.get("note", "")}
        self.assertEqual(len(added), 3)
        self.assertEqual(differ, added)                                               # caught by each of them, and by nothing else
        self.assertEqual(self.grade(name, wrong, engine_names=["xtemu"])[1]["outcome"], "behavior_failure")
        self.assertEqual(self.grade(name, source, engine_names=["xtemu"])[0], 0)

    @need_tools
    def test_libcoexist_two_answers_and_a_kept_pointer_in_change_phase(self):
        """Round 9, items 2(c) and 2(d), coex_schm_change_phase.  (c) Both loop questions are asked only when the first
        is answered yes on a one-phase scheme, and every such case answered yes twice: a source that settles the second
        question with the first answer passed.  (d) The body keeps the scheme pointer it read under the lock for the
        count, the period and the duration, and loads coex_schm_env+0 again only for the flags: a source that reads
        the pointer again for the duration passed, because no case changed it before the timer was armed."""
        name = "coex_schm_change_phase"
        source = Path(TARGETS[name].smoke).read_text()
        second = "                else if (coex_schm_is_loop_allowed() == 0)\n"
        self.assertIn(second, source)
        wrong = source.replace(second, "                else if (coex_schm_is_loop_allowed() == 0 && !(restart == 0 && reset != 0))\n")
        cases, differ = self.differing_cases(name, wrong)
        two = {index for index, case in enumerate(cases) if "loop allowed at the first question and refused at the second" in case.get("note", "")}
        self.assertEqual(len(two), 3)
        self.assertLessEqual(two, differ)
        answers = lambda case: tuple((case.get("returns", {}).get("coex_schm_is_loop_allowed") or [None, None])[:2])
        self.assertTrue(all(answers(cases[index]) == (1, 0) for index in differ))     # only where the two answers differ that way
        duration = "scheme[1] * ENV32(12) * scheme[2 + 4 * index], 0);"
        self.assertIn(duration, source)
        wrong = source.replace(duration, "((const uint8_t *)ENV32(0))[1] * ENV32(12) * ((const uint8_t *)ENV32(0))[2 + 4 * index], 0);")
        cases, differ = self.differing_cases(name, wrong)
        kept = {index for index, case in enumerate(cases) if "scheme pointer changes while the timer is disarmed" in case.get("note", "")}
        self.assertEqual(len(kept), 2)
        self.assertLessEqual(kept, differ)
        disarm = lambda case: any(model[0] == "POKE" for model in case.get("calls", {}).get("coa_slot_0x34", ()))
        loop = lambda case: any(model[0] == "POKE" for model in case.get("calls", {}).get("coex_schm_is_loop_allowed", ()))
        self.assertTrue(all(disarm(cases[index]) or loop(cases[index]) for index in differ))       # only where a callee changes state before the timer is armed
        found = json.loads((layout.HERE / "families" / "searched" / "libcoexist" / f"{name}.json").read_text())["stats"]["hole_sweep"]
        self.assertEqual((found["result_pairs_the_same_in_every_case"], len(found["open"])), (0, 0))
        self.assertEqual(found["kept_value_bytes"], found["kept_value_bytes_changed_in_a_case"])

    @need_tools
    def test_libcoexist_kept_value_sweep_closes_a_read_moved_after_the_call(self):
        """Round 9, item 2(d): the third hole class, as phy_prepare does it for libphy.  coex_schm_status_get reads a
        status word under the lock and returns it after the unlock.  The hand-written cases have coex_schm_unlock change
        the word at +8 only, so a source that reads the word at +10 after the unlock passed.  The sweep has the callee
        change every byte the body loaded before the call and does not load again."""
        name = "coex_schm_status_get"
        source = Path(TARGETS[name].smoke).read_text()
        read, unlock = "    case 2: value = *(const uint16_t *)(coex_schm_env + 10); break;\n", "    coex_schm_unlock();\n"
        self.assertTrue(read in source and unlock in source)
        wrong = source.replace(read, "    case 2: value = 0xFFFFFFFF; break;\n").replace(
            unlock, unlock + "    if (value == 0xFFFFFFFF)\n        value = *(const uint16_t *)(coex_schm_env + 10);\n")
        cases, differ = self.differing_cases(name, wrong)
        added = {index for index, case in enumerate(cases) if "does not load again" in case.get("note", "")}
        self.assertTrue(differ)
        self.assertLessEqual(differ, added)                                           # caught only by kept-value cases
        self.assertTrue(all(cases[index]["args"][0] == 2 for index in differ))
        self.assertEqual(self.grade(name, wrong, engine_names=["xtemu"])[1]["outcome"], "behavior_failure")
        self.assertEqual(self.grade(name, source, engine_names=["xtemu"])[0], 0)
        # over all 97 fixtures: every byte a body keeps across a call is changed by that callee in some case, and no
        # field a body loads again after a call is left open
        total = self.hole_sweep_totals()
        self.assertEqual(total["kept_value_bytes"], total["kept_value_bytes_changed_in_a_case"])
        self.assertEqual((total["kept_value_not_admitted"], total["open"], total["result_pairs_left"]), (0, 0, 0))
        self.assertGreater(total["kept_value_cases"], 150)
        # a field the sweep leaves to a hand-written case really has one in which a kept old value would be seen
        covered = 0
        for path in sorted((layout.HERE / "families" / "searched" / "libcoexist").glob("*.json")):
            if json.loads(path.read_text())["stats"]["hole_sweep"]["covered_by_a_case"]:
                for field, shows in augment.covered_fields(path.stem).items():
                    self.assertTrue(shows, (path.stem, field))
                    covered += 1
        self.assertEqual(covered, total["covered_by_a_case"])

    @need_tools
    def test_a_stale_run_is_the_body_with_a_kept_field(self):
        """Round 10.  Reach.observe_stale runs the retail body with its loads of a field answered, once a callee has
        been called, by what the field held before that call.  That is the candidate the callee-changed cases are for:
        on coex_core_request it gives the very observation of the source that reads coex_pti_tab before the call."""
        name = "coex_core_request"
        spec = TARGETS[name]
        cases = list(spec.cases())
        source = Path(spec.smoke).read_text()
        wrong = source.replace("    uint32_t index = coex_core_timer_idx_get(event);\n",
                               "    uint8_t pti = coex_pti_tab[event];\n    uint32_t index = coex_core_timer_idx_get(event);\n").replace(
            "(uint8_t)mode, coex_pti_tab[event], delay", "(uint8_t)mode, pti, delay")
        self.assertNotEqual(wrong, source)
        engine = engines.get("xtemu")
        changed = [index for index, case in enumerate(cases) if "which the body loads after the call" in case.get("note", "")]
        self.assertEqual(len(changed), 3)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "wrong.c"
            path.write_text(wrong)
            built = build.build(Path(work), spec, path)
            retail = machine.Machine(built, "retail", engine, spec, track=True)
            candidate = machine.Machine(built, "candidate", engine, spec)
            reach = phy_prepare.Reach(retail)
            table = retail.resolve("coex_pti_tab")
            for index, case in enumerate(cases):
                if "fault" in machine.observe(retail, case, index):
                    continue
                event = case["args"][1]
                fresh = reach.observe(case, index)
                stale = reach.observe_stale(case, index, "coex_core_timer_idx_get", [table + event])
                self.assertEqual(machine.digest(fresh), machine.digest(machine.observe(retail, case, index)))       # the hooks change nothing
                self.assertEqual(machine.digest(stale), machine.digest(machine.observe(candidate, case, index)), index)
                self.assertEqual(bool(phy_prepare.differences(fresh, stale)), index in changed, index)
                if index in changed:
                    self.assertEqual(phy_prepare.differences(fresh, stale), ["the calls"])
                # a byte the callee does not change, kept: nothing to see
                other = table + (event + 1) % 43
                self.assertEqual(phy_prepare.differences(fresh, reach.observe_stale(case, index, "coex_core_timer_idx_get", [other])), [])
            # the kept value follows the body up to the call: a store by the body before it is what the candidate read
            self.assertEqual((reach.stale, reach.stale_after), ({}, None))

    def test_a_changed_pointer_takes_its_object_from_the_case_that_built_it(self):
        """Round 10, 2a: a state no real caller produces can reject correct C.  When a callee-changed case changes a
        pointer, the object behind the new pointer is the one the donor case built, never what the base case happens
        to hold there."""
        fake = types.SimpleNamespace(resolve=lambda key: layout.ARENA + key if isinstance(key, int) else layout.ARENA + 0x8000 + int(key.partition("+")[2] or "0", 0),
                                     blob=lambda value: bytes(value))
        scheme, other = bytes([4, 3]) + bytes(range(24)), bytes([6, 7]) + bytes(range(100, 124))
        donor = dict(memory={"env": (layout.ARENA + 0x180).to_bytes(4, "little"), 0x100: scheme, 0x180: other})
        base = dict(memory={"env": (layout.ARENA + 0x100).to_bytes(4, "little"), 0x100: scheme})
        self.assertTrue(phy_prepare.arena_pointer(layout.ARENA + 0x180))
        self.assertFalse(phy_prepare.arena_pointer(0) or phy_prepare.arena_pointer(0x3FC00A00) or phy_prepare.arena_pointer(layout.CALLBACKS))
        self.assertEqual(phy_prepare.pointee(fake, donor, base, layout.ARENA + 0x180), {0x180: other})
        self.assertEqual(phy_prepare.pointee(fake, donor, base, layout.ARENA + 0x185), {0x180: other})        # into the object
        self.assertIsNone(phy_prepare.pointee(fake, donor, base, layout.ARENA + 0x200))                      # the donor builds nothing there
        self.assertIsNone(phy_prepare.pointee(fake, base, base, layout.ARENA + 0x180))
        self.assertIsNone(phy_prepare.pointee(fake, donor, dict(memory={0x190: b"\xee" * 4}), layout.ARENA + 0x180))   # the base has other bytes there
        self.assertEqual(phy_prepare.pointee(fake, donor, dict(memory={0x180: other}), layout.ARENA + 0x180), {0x180: other})
        trial = phy_prepare.with_models(base, "f", phy_prepare.poke_models({layout.ARENA + 0x8000 + i: byte for i, byte in
                                                                            enumerate((layout.ARENA + 0x180).to_bytes(4, "little"))}),
                                        phy_prepare.pointee(fake, donor, base, layout.ARENA + 0x180))
        self.assertEqual(trial["calls"], {"f": [("POKE", 0x8000, (layout.ARENA + 0x180).to_bytes(4, "little"))]})
        self.assertEqual(trial["memory"][0x180], other)
        self.assertEqual(base["memory"].get(0x180), None)                                                 # the base case itself is not touched
        self.assertEqual(phy_prepare.poke_models({layout.ARENA + 4: 1, layout.ARENA + 5: 2, layout.ARENA + 9: 3, ("arg", "f", 0, 1, 2): 7}),
                         [("POKE", 4, b"\x01\x02"), ("POKE", 9, b"\x03"), ("POKE", ("arg", "f", 0, 1, 2), b"\x07")])

    @need_tools
    def test_libcoexist_changed_pointers_point_at_built_objects(self):
        """Round 10, item 2.  Every field of libcoexist that holds an arena pointer and is changed by a callee in a case
        of the sweep comes with the object of the case that built it; the two coex_schm_env+0 fields of round 9 among
        them.  No sweep case leaves a field pointing at memory the case does not set."""
        seen = {}
        for path in sorted((layout.HERE / "families" / "searched" / "libcoexist").glob("*.json")):
            for field in json.loads(path.read_text())["stats"]["hole_sweep"]["fields"]:
                if "pointee" in field:
                    seen[(path.stem, field["callee"], field["field"])] = field
        self.assertEqual(len(seen), 7)
        self.assertTrue({("coex_schm_change_phase", "coa_slot_0x34", "coex_schm_env+0x0"),
                         ("coex_schm_change_phase", "coex_schm_is_loop_allowed", "coex_schm_env+0x0")} <= set(seen))
        for (name, callee, _), field in seen.items():
            cases = list(TARGETS[name].cases())
            donor, closing = cases[field["pointee"]["case"]], int(field["state"].split()[2])
            self.assertNotIn("hole sweep", donor.get("note", ""))                         # a hand-written case built the object
            kept = next(case for case in cases if "hole sweep" in case.get("note", "") and f"the one case {field['pointee']['case']} builds" in case["note"]
                        and any(model[0] == "POKE" for model in case["calls"].get(callee, ())) and case.get("args") == cases[closing].get("args")
                        and all(case["memory"].get(key) == value for key, value in cases[closing].get("memory", {}).items()))
            for key in (key for key in donor["memory"] if isinstance(key, int)):
                if any(f"arena+{key:#x}" == entry for entry in field["pointee"]["entries"]):
                    self.assertEqual(kept["memory"][key], donor["memory"][key])           # the donor's object, byte for byte
            self.assertEqual(augment.unbuilt_pointers(name), [])
        # the second scheme of the two round 9 fields is the 26-byte scheme a hand-written case sets at arena+0x180
        field = seen[("coex_schm_change_phase", "coa_slot_0x34", "coex_schm_env+0x0")]
        self.assertEqual(field["pointee"]["entries"], {"arena+0x180": 26})

    def test_libphy_callee_changed_cases_are_keyed_by_field(self):
        """Round 10, item 1.  phy_prepare.search keys a field the body loads again after a call by the callee and the
        load's own address and width, as augment.py does for libcoexist: every such field of a ready fixture has a
        case in which a kept value would be seen, or the case of before round 10 and the words `not seen`, or is
        listed open.  Two fields of one aligned word each get their own case."""
        states, split, shows, results = collections.Counter(), [], collections.Counter(), collections.Counter()
        for path in sorted((layout.HERE / "families" / "searched" / "libphy").glob("*.json")):
            stored = json.loads(path.read_text())
            if stored.get("status") != "ready":
                continue
            fields = stored["stats"]["callee_changed_fields"]
            kept = [field for field in fields if field["state"].startswith(("closed", "not seen"))]
            self.assertEqual(len(kept), stored["stats"]["callee_changed_cases"], path.stem)
            self.assertGreater(stored["stats"]["field_steps_left"], 0, path.stem)          # no field went untried for the step limit
            numbers = [int(re.search(r"case (\d+)", field["state"]).group(1)) for field in kept]
            self.assertEqual(len(set(numbers)), len(numbers), path.stem)                    # a case of its own for each
            cases = stored["cases"]
            for field, number in zip(kept, numbers):
                models = cases[number]["calls"][field["callee"]]
                self.assertTrue(any(model[0] == "POKE" for model in models), (path.stem, field))
                states[field["state"].split(":")[0]] += 1
                shows.update(field.get("a_stale_read_shows_in", ()))
            states.update(field["state"].split(":")[0] for field in fields if field not in kept)
            words = collections.Counter((field["callee"], field["field"].partition("+")[0], int(field["field"].partition("+")[2] or "0", 0) & ~3)
                                        for field in kept if "+" in field["field"] and not field["field"].startswith("frame"))
            split += [(path.stem, word) for word, count in words.items() if count > 1]
            # round 10, item 2: no libphy field holds an address of fixture memory, so no pointee had to be modelled
            self.assertFalse([field for field in fields if "pointee_from_case" in field or "pointer" in field["state"]], path.stem)
            for case in cases:
                for callee, values in (case.get("returns") or {}).items():
                    if isinstance(values, list) and len(values) > 1:
                        results["rising from 0" if values == list(range(len(values))) else "other"] += 1
        self.assertGreater(states["closed"], 100)
        self.assertEqual(set(states), {"closed", "not seen"})                               # nothing open, nothing left for a limit
        # s3-oracle-fix: rf_cal_data_recovery's four memcpy fields keep their carried cases as `not seen` (they were
        # `open` while a carried case could not be admitted twice), and pwr_limit_force's one
        self.assertLess(states["not seen"], 8)
        self.assertTrue(any(name == "get_temp_init" for name, _ in split) and any(name == "phy_tx_gain_print" for name, _ in split), split[:6])
        self.assertTrue(shows["the calls"] and shows["memory"])
        self.assertTrue(results["rising from 0"])                                           # the counting order of the callee results

    def test_a_hand_written_classification_counts_only_while_its_facts_hold(self):
        """Round 9.  families/phy_hand.py holds a class (a) argument no prover rule derives (rfcal_rxiq: `l8ui a2, a1, 0`
        -> `l16ui a2, a1, 0` before the return of a void body).  It names one mutant, and it is dropped as soon as a
        fact its text states no longer re-derives from the pinned body or the fixture: then the mutant is unclassified."""
        from oracle.families import phy_hand
        name = "rfcal_rxiq"
        body = catalog.find(name, "libphy.a")
        code, entry, indirect = catalog.instructions(body), body["offset"], catalog.branch_targets(body)
        stored = json.loads((layout.HERE / "families" / "searched" / "libphy" / f"{name}.json").read_text())
        fields = stored["spec"]
        mutation = dict(at=0x5E, key="221100", was="l8ui a2, a1, 0", now="l16ui a2, a1, 0")
        got, dropped = phy_hand.classification(name, mutation, code, entry, indirect, fields)
        self.assertEqual((set(got), got["cls"], dropped), ({"mutant", "cls", "argument"}, "equivalent", []))
        self.assertIsNone(equiv.rule_of(got["argument"]))                             # no rule: the sheet says hand-written
        self.assertIn("conditional on the void basis", got["argument"])
        # one mutant only: another replacement, another instruction, another body
        for other in (dict(mutation, key="221200"), dict(mutation, at=0x58), dict(mutation, now="l16si a2, a1, 0")):
            self.assertEqual(phy_hand.classification(name, other, code, entry, indirect, fields), (None, []))
        self.assertEqual(phy_hand.classification("rfcal_txiq", mutation, code, entry, indirect, fields), (None, []))

        def without(fact, code=code, indirect=indirect, fields=fields):
            got, dropped = phy_hand.classification(name, mutation, code, entry, indirect, fields)
            self.assertIsNone(got)
            self.assertTrue(any(fact in reason for reason in dropped), dropped)

        def patched(offset, **changes):
            def copy(one):
                twin = types.SimpleNamespace(name=one.name, ops=tuple(one.ops), pc=one.pc, size=one.size, raw=one.raw, text=one.text)
                if one.pc - entry == offset:
                    twin.__dict__.update(changes)
                return twin
            return [copy(one) for one in code]
        # the void basis: a compared result, a caller that reads a10, an address that is taken, no caller at all
        without("the void basis", fields=dict(fields, ret="uint32_t"))
        for change in (dict(callers_reading_a10=1), dict(address_taken=True), dict(basis="declared-void"), dict(calls=0)):
            without("the void basis", fields=dict(fields, ret_evidence=dict(fields["ret_evidence"], **change)))
        # the body: a branch, a1 moved, another load at +0x58, a reader of a2 other than the s8i before the return
        without("no branch", code=patched(0x3C, name="beqz", ops=(2, entry + 0x58)))
        without("no branch", indirect=[entry + 0x58])
        without("the frame", code=patched(0x3C, name="addi", ops=(1, 1, 16)))
        without("the frame", code=patched(0x0, ops=(1, 64)))
        without("the tail", code=patched(0x58, ops=(2, 1, 2)))
        without("the tail", code=patched(0x61, name="s16i"))
        without("the return", code=patched(0x64, name="nop.n"))
        self.assertEqual(phy_hand.classification(name, mutation, patched(0x3C), entry, indirect, fields)[1], [])     # the copy itself holds
        # the stored fixture: that one survivor is hand-written, and the classes it had kept from being swept leave nothing
        # s3-oracle-fix: since the merge of rule R6 (load-width clause) the prover derives this survivor itself, and the
        # search consults a hand-written entry only where the prover has no argument: the stored fixture has none
        self.assertEqual((stored["status"], stored["unclassified"], stored["stats"]["hand_written_survivors"], stored["stats"]["hand_entries_dropped"]),
                         ("ready", [], 0, []))
        self.assertEqual([equiv.rule_of(entry_["argument"]) for entry_ in stored["survivors"]["0x5e"]], ["R6"])
        swept = stored["stats"]["sweep"]
        self.assertEqual((swept["instruction"]["hand_written"], swept["immediate"]["unclassified"], swept["literal"]["unclassified"]), (0, 0, 0))
        self.assertTrue(swept["immediate"]["tried"] and swept["literal"]["tried"])
        # a hand entry is used only by the body it names: every other stored libphy fixture has at most as many hand-written
        # survivors as phy_hand lists for it (none for a body it does not list)
        for path in sorted((layout.HERE / "families" / "searched" / "libphy").glob("*.json")):
            if path.stem != name:
                used = (json.loads(path.read_text()).get("stats") or {}).get("hand_written_survivors") or 0
                self.assertLessEqual(used, len(phy_hand.ENTRIES.get(path.stem, ())), path.name)

    def test_the_tier_1_hand_entries_hold_on_their_pinned_bodies_and_on_nothing_else(self):
        """Tier 1 (s3 hand lane): every hand-written class (a) entry other than rfcal_rxiq's re-derives its facts from its
        pinned body and stored fixture, carries no prover rule, names one mutant only, and is dropped (with a reason) once
        the mutated instruction or the control flow it states differs, or (rxiq_get_mis) once the void basis goes."""
        from oracle.families import phy_hand
        libphy = layout.HERE / "families" / "searched" / "libphy"
        for name, entries in sorted(phy_hand.ENTRIES.items()):
            if name == "rfcal_rxiq":
                continue
            body = catalog.find(name, "libphy.a")
            code, entry, indirect = catalog.instructions(body), body["offset"], catalog.branch_targets(body)
            fields = json.loads((libphy / f"{name}.json").read_text())["spec"]

            def patched(offset, code=code, entry=entry, **changes):
                def copy(one):
                    twin = types.SimpleNamespace(name=one.name, ops=tuple(one.ops), pc=one.pc, size=one.size, raw=one.raw)
                    if one.pc - entry == offset:
                        twin.__dict__.update(changes)
                    return twin
                return [copy(one) for one in code]
            for one in entries:
                mutation = dict(at=one["at"], key=one["mutant"], was=one["was"], now=one["now"])
                got, dropped = phy_hand.classification(name, mutation, code, entry, indirect, fields)
                self.assertEqual((got and got["cls"], dropped), ("equivalent", []), (name, hex(one["at"])))
                self.assertIsNone(equiv.rule_of(got["argument"]))
                self.assertEqual(phy_hand.classification(name, dict(mutation, key="000000"), code, entry, indirect, fields), (None, []))
                for broken in (patched(one["at"], name="nop.n", ops=()), patched(one["at"], name="j", ops=(entry,))):
                    got, dropped = phy_hand.classification(name, mutation, broken, entry, indirect, fields)
                    self.assertIsNone(got, (name, hex(one["at"])))
                    self.assertTrue(dropped and all(reason.startswith(f"{name} {one['at']:#x}") for reason in dropped), dropped)
        # review 03: a call of another width (call4/call12/callx0 rotate differently) drops every entry of the body
        widths = 0
        for name, entries in sorted(phy_hand.ENTRIES.items()):
            if name == "rfcal_rxiq":
                continue
            body = catalog.find(name, "libphy.a")
            code, entry, indirect = catalog.instructions(body), body["offset"], catalog.branch_targets(body)
            call = next((one for one in code if one.name == "callx8"), None)
            if call is None:
                continue
            fields = json.loads((libphy / f"{name}.json").read_text())["spec"]
            broken = [types.SimpleNamespace(name="callx4" if one is call else one.name, ops=tuple(one.ops), pc=one.pc, size=one.size,
                                            raw=one.raw) for one in code]
            one = entries[0]
            got, dropped = phy_hand.classification(name, dict(at=one["at"], key=one["mutant"], was=one["was"], now=one["now"]),
                                                   broken, entry, indirect, fields)
            self.assertIsNone(got, name)
            self.assertTrue(any("call8 or callx8" in reason for reason in dropped), dropped)
            widths += 1
        self.assertGreater(widths, 0)
        body = catalog.find("rxiq_get_mis", "libphy.a")
        fields = json.loads((libphy / "rxiq_get_mis.json").read_text())["spec"]
        for one in phy_hand.ENTRIES["rxiq_get_mis"]:
            mutation = dict(at=one["at"], key=one["mutant"], was=one["was"], now=one["now"])
            got, dropped = phy_hand.classification("rxiq_get_mis", mutation, catalog.instructions(body), body["offset"],
                                                   catalog.branch_targets(body), dict(fields, ret="uint32_t"))
            self.assertIsNone(got)
            self.assertTrue(any("the void basis" in reason for reason in dropped), dropped)

    @need_tools
    def test_a_flip_revokes_the_ledger_entry_and_counts_it_nowhere(self):
        """Round 11 (2a): a regrade that rejects the bytes a worker's entry cites REVOKES the entry.  Planted: the source
        of coex_core_request that reads coex_pti_tab before the call (rejected by the round 9 cases) is registered as
        accepted, in a temporary ledger and attempt log, and regraded.  The entry stays listed with the id of the
        REGRADE row, is counted nowhere, and the flip is printed on a line of its own.  The real files are not touched."""
        name, pilot = "coex_core_request", "planted-pilot"
        spec = TARGETS[name]
        source = Path(spec.smoke).read_text()
        wrong = source.replace("    uint32_t index = coex_core_timer_idx_get(event);\n",
                               "    uint8_t pti = coex_pti_tab[event];\n    uint32_t index = coex_core_timer_idx_get(event);\n").replace(
            "(uint8_t)mode, coex_pti_tab[event], delay", "(uint8_t)mode, pti, delay")
        self.assertNotEqual(wrong, source)
        real = (ledger.LEDGER.read_bytes(), ledger.ATTEMPTS.read_bytes())
        code_, accepted = self.grade(name, source, engine_names=["xtemu"])
        self.assertEqual((code_, accepted["outcome"]), (0, "accepted"))
        with tempfile.TemporaryDirectory() as work:
            work = Path(work)
            root, bad = work / "evidence", work / f"{name}.c"
            bad.write_text(wrong)
            digest = hashlib.sha256(bad.read_bytes()).hexdigest()
            original = root / pilot / "graded" / "a" / f"{name}.json"
            original.parent.mkdir(parents=True)
            from oracle import bundle
            receipt = dict(accepted, source_sha256=digest,                    # the grade the bad bytes are registered with: accepted
                           source_closure_sha256=bundle.closure_sha256(bad))
            original.write_text(json.dumps(receipt, default=list))
            (root / pilot / "frozen.json").write_text(json.dumps(dict(submissions={f"a/{name}": dict(path=str(bad), sha256=digest)})))
            book_path, log_path = work / ledger.LEDGER.name, work / ledger.ATTEMPTS.name
            book = ledger.empty()
            book["entries"][name] = ledger.entry_from_receipt(receipt, str(bad), str(original), spec.contract, notes="planted")
            was = book["entries"][name]["evidence_strength"]
            ledger.save(book, book_path)
            ledger.append_attempt(ledger.attempt_row(receipt, f"{pilot}/{name}", "planted model", str(original), pilot), log_path)
            self.assertEqual((ledger.check(book), ledger.attempt_counts(ledger.attempts(log_path))), (1, ({pilot: {"accepted": 1}}, 0)))
            self.assertIn("1 entries", ledger.summary(book, ledger.attempts(log_path)))
            self.assertIn("revoked 0", ledger.summary(book, ledger.attempts(log_path)))

            with contextlib.redirect_stdout(io.StringIO()):
                results = regrade.grade(pilot, "a", [name], engine_names=["xtemu"], label="t", root=root)
            self.assertEqual(results[name][0], "behavior_failure")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                flips = regrade.record(pilot, "a", [name], "planted flip", label="t", root=root, book_path=book_path, log_path=log_path)
            row_id = f"{pilot}/{name}#regrade-1"
            printed = out.getvalue().splitlines()
            self.assertEqual(printed[0], f"{row_id}: accepted -> behavior_failure")
            self.assertEqual((len(flips), len(printed)), (1, 2))
            self.assertTrue(printed[1].startswith(f"FLIP {row_id}: accepted -> behavior_failure; ledger entry {name} REVOKED"), printed[1])   # its own line

            book, rows = ledger.load(book_path), ledger.attempts(log_path)
            entry = book["entries"][name]                                     # still listed
            self.assertEqual((entry["evidence_strength"], entry["revoked"]["regrade"], entry["revoked"]["outcome"], entry["revoked"]["was"]),
                             ("revoked", row_id, "behavior_failure", was))
            self.assertIn(ledger.REVOKED, entry["strength_blockers"])
            self.assertIn(f"REVOKED: the cited bytes were rejected on regrade ({row_id}", entry["notes"])
            self.assertEqual((len(rows), rows[1]["regrade_of"], rows[1]["outcome"]), (2, f"{pilot}/{name}", "behavior_failure"))
            # counted nowhere: the check's total, the entries that count, the summary line, the attempt counts, readiness
            self.assertEqual((ledger.check(book), ledger.counted(book), list(ledger.revoked(book))), (0, {}, [name]))
            line = ledger.summary(book, rows)
            self.assertIn("0 entries", line)
            self.assertNotIn("worker 1", line)
            self.assertIn("revoked 1 (listed, counted nowhere)", line)
            self.assertIn(f"revoked: {name} by {row_id}", line)
            self.assertEqual(ledger.attempt_counts(rows), ({pilot: {"revoked": 1}}, 1))
            reviewed, gone = ready.reviewed_bodies(book)
            identity = tuple(catalog.identity(spec.body))
            self.assertNotIn(identity, reviewed)
            self.assertEqual(gone[identity][0], name)
            # it stays revoked and listed: a hold leaves it, a second rejecting regrade changes nothing, and only an accepted
            # worker submission may take its place
            self.assertEqual(ledger.hold(json.loads(json.dumps(entry)), "x")["evidence_strength"], "revoked")
            self.assertTrue(ledger.replaceable(entry))
            self.assertEqual(ledger.revoke(json.loads(json.dumps(entry)), "another#regrade-2", "behavior_failure")["revoked"]["regrade"], row_id)
            # what the check refuses: a revoked entry that claims a strength, one without its mark, one whose REGRADE row is
            # not in the log, a revoked coordinator smoke entry, a revocation by an accepting row
            for change in (dict(evidence_strength="strong"), dict(strength_blockers=[]), dict(source_kind="coordinator-smoke")):
                broken = json.loads(json.dumps(book))
                broken["entries"][name].update(change)
                with self.assertRaises(ValueError):
                    ledger.check(broken)
            unmarked = json.loads(json.dumps(book))
            del unmarked["entries"][name]["revoked"]
            with self.assertRaises(ValueError):
                ledger.check(unmarked)
            with self.assertRaises(ValueError):
                ledger.revoked_rows(book, rows[:1])
            with self.assertRaises(ValueError):
                ledger.revoked_rows(book, [rows[0], dict(rows[1], outcome="accepted")])
            fresh = ledger.entry_from_receipt(receipt, str(bad), str(original), spec.contract)
            with self.assertRaises(ValueError):
                ledger.revoke(fresh, row_id, "accepted")
            with self.assertRaises(ValueError):
                ledger.revoke(ledger.entry_from_receipt(accepted, str(spec.smoke), str(original), spec.contract, smoke=True), row_id, "behavior_failure")
        self.assertEqual((ledger.LEDGER.read_bytes(), ledger.ATTEMPTS.read_bytes()), real)       # the real ledger and log are as they were
        # the real ledger: nothing is revoked, and the figures are what they were
        book = ledger.load()
        self.assertEqual((ledger.revoked(book), ledger.check(book)), ({}, len(book["entries"])))

    def test_a_regrade_row_is_not_an_attempt(self):
        """The same frozen bytes graded again under a corrected fixture: a row that points to the original attempt."""
        receipt = dict(function="write_rfpll_sdm", archive_sha256="a" * 64, member="phy_rfpll.o", section=".text.write_rfpll_sdm", offset=4,
                       outcome="accepted", source_sha256="b" * 64)
        body = [receipt["archive_sha256"], receipt["member"], receipt["section"], receipt["offset"]]
        original = dict(at="t", body=body, cohort="sol-codex-pilot-02", cost_usd="0", evidence="e/graded/a/write_rfpll_sdm.json",
                        function="write_rfpll_sdm", id="sol-codex-pilot-02/write_rfpll_sdm", model="m", outcome="behavior_failure")
        row = ledger.regrade_row(receipt, original, "e/regraded/write_rfpll_sdm.json", "fixture void basis corrected")
        self.assertEqual((row["regrade_of"], row["cohort"], row["source_sha256"], row["reason"], row["outcome"], row["model"], row["id"]),
                         (original["id"], "sol-codex-pilot-02", "b" * 64, "fixture void basis corrected", "accepted", "m",
                          "sol-codex-pilot-02/write_rfpll_sdm#regrade-1"))
        self.assertTrue(ledger.is_regrade(row))
        self.assertFalse(ledger.is_regrade(original))
        with self.assertRaises(ValueError):
            ledger.regrade_row(receipt, row, "e", "again")                                     # never a regrade of a regrade
        with self.assertRaises(ValueError):
            ledger.regrade_row(dict(receipt, function="other"), original, "e", "another body")
        smoke = dict(original, cohort="coordinator-smoke", id="pilot/write_rfpll_sdm", outcome="accepted")
        counts, regrades = ledger.attempt_counts([original, row, smoke])
        self.assertEqual((counts, regrades), ({"sol-codex-pilot-02": {"behavior_failure": 1}, "coordinator-smoke": {"accepted": 1}}, 1))
        attempted = ready.attempted_bodies([original, row, smoke])
        self.assertEqual(attempted, {tuple(body): [original, smoke]})                          # ready.py sees one worker attempt, not two
        self.assertEqual(ready.attempted_bodies([row]), {})
        # the checked-in log: every regrade row points to a row of the same body, cohort and bytes that is not a regrade
        rows = ledger.attempts()
        by_id = {item["id"]: item for item in rows if not ledger.is_regrade(item)}
        for item in rows:
            if ledger.is_regrade(item):
                first = by_id[item["regrade_of"]]
                self.assertEqual((first["body"], first["cohort"], first["function"]), (item["body"], item["cohort"], item["function"]))
                self.assertEqual(json.loads((layout.REPO / first["evidence"]).read_text())["source_sha256"], item["source_sha256"])
                self.assertTrue((layout.REPO / item["evidence"]).is_file())

    def test_result_only_smoke_mutants_follow_the_result_decision(self):
        """A mutant that changes only the value returned is wrong C only while the fixture compares the result."""
        self.assertIn("returns 0", phy_smoke.MUTANTS["write_rfpll_sdm"])
        with tempfile.TemporaryDirectory() as work:
            stored = Path(work) / "write_rfpll_sdm.json"
            stored.write_text(json.dumps(dict(status="ready", spec=dict(ret="void", arg_basis={}))))
            self.assertNotIn("returns 0", phy_smoke.mutants(Path(work))["write_rfpll_sdm"])
            self.assertIn("slot 0x194", " ".join(phy_smoke.mutants(Path(work))["write_rfpll_sdm"]) + " slot 0x194")
            stored.write_text(json.dumps(dict(status="ready", spec=dict(ret="uint32_t", arg_basis={}))))
            self.assertIn("returns 0", phy_smoke.mutants(Path(work))["write_rfpll_sdm"])           # compared again: back in force
            stored.write_text(json.dumps(dict(status="unclassified-survivors", spec=dict(ret="void"))))
            self.assertIn("returns 0", phy_smoke.mutants(Path(work))["write_rfpll_sdm"])
        for name, labels in phy_smoke.RESULT_ONLY.items():
            for label in labels:
                old, new = phy_smoke.MUTANTS[name][label]
                if (name, label) == ("phy_set_freq", "returns the callee's result"):
                    call = "set_rfpll_freq(phy_param[243], (uint16_t)freq, (int16_t)offset, scratch);"      # the same call either way
                    self.assertEqual((old, new), (f"    {call}\n    return freq;", f"    return {call}"))
                    continue
                self.assertTrue(old.strip().startswith("return") and new.strip().startswith("return"), (name, label))

    def test_packet_is_blind(self):
        spec = TARGETS["coex_schm_curr_phase_get"]
        text = packet.render(spec)
        saved = spec.cases, spec.smoke
        try:
            spec.cases = spec.smoke = None                           # the packet cannot depend on either
            self.assertEqual(packet.render(spec), text)
        finally:
            spec.cases, spec.smoke = saved
        for needle in ("Prototype: const uint8_t * coex_schm_curr_phase_get(void);", "4e41ca6e20760f240bdb8e06a64def407c82947efdd48a3ff6b1881021421dc0",
                       "&coex_schm_env", "&coex_schm_lock", "R_XTENSA_ASM_EXPAND\tcoex_schm_unlock", "entry\ta1, 32", "retw.n", "windowed ABI"):
            self.assertIn(needle, text)
        for needle in ("POKE", "returns=", "seed", "beyond_domain", "expected", "mutant", "phase size 2", "negative_control", "smoke"):
            self.assertNotIn(needle, text)
        self.assertEqual(text.count("\tentry\t"), 1)
        lock = packet.render(TARGETS["coex_core_timer_idx_get"])
        self.assertIn("&rodata_CSWTCH_26", lock)                     # a stripped static is given a usable name

    def test_references(self):
        callers = {(row["caller"], row["kind"]) for row in ready.references_for(TARGETS["coex_core_lock"])}
        self.assertIn(("coex_core_enable", "direct"), callers)
        callers = {(row["caller"], row["kind"]) for row in ready.references_for(TARGETS["coex_core_pti_get"])}
        self.assertEqual(callers, {("coex_pti_get", "direct"), ("coex_rom_osi_funcs_init", "address")})


ROUND11_BASE = 0x40380000


def r11_body(*words):
    """Decoded instructions of objdump-style words placed at ROUND11_BASE."""
    blob = code(*words)
    return insn.sweep(blob, ROUND11_BASE, ROUND11_BASE, ROUND11_BASE + len(blob))


def r11_one(word, offset):
    return insn.decode_at(code(word) + b"\0\0", 0, ROUND11_BASE + offset)


def r11_context(**changes):
    return dict(dict(reads={}, callees={}, rodata={}, limits=[]), **changes)


R11_LITERAL = lambda address: 0x3FC90000           # every l32r of these bodies loads the address of the read-only data


class Round11Rules(unittest.TestCase):
    """Rules R6 to R9 (equiv.py, round 11): for each a positive case, near misses it must refuse, boundaries."""

    def prove(self, words, offset, mutant, **context):
        body = r11_body(*words)
        return equiv.prove(body, ROUND11_BASE, ROUND11_BASE + offset, r11_one(mutant, offset), R11_LITERAL,
                           context=r11_context(**context))

    def test_rules_are_stated_and_cited(self):
        for key in ("R6", "R7", "R8", "R9"):
            self.assertIn(key, equiv.RULES)
            self.assertGreater(len(equiv.RULES[key][1]), 400)
            self.assertEqual(equiv.rule_of(f"Rule {key} ({equiv.RULES[key][0]}). Facts: x."), key)

    def test_new_rules_need_a_context(self):
        """Without a context (callers that predate round 11) nothing but R1 to R5 is tried."""
        words = ("004136", "743020", "ecc332", "232380", "f01d")      # extui a3,a2,0,8; addi a3,a3,-20; sext a2,a3,15
        body = r11_body(*words)
        self.assertIsNone(equiv.prove(body, ROUND11_BASE, ROUND11_BASE + 9, r11_one("232390", 9), R11_LITERAL))
        self.assertRegex(self.prove(words, 9, "232390"), r"^Rule R7 \(same-over-range-2\)")

    def test_r7_signed_intervals(self):
        """a3 = byte - 20 lies in [-20, 235]: an interval that wraps through 0, which R4 cannot hold."""
        words = ("004136", "743020", "ecc332", "232380", "f01d")      # ... sext a2, a3, 15; retw.n
        text = self.prove(words, 9, "232390")                         # sext a2, a3, 16
        self.assertIn("a3 in [-20, 235] (signed)", text)
        self.assertIn("256 value combination(s)", text)
        self.assertRegex(self.prove(words, 9, "332380"), r"^Rule R7 ")    # clamps a2, a3, 15
        self.assertIsNone(self.prove(words, 9, "232300"))                # sext a2, a3, 7 differs from 128 up

    def test_r7_boundary_of_a_clamp(self):
        """minu bounds a byte to 127 or 128; sext 7 and clamps 7 agree on [0, 127] only."""
        below = ("004136", "743020", "7fa052", "633350", "232300", "f01d")   # minu a3, a3, 127; sext a2, a3, 7
        above = ("004136", "743020", "80a052", "633350", "232300", "f01d")   # minu a3, a3, 128
        self.assertRegex(self.prove(below, 0xc, "332300"), r"^Rule R7 .*a3 in \[0x0, 0x7f\]")
        self.assertIsNone(self.prove(above, 0xc, "332300"))

    def test_r6_add_delta_through_sext(self):
        """txpwr_offset's shape: x = sext(d << 1, 7) is even, so (x + 2) >> 2 == (x + 3) >> 2."""
        words = ("004136", "1132f0", "233300", "02c332", "213230", "004232", "f01d")
        text = self.prove(words, 9, "03c332")                         # addi a3, a3, 3
        self.assertRegex(text, r"^Rule R6 \(differing-bits-die-2\)\. Clauses: add-delta, known-bits\.")
        self.assertIn("does not carry out of bit 0, so the results agree above it: 0x1.", text)
        # without the shift bit 0 of x is not known: the store of the low byte sees the difference
        self.assertIsNone(self.prove(("004136", "233200", "02c332", "213230", "004232", "f01d"), 6, "03c332"))
        # a difference that carries past the known bit: +2 against +4 differs in bit 2, which srai 2 keeps
        self.assertIsNone(self.prove(words, 9, "04c332"))

    def test_r6_dead_callee_argument(self):
        words = ("004136", "05a0a2", "07a0b2", "000625", "f01d")      # movi a10, 5; movi a11, 7; call8; retw.n
        call = ROUND11_BASE + 9
        text = self.prove(words, 6, "08a0b2", reads={call: 1})       # movi a11, 8
        self.assertRegex(text, r"^Rule R6 .*Clauses: dead-argument")
        self.assertIn("At the call at 0x9 the callee's own code reads 1 argument register(s), a10..a10, and the differing a11", text)
        self.assertIsNone(self.prove(words, 6, "08a0b2", reads={call: 2}))   # the callee reads a11
        self.assertIsNone(self.prove(words, 6, "08a0b2", reads={call: None}))  # not resolved, printf-style, or not shown
        self.assertIsNone(self.prove(words, 6, "08a0b2"))                       # no fact about the call at all
        # the callee may leave a11 as it is: a store of a11 after the call sees the difference
        self.assertIsNone(self.prove(("004136", "05a0a2", "07a0b2", "000625", "0062b2", "f01d"), 6, "08a0b2", reads={call: 1}))

    def test_r6_zero_test(self):
        """movi a3, 1 against 17: a4 = movnez(a3, a2) is only tested against zero, and both are non-zero."""
        words = ("004136", "01a032", "934320", "002416", "00a042", "f01d")
        self.assertRegex(self.prove(words, 3, "11a032"), r"^Rule R6 .*Clauses: known-bits, zero-test\.")
        self.assertIsNone(self.prove(words, 3, "00a032"))             # 1 against 0: beqz goes another way

    def test_r6_load_width_in_the_frame(self):
        tail = ("233300", "006232", "f01d")                           # sext a3, a3, 7; s32i a3, a2, 0; retw.n
        self.assertRegex(self.prove(("004136", "040132") + tail, 3, "021132"), r"^Rule R6 .*Clauses: load-width\.")
        self.assertIsNone(self.prove(("004136", "040232") + tail, 3, "021232"))     # base a2: the wider load may touch anything
        self.assertRegex(self.prove(("004136", "1c0132") + tail, 3, "072132"), r"^Rule R6 ")   # [28, 32) of a 32-byte frame
        self.assertIsNone(self.prove(("004136", "200132") + tail, 3, "101132"))     # [32, 34): past the frame

    def test_r8_redundant_spill(self):
        words = ("004136", "022182", "01c992", "026182", "f01d")      # l32i a8, a1, 8; addi a9..; s32i a8, a1, 8
        text = self.prove(words, 9, "022182")
        self.assertRegex(text, r"^Rule R8 \(redundant-spill\)\. Facts: `entry a1, 32`")
        self.assertIsNone(self.prove(("004136", "022182", "01c882", "026182", "f01d"), 9, "022182"))   # a8 changed
        # a frame address goes to a callee: a call between the load and the store ends the fact
        spill = ("004136", "022142", "08c1a2", "000625", "026142", "f01d")   # l32i a4; addi a10, a1, 8; call8; s32i a4
        self.assertIsNone(self.prove(spill, 0xc, "022142"))
        self.assertRegex(self.prove(("004136", "022142", "026142", "08c1a2", "000625", "f01d"), 6, "022142"),
                         r"^Rule R8 .*with no call in between")

    def data(self, words, byte, size=16, **context):
        """Prove a data mutant of rodata+byte; every l32r of the body names the 16-byte object at 0x3fc90000."""
        body = r11_body(*words)
        objects = {one.ops[1]: (0x3FC90000, size) for one in body if one.name == "l32r"}
        mutation = dict(kind="data", pc=0x3FC90000 + byte, was=f"rodata+{byte:#x}: 0x00",
                        context=r11_context(**dict(dict(objects=objects), **context)))
        return equiv.prove_mutation(body, ROUND11_BASE, mutation, R11_LITERAL)

    def test_r9_fails_closed(self):
        words = ("004136", "000031", "020342", "f01d")                   # l32r a3; l8ui a4, a3, 2; retw.n
        body = r11_body(*words)
        bare = dict(kind="data", pc=0x3FC90005, was="rodata+0x5: 0x00")
        self.assertIsNone(equiv.prove_mutation(body, ROUND11_BASE, bare, R11_LITERAL))          # no context
        self.assertIsNone(self.data(words, 5, objects={}))                # the byte's object is not one the body names
        self.assertIsNone(self.data(words, 1, size=2))                    # the load at +2 leaves a 2-byte object

    def test_r9_no_index_from_two_fixture_addresses(self):
        """ce8 of the re-review: a7 = A + (B - C) from three relocated literals.  B - C is a fixture distance, not the
        firmware's, so with the literal words opaque the load through a7 is not bounded inside A's object."""
        words = ("004136", "000031", "000041", "000051", "c06450", "736a", "000722", "000081", "000892", "f01d")
        body = r11_body(*words)
        loads = {one.ops[0]: one.ops[1] for one in body if one.name == "l32r"}
        value = {loads[3]: 0x3FCA1000, loads[4]: 0x3FCA2004, loads[5]: 0x3FCA2000, loads[8]: 0x3FC90000}
        literal = lambda address: value[address]
        objects = {loads[3]: (0x3FCA1000, 16), loads[8]: (0x3FC90000, 0x40)}

        def data(opaque, words_body=body):
            row = dict(kind="data", pc=0x3FC90010, was="rodata+0x10: 0x00",
                       context=r11_context(objects=objects, opaque=sorted(value) if opaque else []))
            return equiv.prove_mutation(words_body, ROUND11_BASE, row, literal)
        self.assertIsNone(data(True))
        self.assertRegex(data(False), r"^Rule R9 ")                   # what the fixture distance alone would allow
        # the same body without the index: the load through A stays inside A's object, opaque or not
        direct = r11_body("004136", "000031", "000041", "000051", "c06450", "000322", "000081", "000892", "f01d")
        self.assertRegex(data(True, direct), r"^Rule R9 ")

    def test_r9_address_moved_to_an_fp_register(self):
        words = ("004136", "000031", "fa0350", "f01d")                 # l32r a3; wfr f0, a3; retw.n
        self.assertIsNone(self.data(words, 5))
        self.assertRegex(self.data(("004136", "000031", "f01d"), 5), r"^Rule R9 ")

    def test_round11_review_fixes(self):
        """Counterexamples from the review of 758b075e6 (scratchpad review-r6r9/ce*.py)."""
        # a differing a0 or a1 ends every proof: extui a9, a7, 0, 8 against extui a1, a7, 0, 8 (a9 dead)
        words = ("004136", "749070", "00a092", "00a022", "f01d")         # extui a9; movi a9, 0; movi a2, 0; retw.n
        self.assertIsNone(self.prove(words, 3, "741070"))                # extui a1, a7, 0, 8
        self.assertIsNone(self.prove(words, 3, "740070"))                # extui a0, a7, 0, 8
        # float.s reads its address register; rotw makes args_read incomplete in the strict form
        one = lambda word, pc=0: insn.decode_at(code(word) + b"\0\0", 0, pc)
        floats = one("ca0200")                                           # float.s f0, a2, 0
        self.assertEqual((floats.name, insn.roles(floats.name, floats.ops)), ("float.s", ({2}, set())))
        # strict args_read: a jump out of the decoded code is not complete
        body = r11_body("004136", "ffffc6")                              # entry; j (to the next address, past the code)
        self.assertTrue(insn.args_read(body, ROUND11_BASE)[1])
        self.assertFalse(insn.args_read(body, ROUND11_BASE, strict=True)[1])

    def test_r9_unread_read_only_byte(self):
        words = ("004136", "000031", "020342", "000152", "802450", "f01d")   # l32r a3; l8ui a4, a3, 2; l8ui a5, a1, 0
        text = self.data(words, 5)
        self.assertRegex(text, r"^Rule R9 \(unread-read-only-data\)\. .*0x6 \[0x3fc90002, 0x3fc90003\)")
        self.assertIsNone(self.data(words, 2))                        # the byte the load reads
        # a load through an argument may read anything
        self.assertIsNone(self.data(("004136", "000031", "020342", "000252", "802450", "f01d"), 5))

    def test_r9_address_that_leaves_the_body(self):
        """The body returns the address it takes: its caller may read the byte, so R9 gives nothing."""
        words = ("004136", "000031", "020342", "032d", "f01d")       # l32r a3; l8ui a4, a3, 2; mov.n a2, a3; retw.n
        self.assertIsNone(self.data(words, 5))
        self.assertRegex(self.data(("004136", "000031", "020342", "f01d"), 5), r"^Rule R9 ")

    def test_r6_store_same_value(self):
        words = ("004136", "07a052", "07a062", "005252", "f01d")     # movi a5, 7; movi a6, 7; s16i a5, a2, 0
        self.assertRegex(self.prove(words, 9, "005262"), r"^Rule R6 .*Clauses: store-same-value\.")
        self.assertIsNone(self.prove(("004136", "07a052", "08a062", "005252", "f01d"), 9, "005262"))   # 7 against 8

    def test_r6_r7_do_not_read_the_fixture_layout(self):
        """l32r a3 loads an address whose low byte is 0 in the fixture (0x3fc90000); storing that byte or a 0 is the
        same only by layout: with the literal word marked as an address (opaque) no rule may use its value."""
        words = ("004136", "000031", "00a052", "005252", "f01d")     # l32r a3; movi a5, 0; s16i a5, a2, 0
        body = r11_body(*words)
        mutant = r11_one("005232", 6)                               # s16i a3, a2, 0
        opaque = r11_context(opaque=[body[1].ops[1]])
        self.assertIsNone(equiv.prove(body, ROUND11_BASE, ROUND11_BASE + 6, mutant, R11_LITERAL, context=opaque))

    def test_r9_bounded_copy(self):
        copy = ("004136", "000031", "04a0c2", "03bd", "000625", "f01d")      # l32r a3; movi a12, 4; mov.n a11, a3; call8
        call = {ROUND11_BASE + 0xb: "memcpy"}
        self.assertRegex(self.data(copy, 4, callees=call), r"memcpy \[0x3fc90000, 0x3fc90004\)")
        self.assertIsNone(self.data(copy, 3, callees=call))           # the last byte copied
        self.assertIsNone(self.data(copy, 4, callees={ROUND11_BASE + 0xb: "phy_printf"}))   # another callee may read it
        self.assertIsNone(self.data(copy, 4))                         # not resolved

    def test_facts_domain(self):
        self.assertEqual(equiv._arc(-5, 3), (-5, 3))
        self.assertEqual(equiv._arc(0xFFFFFFFB, 0x100000003), (-5, 3))
        self.assertEqual(equiv._arc(-0x80000001, 3), (0, 0xFFFFFFFF))           # through both 0 and 2^31: any value
        self.assertEqual(equiv.signed_view(equiv.fact(0xFFFFFF00, 0xFFFFFFFF)), (-256, -1))
        joined = equiv.join_facts(equiv.exact(0xFFFFFFFF), equiv.exact(1))
        self.assertEqual(joined[:2], (-1, 1))
        self.assertIsNone(equiv.fact(0, 0xFF, 0x0F, 0x10))           # certain one outside the possible ones
        one = lambda word: insn.decode_at(code(word) + b"\0\0", 0, 0)
        state = [equiv.WORD] * 16 + [equiv.SAR_ANY]
        state[3] = equiv.fact(-20, 235)
        self.assertEqual(equiv.fact_of(one("232380"), state, R11_LITERAL)[2][:2], (-20, 235))       # sext a2, a3, 15
        self.assertEqual(equiv.fact_of(one("232300"), state, R11_LITERAL)[2][:2], (-128, 127))      # sext a2, a3, 7
        values = {r: 0 for r in range(17)}
        values[3] = 200
        self.assertEqual(equiv.evaluate2(one("332300"), values), ("write", 2, 127))                 # clamps a2, a3, 7
        self.assertEqual(equiv.evaluate2(one("232300"), values), ("write", 2, 0xFFFFFFC8))          # sext a2, a3, 7

    @need_tools
    def test_r6_to_r9_on_held_bodies(self):
        """Real survivors: txpwr_offset's addi (R6 add-delta), pwr_limit_force's unread bytes (R9), bb_init's dead
        argument (R6, callee read from its own code), and rom_phy_xpd_rf's or/xor, which R1 classifies under a
        callee result domain: the round 11 rules leave it to that limit."""
        from oracle.families import phy_auto
        phy_auto.fill()

        def run(name, offset, key, ones=None, calls=None):
            row = json.loads((phy_auto.SEARCHED / f"{name}.json").read_text())
            from oracle import targets
            spec = targets.Target(name, "phy_auto", phy_auto, phy_auto._target(row))
            with tempfile.TemporaryDirectory() as work:
                built = build.build(Path(work), spec)
                image = built.retail
                body, entry = image.body(), image.entry
                literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
                indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
                outgoing = sweep.outgoing_bytes(spec, built, image)
                self.assertEqual(sweep.resolved_calls(spec, image).keys() >= sweep.call_targets(spec, built, image).keys(), True)
                mutation = next(m for m in sweep.mutations(spec, image) if m["at"] == offset and m["key"].startswith(key))
                if calls == "domain":
                    calls = next(iter(sweep.call_domains(spec, built, image).values()))
                return equiv.prove_mutation(body, entry, mutation, literal, indirect, not spec.void, ones, calls, outgoing)
        self.assertRegex(run("txpwr_offset", 0x45, "3b22"), r"^Rule R6 .*add-delta")
        self.assertRegex(run("pwr_limit_force", 0x5, "rodata+0x1c:"), r"^Rule R9 .*memcpy")
        self.assertRegex(run("bb_init", 0x60, "1c0a"), r"^Rule R6 .*reads no argument register")
        self.assertIsNone(run("bb_init", 0x100, "1c0a"))                             # phy_set_pwdet_power again
        self.assertEqual(sweep.callee_reads("phyfun_slot_0x164", "libphy.a"), 0)
        self.assertIsNone(sweep.callee_reads("phy_printf", "libphy.a"))
        self.assertEqual(sweep.callee_reads("memcpy", "libphy.a"), 3)
        self.assertIsNone(sweep.callee_reads("coa_slot_0x3c", "libcoexist.a"))       # not the g_phyFuns table
        for weak in ("phy_set_pwdet_power", "phy_exit_critical", "phy_set_tsens_power", "esp_phy_efuse_get_mac"):
            self.assertIsNone(sweep.callee_reads(weak, "libphy.a"), weak)        # ESP-IDF overrides weak definitions
        self.assertIsNone(run("bb_init", 0x3, "b2a001"))                             # a10 -> a11 into phy_set_pwdet_power
        self.assertIsNone(run("rom_phy_xpd_rf", 0x10, "a03a30"))                       # not in every domain by R6
        self.assertRegex(run("rom_phy_xpd_rf", 0x10, "a03a30", calls="domain"), r"^Rule R1 ")


class OracleFixes(unittest.TestCase):
    """s3-oracle-fix: observations of things that are not behaviour (frame layout, uninitialised memory) are gone; each
    fix has a correct translation that now passes and a wrong one that is still rejected."""

    def grade(self, name, text, held=False, engine_names=("xtemu",)):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / f"{name}.c"
            path.write_text(text)
            return verify.run(name, path, list(engine_names), held=held)

    def test_issue1_sp_kind_is_a_pointer_not_a_string(self):
        """`sp` was read as `s` (the regex tried `s` first) and its pointee dumped as a C string."""
        self.assertEqual(machine.KIND.findall("iiispsp"), ["i", "i", "i", "sp", "sp"])
        self.assertEqual(machine.KIND.findall("sp4"), ["s", "p4"])            # a string, then a 4-byte pointer
        self.assertEqual(machine.KIND.findall("p12spf"), ["p12", "sp", "f"])
        self.assertEqual(machine.KIND.findall("ssi"), ["s", "s", "i"])

    @need_tools
    def test_issue1_frame_pointer_extent_from_the_callee(self):
        """A pointer into the caller's frame is compared over what the callee can reach, not over neighbouring slots."""
        found, why = phy_prepare.access_extent("txiq_get_mis_pwr", 3)
        self.assertEqual((sorted(found), why), ([(0, 2)], None))
        self.assertEqual(phy_prepare.access_extent("get_iq_value", 0)[0], frozenset({(0, 1), (1, 1)}))
        notes = {}
        self.assertEqual(phy_prepare.pointer_kind("get_iq_value", 0, 20, notes), "p2")      # was p20: 18 bytes of frame
        self.assertEqual(phy_prepare.pointer_kind("get_iq_value", 0, 1, notes), "p1")       # never more than was written
        self.assertEqual(phy_prepare.pointer_kind("txiq_get_mis_pwr", 3, 0, notes), "sp")   # an out-parameter: the pointer
        self.assertIn("2 byte(s)", notes["get_iq_value 0"])
        # fail closed: a callee that indexes the array (the extent is a count it is given) keeps the strict written count
        found, why = phy_prepare.access_extent("phyfun_slot_0x180", 0)
        self.assertIsNone(found)
        self.assertIn("uses the pointer", why)
        self.assertEqual(phy_prepare.pointer_kind("phyfun_slot_0x180", 0, 60, notes), "p60")
        self.assertIn("not known", notes["phyfun_slot_0x180 0"])
        self.assertIsNone(phy_prepare.access_extent("gen_rx_gain_table", 0)[0])

    @need_tools
    def test_issue1_txiq_cover_passes_and_a_swapped_pointer_fails(self):
        """W3's txiq_cover failed only on the string dump of &pwr[1] (a 2-byte slot) into the spill slots."""
        source = (HERE / "candidates" / "phy" / "txiq_cover.c").read_text()
        held = "txiq_cover" in HELD
        code_, receipt = self.grade("txiq_cover", source, held)
        self.assertEqual(code_, 0, mutants.describe(receipt))
        wrong = source.replace("txiq_get_mis_pwr(1, gain, param, &pwr[1], &pwr[0]);",
                               "txiq_get_mis_pwr(1, gain, param, &pwr[0], &pwr[1]);")
        self.assertNotEqual(wrong, source)
        code_, receipt = self.grade("txiq_cover", wrong, held)
        self.assertEqual(code_, 22)
        # issue 4: the failure names the field, not a digest
        self.assertTrue(receipt["diagnostic"].get("detail"), receipt["diagnostic"])

    @need_tools
    def test_issue2_a_case_that_reads_unwritten_stack_is_layout_dependent(self):
        spec = TARGETS["coex_core_pti_get"]
        engine = engines.get("xtemu")
        reads_junk = ("#include <stdint.h>\nint coex_core_pti_get(uint32_t event, uint8_t *pti)\n"
                      "{ volatile uint8_t junk[8]; if (event > 3) return junk[event & 7]; return 0; }\n")
        # (an initialiser list would be a memcpy, which this fixture stubs: its bytes would stay unwritten too)
        defined = ("#include <stdint.h>\nint coex_core_pti_get(uint32_t event, uint8_t *pti)\n"
                   "{ volatile uint8_t junk[8]; for (int i = 0; i < 8; i++) junk[i] = i + 1;\n"
                   "  if (event > 3) return junk[event & 7]; return 0; }\n")
        for label, text, inside, outside in (("uninitialised", reads_junk, None, True), ("initialised", defined, None, False)):
            with tempfile.TemporaryDirectory() as work:
                path = Path(work) / "c.c"
                path.write_text(text)
                built = build.build(Path(work), spec, path)
                runner = machine.Machine(built, "candidate", engine, spec)
                for event, expect in ((1, False), (5, outside)):
                    case = dict(args=(event, ("ptr", 0x100)))
                    seen = machine.observe(runner, case, 7)
                    self.assertNotIn("fault", seen)
                    why = runner.layout_dependence(case, 7, seen)
                    self.assertEqual(bool(why), expect, (label, event, why))
                    self.assertEqual(machine.observe(runner, case, 7), seen)         # the check leaves the machine as it was

    @need_tools
    def test_cal_anomaly_candidate_fill_variants(self):
        """s3-cal-anomaly: the candidate is graded under the other stack fills and arena seeds as well.  A candidate whose
        result depends on the top bit of a stack byte it never wrote passes every case on the case-index fill (bias_reg_set's
        cases all have indexes below 128) and is caught only by a flipped fill; the ledger source still passes."""
        source = (HERE / "candidates" / "phy" / "bias_reg_set.c").read_text()
        code_, receipt = self.grade("bias_reg_set", source)
        self.assertEqual(code_, 0, receipt.get("diagnostic"))
        self.assertGreater(receipt["fill_variants"]["stack_runs"], 0)
        self.assertGreater(receipt["fill_variants"]["arena_runs"], 0)
        old = "    uint32_t chip;\n"
        wrong = source.replace(old, old + "    volatile uint8_t junk[4];\n").replace(
            "chip ? 124 : 127", "(chip ? 124 : 127) ^ (junk[1] >> 7)")
        self.assertNotEqual(wrong, source)
        code_, receipt = self.grade("bias_reg_set", wrong)
        self.assertEqual(code_, 22, receipt.get("diagnostic"))
        self.assertEqual(receipt["fill_variant"]["kind"], "stack")

    @need_tools
    def test_issue2_set_rx_gain_table_out_of_table_cases_leave_the_domain(self):
        """W4: gain_arg > 9 indexes past a 9-byte stack table.  Where that reads bytes the body never wrote the case is
        layout-dependent: the search keeps none (the re-prepared fixture has no such case, and the preflight finds none),
        while the earlier fixture had them (see the synthetic test above).  Wrong C is still rejected, with its detail.
        Known limit: an index that lands on another local the body did write (gain_arg 214 reads t1[50], inside the
        constant tables) is not detected by the fill differential and stays compared."""
        if "set_rx_gain_table" not in HELD and "set_rx_gain_table" not in TARGETS:
            self.skipTest("no set_rx_gain_table fixture")
        held = "set_rx_gain_table" in HELD
        code_, receipt = verify.run("set_rx_gain_table", engine_names=["xtemu"], held=held)
        self.assertEqual(code_, 0, receipt.get("diagnostic"))
        self.assertFalse(receipt.get("layout_dependent_cases"))
        source = (HERE / "candidates" / "phy" / "simple" / "set_rx_gain_table.c").read_text()
        for old, new in (("phy_param[241] = t1[idx - 1];", "phy_param[241] = t1[idx - 1] + 1;"),
                         ("(uint32_t)t2, (uint8_t)(MAX_GAIN_HT + 1),", "(uint32_t)t4, (uint8_t)(MAX_GAIN_HT + 1),")):
            wrong = source.replace(old, new)
            self.assertNotEqual(wrong, source)
            code_, receipt = self.grade("set_rx_gain_table", wrong, held)
            self.assertEqual(code_, 22, new)
            self.assertTrue(receipt["diagnostic"]["detail"])          # issue 4: argument 2's bytes, or phy_param+0xf1

    @need_tools
    def test_issue3_s3_arity_from_the_s3_code(self):
        for name, arity, words in (("get_tx_gain_value", 11, 5), ("spur_coef_cfg_new", 7, 1), ("set_rx_gain_cal_dc", 9, 3),
                                   ("phy_wftx_ref_set", 9, 3)):
            fields = phy_prepare.derive(name)
            self.assertEqual((fields["arity"], phy_prepare.s3_stack_words(name)), (arity, words), name)
            self.assertTrue(fields["proto_source"].startswith("generic from the S3 code"), name)
        self.assertIn("C3 declaration has 8 parameter(s)", phy_prepare.derive("get_tx_gain_value")["proto_mismatch"])
        self.assertNotIn("baseline/", phy_prepare.derive("get_tx_gain_value")["proto_mismatch"])      # the packet stays blind
        # a body whose declaration fits keeps it, unflagged
        fields = phy_prepare.derive("ram_get_rate_fcc_index")
        self.assertNotIn("proto_mismatch", fields)

    def test_issue4_describe_shows_every_argument_and_the_detail(self):
        call = ("f", 1, 2, 3, 4, 5, 6, "abc")
        receipt = dict(case=3, diagnostic=dict(**{"pass": "clean"}, key="calls", retail=dict(position=0, item=list(call)),
                                               candidate=dict(position=0, item=list(call[:6]) + [7, "abc"]),
                                               detail=["argument 5: retail 6 candidate 7", "memory at call #0 differs:",
                                                       "  phy_param+0x20: retail 0102 candidate 0201"]))
        text = mutants.describe(receipt)
        self.assertIn("argument 5: retail 6 candidate 7", text)
        self.assertIn("phy_param+0x20", text)
        self.assertIn("7, 'abc'", text)                       # the excerpt is no longer cut after the second argument

    def test_issue4_arena_runs_name_the_field(self):
        built = types.SimpleNamespace(data={"phy_param": layout.ARENA + 0x100})
        retail = bytearray(64 * 16)
        mine = bytearray(retail)
        mine[0x120:0x122] = b"\x01\x02"
        self.assertEqual(verify._arena_runs(built, bytes(retail), bytes(mine)), ["phy_param+0x20: retail 0000 candidate 0102"])

    def test_issue5_bundle_ships_the_include_closure_and_refuses_outside(self):
        from oracle import bundle
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "inc").mkdir()
            (root / "src" / "deep").mkdir(parents=True)
            (root / "inc" / "a.h").write_text('#include "b.h"\n')
            (root / "inc" / "b.h").write_text("int b;\n")
            good = root / "src" / "deep" / "c.c"
            good.write_text('#include <stdint.h>\n#include "../../inc/a.h"\nint c;\n')
            inner = bundle.write(good, root / "out.tar")
            with tarfile.open(root / "out.tar") as tar:
                self.assertEqual(sorted(tar.getnames()), ["inc/a.h", "inc/b.h", "src/deep/c.c"])
            self.assertEqual(inner, "src/deep/c.c")
            missing = root / "src" / "m.c"
            missing.write_text('#include "nope.h"\n')
            with self.assertRaisesRegex(bundle.Refused, "self-contained"):
                bundle.write(missing, root / "m.tar")
            outside = root / "src" / "o.c"
            outside.write_text('#include "../../outside.h"\n')
            (root.parent / "outside.h").write_text("")
            try:
                with self.assertRaisesRegex(bundle.Refused, "outside the repository"):
                    bundle.write(outside, root / "o.tar")
            finally:
                (root.parent / "outside.h").unlink()

    def test_issue6_receipt_names_the_libunicorn_build(self):
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / "libunicorn.so.2").write_bytes(b"lib")
            (Path(work) / "BUILD_INFO").write_text("commit 03093ea266a4ca999af0\ncc cc (Ubuntu 15.2.0-16ubuntu1) 15.2.0\n")
            with unittest.mock.patch.dict(sys.modules, {"uxt": types.SimpleNamespace(BUILD=Path(work))}):
                text = engines.build_identity()
        self.assertIn("libunicorn.so.2 sha256:" + hashlib.sha256(b"lib").hexdigest()[:16], text)
        self.assertIn("BUILD_INFO sha256:", text)
        self.assertIn("commit 03093ea266a4", text)
        with unittest.mock.patch.dict(sys.modules, {"uxt": types.SimpleNamespace(BUILD=None)}):
            self.assertIn("unknown", engines.build_identity())

    @need_tools
    def test_round12_a_split_ram_access_is_rejected(self):
        """chip_v7_set_chan_offset keeps an int16 at phy_param+0xe0: its accepted C reads and writes it as one halfword;
        the same C through byte accesses (a torn read on the other core) is rejected, and the detail names the field."""
        name = "chip_v7_set_chan_offset"
        held = name in HELD
        source = (HERE / "candidates" / "phy" / f"{name}.c").read_text()
        code_, receipt = self.grade(name, source, held)
        self.assertEqual(code_, 0, mutants.describe(receipt))
        # the same field through byte accesses: two loads, two stores
        self.assertIn("OFFSET16", source)
        wrong = re.sub(r"OFFSET16 = ([^;]+);", r"wr16(\1);", source)
        wrong = re.sub(r"(?<!#define )\bOFFSET16\b", "rd16()", wrong)
        self.assertNotEqual(wrong, source)
        split = ("#include <stdint.h>\nextern uint8_t phy_param[];\n"
                 "static int16_t rd16(void) { volatile uint8_t *p = (volatile uint8_t *)phy_param + 224; return (int16_t)(p[0] | p[1] << 8); }\n"
                 "static void wr16(int v) { volatile uint8_t *p = (volatile uint8_t *)phy_param + 224; p[0] = v; p[1] = v >> 8; }\n")
        code_, receipt = self.grade(name, split + wrong, held)
        self.assertEqual((code_, receipt["diagnostic"]["key"]), (22, "ram"), mutants.describe(receipt))
        self.assertTrue(any("phy_param+0xe" in line and "[2]" in line and "[1]" in line for line in receipt["diagnostic"]["detail"]))

    def test_round12_ledger_checks_the_graded_bytes_and_their_includes(self):
        from oracle import bundle
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "a.h").write_text("int a;\n")
            source = root / "c.c"
            source.write_text('#include "a.h"\nint c;\n')
            closure = bundle.closure_sha256(source)
            sha = hashlib.sha256(source.read_bytes()).hexdigest()
            row = dict(source=str(source.relative_to(root)), source_kind="claude-writer", source_sha256=sha, source_closure_sha256=closure)
            with unittest.mock.patch.object(layout, "REPO", root):
                self.assertEqual(ledger.check_sources(dict(entries={"c": row})), 1)
                (root / "a.h").write_text("int a, b;\n")                     # an include changed: the closure says so
                with self.assertRaisesRegex(ValueError, "source_closure_sha256"):
                    ledger.check_sources(dict(entries={"c": row}))
                source.write_text('#include "a.h"\nint c, d;\n')            # the graded bytes changed
                with self.assertRaisesRegex(ValueError, "source_sha256"):
                    ledger.check_sources(dict(entries={"c": row}))
        self.assertIn("claude-writer", ledger.SOURCE_KINDS)

    def test_7a_dead_registers_differ_per_case(self):
        runner = types.SimpleNamespace(seed=1, index=0)
        values = set()
        for seed, index in ((1, 0), (2, 0), (1, 1)):
            runner.seed, runner.index = seed, index
            values.add(tuple(machine.Machine.garbage(runner, register, 1) for register in (9, 11, 12, 13, 14, 15)))
        self.assertEqual(len(values), 3)
        runner.seed, runner.index = 1, 0
        self.assertEqual(len({machine.Machine.garbage(runner, register, 1) for register in (9, 11, 12, 13, 14, 15)}), 6)



# Public tree: the searched case sets (families/searched/), the grading evidence (evidence/,
# s3-attempts.jsonl), the phy map (targets/esp32s3/phy-map/phy_map.json) and the model-dispatch
# pilot (sol_pilot.py) are not shipped; regenerate the case sets and the phy map from your own SDK
# (oracle/regenerate-cases.py --target xtensa; targets/esp32s3/README.md).
#  * A test in _REQUIRES is skipped BEFORE it runs while a path it needs is absent.
#  * A test that crashes with FileNotFoundError/ImportError naming one of the unpublished paths is
#    skipped with that error as the reason.
#  * Nothing else is converted: an AssertionError, KeyError or any other failure is a failure.
import functools as _functools

_HERE = Path(__file__).resolve().parent
_TIER = {"families/searched/libphy": 3, "phy_map.json": 3, "evidence": 4}
_CRASH = (("families/searched", 3), ("phy_map.json", 3), ("/evidence/", 4), ("sol_pilot", 4), ("s3-attempts", 4))
_REQUIRES = {'Grading.test_a_constant_set_before_every_return_keeps_the_result_compared': ['families/searched/libphy'], 'Grading.test_a_stale_run_is_the_body_with_a_kept_field': ['families/searched/libphy'], 'Grading.test_accept_and_outcome_codes': ['families/searched/libphy'], 'Grading.test_argument_domains_need_caller_evidence': ['families/searched/libphy'], 'Grading.test_arguments_on_the_stack_are_compared': ['families/searched/libphy'], 'Grading.test_c3_adaptation_is_names_only_and_counts_with_rejected_mutants': ['families/searched/libphy', '../../../targets/esp32s3/phy-map/phy_map.json'], 'Grading.test_equiv_on_every_mutant_of_the_extended_gate': ['families/searched/libphy', 'evidence'], 'Grading.test_equiv_on_every_mutant_of_the_extended_gate_libphy': ['families/searched/libphy', 'evidence'], 'Grading.test_equiv_on_every_pilot_mutant': ['families/searched/libphy', 'evidence'], 'Grading.test_held_fixture_grades_only_with_the_flag_and_records_fixture_held': ['families/searched/libphy'], 'Grading.test_libcoexist_changed_pointers_point_at_built_objects': ['families/searched/libphy'], 'Grading.test_libcoexist_kept_value_sweep_closes_a_read_moved_after_the_call': ['families/searched/libphy'], 'Grading.test_libphy_callee_changed_cases_are_keyed_by_field': ['families/searched/libphy'], 'Grading.test_mechanical_equivalence_proofs_are_sound_on_the_pilot': ['families/searched/libphy'], 'Grading.test_packet_states_what_a2_holds_where_it_is_compared_and_not_computed': ['families/searched/libphy'], 'Grading.test_pointer_arguments_and_stack_words_from_code': ['families/searched/libphy'], 'Grading.test_range_rule_proves_a_planted_loop_counter': ['families/searched/libphy'], 'Grading.test_result_evidence_is_stated_and_a_catalog_change_reopens_it': ['families/searched/libphy', 'evidence', '../../../targets/esp32s3/phy-map/phy_map.json'], 'Grading.test_return_domains_label_cases_and_limit_survivors': ['families/searched/libphy'], 'Grading.test_rom_facts_and_the_automatic_phy_family': ['families/searched/libphy'], 'Grading.test_search_keeps_wide_inputs_and_table_entries': ['families/searched/libphy'], 'Grading.test_searched_cases': ['families/searched/libphy'], 'Grading.test_slot_0x1cc_pointer_kind_comes_from_the_rom_body': ['families/searched/libphy'], 'Grading.test_unclassified_and_stale_survivors_fail_the_preflight': ['families/searched/libphy'], 'Grading.test_unclassified_survivor_of_a_new_class_fails_the_preflight': ['families/searched/libphy'], 'Ledger.test_checked_in_ledger_is_valid': ['evidence'], 'OracleFixes.test_cal_anomaly_candidate_fill_variants': ['families/searched/libphy'], 'OracleFixes.test_issue1_txiq_cover_passes_and_a_swapped_pointer_fails': ['families/searched/libphy'], 'OracleFixes.test_issue3_s3_arity_from_the_s3_code': ['../../../targets/esp32s3/phy-map/phy_map.json'], 'OracleFixes.test_round12_a_split_ram_access_is_rejected': ['families/searched/libphy']}


def _skip_if_data_missing(fn, qualname):
    @_functools.wraps(fn)
    def run(self, *args, **kwargs):
        gone = [p for p in _REQUIRES.get(qualname, ()) if not (_HERE / p).exists()]
        if gone:
            tier = max(next(t for m, t in _TIER.items() if p.endswith(m)) for p in gone)
            self.skipTest(f"tier {tier}: needs data not shipped here: {', '.join(gone)}")
        try:
            return fn(self, *args, **kwargs)
        except (FileNotFoundError, ImportError) as exc:
            tier = next((t for m, t in _CRASH if m in str(exc)), None)
            if tier is None:
                raise
            self.skipTest(f"tier {tier}: needs unpublished or generated data: {type(exc).__name__}: {str(exc)[:120]}")
    return run


for _cls in [c for c in list(globals().values()) if isinstance(c, type) and issubclass(c, unittest.TestCase)]:
    for _name in [n for n in vars(_cls) if n.startswith("test_")]:
        setattr(_cls, _name, _skip_if_data_missing(getattr(_cls, _name), f"{_cls.__name__}.{_name}"))


if __name__ == "__main__":
    unittest.main()
