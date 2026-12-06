# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""layout_audit: fixture-address claims against linked images; the libmesh LAYOUT and state cases."""
import ast
import json
from pathlib import Path
import random
import sys
import tempfile
from unittest import mock
import unittest

import layout_audit as audit
import syspath_guard

HERE = Path(__file__).resolve().parent / "rv32-capacity"
with syspath_guard.rv32_capacity():
    import mesh_state_cases

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

A = audit.ARENA


def declared_layout(family):
    """The LAYOUT literal of a callbacks module, read without importing unicorn."""
    for node in ast.parse((HERE / f"{family}_callbacks.py").read_text()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "LAYOUT" \
                and isinstance(node.value, ast.Dict):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{family}: no LAYOUT literal")


class Compare(unittest.TestCase):
    # The wave51 finding (main c0b2e0b4): LAYOUT puts g_mesh_is_root at +0x24d0, both
    # images link it at the shared build's PROVIDE address +0x367c.
    images = {"retail": {"g_mesh_is_root": (A + 0x367C, 0), "mesh_rxcb": (A + 0x3680, 0)},
              "candidate": {"g_mesh_is_root": (A + 0x367C, 0)}}

    def test_flags_the_mesh_root_mismatch(self):
        mism, splits, clobbers = audit.compare({"g_mesh_is_root": (A + 0x24D0, 4)}, self.images)
        self.assertEqual(mism, [("g_mesh_is_root", A + 0x24D0,
                                 {"retail": A + 0x367C, "candidate": A + 0x367C})])
        self.assertEqual((splits, clobbers), ([], []))

    def test_consistent_claim_passes(self):
        self.assertEqual(audit.compare({"g_mesh_is_root": (A + 0x367C, 1)}, self.images), ([], [], []))

    def test_split_between_images(self):
        images = {"retail": {"x": (A + 0x10, 4)}, "candidate": {"x": (A + 0x20, 4)}}
        _, splits, _ = audit.compare({"x": (A + 0x10, 4)}, images)
        self.assertEqual(splits, [("x", {"retail": A + 0x10, "candidate": A + 0x20})])

    def test_unlinked_claim_landing_on_another_symbol_is_a_clobber(self):
        # A size-0 PROVIDE counts as one byte: +0x367e..+0x3682 reaches only mesh_rxcb.
        _, _, clobbers = audit.compare({"ghost": (A + 0x367E, 4)}, self.images)
        self.assertEqual(clobbers, [("ghost", A + 0x367E, "retail", ["mesh_rxcb"])])
        _, _, clobbers = audit.compare({"ghost": (A + 0x367C, 8)}, self.images)
        self.assertEqual(clobbers, [("ghost", A + 0x367C, "retail", ["g_mesh_is_root", "mesh_rxcb"]),
                                    ("ghost", A + 0x367C, "candidate", ["g_mesh_is_root"])])

    def test_spill_of_an_oversized_claim(self):
        # LAYOUT's 64-byte esp_mesh_appie at its linked +0x3bc0 runs over esp_mesh_ps_duty.
        images = {"retail": {"esp_mesh_appie": (A + 0x3BC0, 0), "esp_mesh_ps_duty": (A + 0x3BC4, 0)}}
        self.assertEqual(audit.spills({"esp_mesh_appie": (A + 0x2438, 64)}, images),
                         [("esp_mesh_appie", "retail", A + 0x3BC0, 64, ["esp_mesh_ps_duty"])])
        self.assertEqual(audit.spills({"esp_mesh_appie": (A + 0x3BC0, 4)}, images), [])


class Literals(unittest.TestCase):
    def test_only_commented_address_literals_are_claims(self):
        text = ("w = [(arena + 0x828, pack('<I', chm))]  # g_chm\n"
                "lay.append((arena + LAYOUT['SC_TAG'][1], pack('<I', arena + 0x3780)))\n"
                "ptr = arena + 0x10  # no symbol here\n"
                "two = (arena + 0x10, arena + 0x20)  # g_chm\n")
        self.assertEqual(audit.literal_claims(text, {"g_chm", "SC_TAG"}, "f.py"),
                         [("g_chm", A + 0x828, "f.py:1")])


class Written(unittest.TestCase):
    def test_detects_bytes_that_differ_from_the_fill(self):
        initial = random.Random(1).randbytes(0x40)
        memory = bytearray(initial)
        self.assertFalse(audit.written(bytes(memory), A + 0x10, 4, initial))
        memory[0x12] ^= 0xFF
        self.assertTrue(audit.written(bytes(memory), A + 0x10, 4, initial))
        self.assertFalse(audit.written(bytes(memory), A + 0x3C, 8, initial))  # past the arena


class MeshLayout(unittest.TestCase):
    """wave50/wave51 LAYOUT names the addresses both images link (libmesh-layout-01)."""

    def test_layout_literals_place_the_linked_globals_where_the_images_link_them(self):
        # Positive controls: the globals the shared build links at +0x367c/+0x3be0/+0x3be8
        # (and wave51's five more), at their retail object sizes.
        for family, linked in mesh_state_cases.LINKED.items():
            declared = declared_layout(family)
            for sym, (offset, size) in linked.items():
                self.assertEqual(declared[sym], ([], offset, size), f"{family} {sym}")
        self.assertEqual(mesh_state_cases.LINKED["wave50"]["g_mesh_is_root"], (0x367C, 1))

    def test_no_layout_entries_overlap(self):
        for family in mesh_state_cases.LINKED:
            spans = sorted((off, off + size, sym) for sym, (_, off, size) in declared_layout(family).items()
                           if off < 0x4000)
            for (_, end, a), (start, _, b) in zip(spans, spans[1:]):
                self.assertLessEqual(end, start, f"{family}: {a} overlaps {b}")


class StateCases(unittest.TestCase):
    def test_combos_cover_every_pair_of_binary_globals_in_domain(self):
        combos = mesh_state_cases.COMBOS
        # Every pair except (PS type, started): no libmesh body reads both.
        for i, j in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3)):
            self.assertEqual({(c[i], c[j]) for c in combos}, {(0, 0), (0, 1), (1, 0), (1, 1)})
        self.assertTrue(all(v in (0, 1) for c in combos for v in c))

    def run_cases(self, reads, base):
        fake = type(sys)("targets")
        fake.CaseMemory = type("CaseMemory", (bytes,), {})
        cb = type(sys)("wave51_callbacks")
        cb.ADDR_MAP = {f"mesh_fp_{i * 4}": 0x2B000 + i for i in range(16)}
        with mock.patch.dict(sys.modules, {"targets": fake, "wave51_callbacks": cb}), \
                mock.patch.object(mesh_state_cases, "reads", lambda name: frozenset(reads)):
            return list(mesh_state_cases.cases("body", "wave51", base, A))

    def test_repeats_each_generic_case_per_combination_of_what_the_body_reads(self):
        fill = random.Random(3).randbytes(0x4000)
        base = [((i,), fill) for i in range(13)]  # the 13th is a hand case: never repeated
        got = self.run_cases({"g_mesh_is_root", "g_mesh_topology"}, base)
        self.assertEqual(len(got), 12 * 4)
        pairs = {(m[0x367C], m[0x3BE0:0x3BE4]) for _, m in got[:4]}
        self.assertEqual(pairs, {(r, bytes([t, 0, 0, 0])) for r in (0, 1) for t in (0, 1)})
        for _, m in got:  # only the globals the body reads are written; the padding keeps the fill
            self.assertEqual(m[0x367D:0x3680], fill[0x367D:0x3680])
            self.assertEqual(m[0x3BE8:0x3BEC], fill[0x3BE8:0x3BEC])

    def test_one_binary_global_gives_two_cases_and_non_state_globals_one(self):
        fill = random.Random(4).randbytes(0x4000)
        base = [((i,), fill) for i in range(12)]
        self.assertEqual(len(self.run_cases({"g_mesh_init_ps_type"}, base)), 12 * 2)
        lock = self.run_cases({"g_wifi_global_lock"}, base)
        self.assertEqual(len(lock), 12)
        self.assertEqual(lock[0][1][0x844:0x848], bytes(4))
        self.assertEqual(lock[1][1][0x844:0x848], (A + 0x2800 + 4 * 0x180).to_bytes(4, "little"))
        self.assertEqual(self.run_cases(set(), base), [])


if __name__ == "__main__":
    unittest.main()
