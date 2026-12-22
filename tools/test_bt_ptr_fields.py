# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT pointer-field screen (bt-ptrscreen, 2026-12-22): census engine (evidence/c3-snowball-08/libbtdm_app/ptrscreen/
btptr.py), the screen table (oracle/rv32/btdm_ptr_fields.json), label_realize's "ptrfield" conditions on a BT shape,
and the conditions and twins targets.cases() attaches.

- Census (stdlib): btptr.py's synthetic controls (body uses through spills, out-parameter and stub-only classes,
  A-MASK; caller frames: a stored constant, a callee given the object, a lower stack address, the outgoing-argument
  rule, an escaped frame, joins, a non-constant store, an indexed stack store).
- Table (stdlib): the tracked table is what btptr_build.publish derives from the committed census; no row names a
  register the out-parameter or stub-only rulings free; a free register with exact bytes is dropped (control).
- Realization (stdlib): r_llc_llcp_send_eco's shape (lbu of a1+0, then a use): an out-of-set opcode byte is
  realized, an in-set one is not, a stored-first byte is not checked, a widened set admits it (control).
- Screen (unicorn, under uv when not importable here): an out-of-set r_lld_test_start case carries the condition
  and gets a twin with the byte set; an in-set case gets no twin; with the row removed nothing is attached (control).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock

import syspath_guard

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "evidence/c3-snowball-08/libbtdm_app/ptrscreen"
TABLE = ROOT / "oracle/rv32/btdm_ptr_fields.json"
RV32 = ROOT / "oracle/rv32"
ARENA = 0x400000

with syspath_guard.rv32_capacity():
    import domain_label
    import label_realize as lr
    try:  # targets' BT screens import the callback modules, which import unicorn
        import wave55_callbacks  # noqa: F401
        import targets
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

with syspath_guard.rv32_capacity(str(EVID), str(EVID.parent / "slots")):
    import btptr  # noqa: E402
    import btptr_selftest  # noqa: E402

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


def census():
    return json.loads((EVID / "census.json").read_text())


def table_from(bodies):
    """btptr_build.publish's row rule: a register whose status needs a census and that has exact bytes."""
    out = {}
    for n, row in sorted(bodies.items()):
        rows = {reg: dict(span=r["span"], offsets=r["exact"]) for reg, r in row.items()
                if r.get("exact") and r["status"].startswith("needs")}
        if rows:
            out[n] = rows
    return out


class Census(unittest.TestCase):
    def test_synthetic_controls(self):
        self.assertGreaterEqual(btptr_selftest.main(), 21)


class Table(unittest.TestCase):
    def test_table_follows_from_the_committed_census(self):
        self.assertEqual(table_from(census()["bodies"]), json.loads(TABLE.read_text())["bodies"])

    def test_no_row_names_a_free_register(self):
        free = {(n, reg) for n, row in census()["bodies"].items() for reg, r in row.items()
                if r["status"].startswith("free")}
        rows = json.loads(TABLE.read_text())["bodies"]
        self.assertFalse({(n, reg) for n, r in rows.items() for reg in r} & free)

    def test_control_a_free_register_with_exact_bytes_is_dropped(self):
        bodies = {"x": {"a0": {"status": "free (out-parameter only)", "exact": {"0": [1]}, "span": 1},
                        "a1": {"status": "needs field census", "exact": {"0": [1]}, "span": 1}}}
        self.assertEqual(table_from(bodies), {"x": {"a1": {"span": 1, "offsets": {"0": [1]}}}})

    def test_classification(self):
        none = {"loads": [], "stores": [], "passes": 0, "escapes": 0, "lost": 0, "returned": False}
        self.assertEqual(btptr.classify(dict(none, stores=[[0, 4]])), "free (out-parameter only)")
        self.assertEqual(btptr.classify(dict(none, passes=1)), "free (stub-only)")
        self.assertTrue(btptr.classify(dict(none, loads=[[0, 1]])).startswith("needs"))
        self.assertTrue(btptr.classify(dict(none, passes=1, lost=1)).startswith("needs"))   # fails closed


def enc_lbu(rd, rs1, imm):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | 4 << 12 | rd << 7 | 0x03).to_bytes(4, "little")


def enc_sw(rs2, rs1, imm):
    return (((imm >> 5) & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | 2 << 12 | (imm & 31) << 7 | 0x23).to_bytes(4, "little")


def enc_li(rd, imm):   # addi rd, zero, imm
    return ((imm & 0xFFF) << 20 | 0 << 15 | rd << 7 | 0x13).to_bytes(4, "little")


class Realization(unittest.TestCase):
    """r_llc_llcp_send_eco's shape: lbu a5,0(a1) (the PDU's opcode), then a use (an MMIO store)."""
    BASE, BODY = ARENA + 0x980, (0x1000, 0x1100)

    def run_body(self, byte0, prelude=(), offsets=None, use=True):
        cond = {"kind": "ptrfield", "name": "r_llc_llcp_send_eco", "reg": 11, "base": self.BASE, "span": 1,
                "offsets": offsets or {"0": list(range(25))}}
        s = lr.Session([cond], (0x800000, 0x804000), (), self.BODY, None, ())
        regs = {11: self.BASE, 14: 0x6000E000, 10: 0}
        pc = 0x1000
        for kind, insn in prelude:
            s.step(pc, insn, lambda n: regs.get(n, 0))
            if kind == "write":
                s.on_write_abs(self.BASE, 1)
            pc += 4
        ld = enc_lbu(15, 11, 0)
        s.step(pc, ld, lambda n: regs.get(n, 0))
        s.on_read_abs(self.BASE, 1, lambda a: byte0, pc, ld)
        pc += 4
        s.step(pc, enc_sw(15, 14, 0) if use else enc_li(15, 0), lambda n: regs.get(n, 0))
        return s.finish()

    def test_out_of_set_byte_loaded_and_used_is_realized(self):
        reasons, _ = self.run_body(0x40)
        self.assertEqual(len(reasons), 1)
        self.assertIn("r_llc_llcp_send_eco a1+0 = 0x40 read", reasons[0])

    def test_in_set_byte_is_not_realized(self):
        reasons, unrealized = self.run_body(0x18)
        self.assertEqual(reasons, [])
        self.assertEqual(unrealized, ["ptrfield r_llc_llcp_send_eco a1"])

    def test_byte_stored_to_first_is_not_checked(self):
        reasons, _ = self.run_body(0x40, prelude=[("write", enc_sw(0, 11, 0))])
        self.assertEqual(reasons, [])

    def test_unused_load_is_not_realized(self):
        reasons, _ = self.run_body(0x40, use=False)
        self.assertEqual(reasons, [])

    def test_control_a_widened_set_admits_the_byte(self):
        reasons, _ = self.run_body(0x40, offsets={"0": list(range(25)) + [0x40]})
        self.assertEqual(reasons, [])


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (UnderUv runs these with it)")
class Screen(unittest.TestCase):
    NAME = "r_lld_test_start"   # a0: the callers' test-parameter object; +0 is {0, 1} at every call site

    def stream(self, fill, rows=None):
        """targets.cases' BT screen over one hand-made case (a0 into the arena, byte 0 = FILL)."""
        raw = bytearray(0x4000)
        raw[0x2800:0x2810] = bytes([fill]) * 16
        base = iter([((ARENA + 0x2800,), targets.CaseMemory(bytes(raw)))])
        patches = [mock.patch.object(targets, "_cases_overridden", lambda *a, **k: base)]
        if rows is not None:
            patches.append(mock.patch.object(targets, "btdm_ptr_rows", lambda name: rows))
        for p in patches:
            p.start()
        try:
            return list(targets.cases(self.NAME, ARENA, None, None, None))
        finally:
            for p in patches:
                p.stop()

    def ptr_conds(self, memory):
        return [c for c in domain_label.conditions_of(memory) if c["kind"] == "ptrfield"]

    def test_out_of_set_case_carries_the_condition_and_gets_a_twin(self):
        out = self.stream(0x33)
        twins = [m for _, m in out if getattr(m, "domain_twin", False)]
        (c,) = self.ptr_conds(out[0][1])
        self.assertEqual((c["reg"], c["base"], c["offsets"]["0"]), (10, ARENA + 0x2800, [0, 1]))
        ptw = [m for m in twins if m[0x2800] == 0]
        self.assertEqual(len(ptw), 1)
        self.assertEqual(bytes(ptw[0][0x2801:0x2810]), bytes([0x33]) * 15)   # unconstrained bytes kept
        self.assertEqual(len(self.ptr_conds(ptw[0])), 1)

    def test_in_set_case_carries_the_condition_without_a_twin(self):
        out = self.stream(1)
        self.assertEqual(len(self.ptr_conds(out[0][1])), 1)
        self.assertFalse([m for _, m in out if getattr(m, "domain_twin", False) and m[0x2800] == 0])

    def test_control_without_the_row_no_condition(self):
        out = self.stream(0x33, rows={})
        self.assertEqual(self.ptr_conds(out[0][1]), [])


class UnderUv(unittest.TestCase):
    def test_screen_with_pinned_unicorn(self):
        if HAVE_UNICORN:
            self.skipTest("unicorn importable: Screen ran directly")
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_bt_ptr_fields.Screen"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        for n in [n for n in dir(Screen) if n.startswith("test_")]:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


if __name__ == "__main__":
    unittest.main()
