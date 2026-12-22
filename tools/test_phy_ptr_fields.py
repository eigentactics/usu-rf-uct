# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy pointer-field screen (phy-ptrscreen, 2026-12-22): writer census with values
(evidence/c3-snowball-08/phy-ptrscreen/phyparam_fields.py), the screen table
(oracle/rv32/phy_ptr_fields.json), label_realize's "ptrfield" conditions and targets._phy_stub_domain.

- Census (riscv32-esp-elf-as): a writer storing a constant puts it in the field's set; a mutated second
  writer with another constant widens the set; a writer storing a loaded value makes the field
  unconstrained.
- Table (stdlib): the tracked table is what screen_table() makes of the committed census (rev3), and the
  rev101 census gives the same table; no row names a register the out-parameter ruling frees; a census row
  for a free register is dropped (control).
- Realization (stdlib): an out-of-set entry byte the body loads and uses realizes the condition, naming
  register and offset; an in-set byte, a byte stored to first, an object handed to a callee first, and a
  loaded value the body never uses do not.
- Screen (unicorn, under uv when not importable here): a wr_rf_freq_mem case whose pointed-to bytes are out
  of set carries the condition and gets a twin with them set; an in-set case carries it with no twin; with
  the table row removed no condition is attached (control); an out-parameter-only body gets none.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import syspath_guard

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "evidence/c3-snowball-08/phy-ptrscreen"
TABLE = ROOT / "oracle/rv32/phy_ptr_fields.json"
PTR_FIELDS = ROOT / "evidence/c3-snowball-08/phy-argscreen/ptr_fields.json"
ARENA = 0x400000

with syspath_guard.rv32_capacity():
    import domain_label
    import label_realize as lr
    try:  # targets' libphy screen imports the callback modules, which import unicorn
        import wave44_callbacks  # noqa: F401
        import targets
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

with syspath_guard.rv32_capacity(str(EVID), str(EVID.parent / "libphy" / "desk")):
    import phyparam_fields as pf  # noqa: E402

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


def free_regs():
    return {(b, k) for b, r in json.loads(PTR_FIELDS.read_text()).items() for k, v in r.items()
            if v["field_screen"].startswith("free")}


class Table(unittest.TestCase):
    def test_table_follows_from_the_committed_census(self):
        for rev in (3, 101):
            census = json.loads((EVID / f"fields-rev{rev}.json").read_text())
            self.assertEqual(pf.screen_table(census["screen"], free_regs()), json.loads(TABLE.read_text()), rev)

    def test_no_row_names_an_out_parameter_only_register(self):
        rows = json.loads(TABLE.read_text())["bodies"]
        self.assertFalse({(b, k) for b, r in rows.items() for k in r} & free_regs())

    def test_control_a_free_register_with_exact_bytes_is_dropped(self):
        screen = {"get_iq_value": {"a0": {"targets": [], "merged": {"0": [1]}}},
                  "wr_rf_freq_mem": {"a1": {"targets": [], "merged": {"8": [0]}}}}
        self.assertIn(("get_iq_value", "a0"), free_regs())
        out = pf.screen_table(screen, free_regs())["bodies"]
        self.assertNotIn("get_iq_value", out)
        self.assertIn("wr_rf_freq_mem", out)                       # the same row for a screened register stays
        self.assertIn("get_iq_value", pf.screen_table(screen, set())["bodies"])  # and without the ruling it would not

    def test_byte_runs_round_trip(self):
        t = [{"values": [0]}, {"values": [0]}, {"unconstrained": ["w"]}, {"values": [0]}]
        self.assertEqual(pf.unrun(pf.runs(t)), t)
        self.assertEqual([r["bytes"] for r in pf.runs(t)], [[0, 1], [2, 2], [3, 3]])


def enc_lw(rd, rs1, imm):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | 2 << 12 | rd << 7 | 0x03).to_bytes(4, "little")


def enc_sw(rs2, rs1, imm):
    return (((imm >> 5) & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | 2 << 12 | (imm & 31) << 7 | 0x23).to_bytes(4, "little")


def enc_jal(rd, imm):
    i = imm & 0x1FFFFF
    w = ((i >> 20) & 1) << 31 | ((i >> 1) & 0x3FF) << 21 | ((i >> 11) & 1) << 20 | ((i >> 12) & 0xFF) << 12
    return (w | rd << 7 | 0x6F).to_bytes(4, "little")


def enc_li(rd, imm):   # addi rd, zero, imm
    return ((imm & 0xFFF) << 20 | 0 << 15 | rd << 7 | 0x13).to_bytes(4, "little")


class Realization(unittest.TestCase):
    """wr_rf_freq_mem's shape: lw a7,8(a1) then sw a7,328(a5) (an MMIO store: a use)."""
    BASE, BODY = ARENA + 0x120, (0x1000, 0x1100)

    def run_body(self, byte8, prelude=(), use=True, offsets=None):
        cond = {"kind": "ptrfield", "name": "wr_rf_freq_mem", "reg": 11, "base": self.BASE, "span": 44,
                "offsets": offsets or {"8": [0], "9": [0], "10": [0], "11": [0]}}
        s = lr.Session([cond], (0x800000, 0x804000), (), self.BODY, None, ())
        regs = {11: self.BASE, 15: 0x6000E000, 10: 0}
        mem = {self.BASE + 8 + i: (byte8 if i == 0 else 0) for i in range(4)}
        pc = 0x1000
        for kind, insn in prelude:
            s.step(pc, insn, lambda n: regs.get(n, 0))
            if kind == "write":
                s.on_write_abs(self.BASE + 8, 4)
            pc += 4
        lw = enc_lw(17, 11, 8)
        s.step(pc, lw, lambda n: regs.get(n, 0))
        s.on_read_abs(self.BASE + 8, 4, lambda a: mem[a], pc, lw)
        pc += 4
        nxt = enc_sw(17, 15, 328) if use else enc_li(17, 0)
        s.step(pc, nxt, lambda n: regs.get(n, 0))
        return s.finish()

    def test_out_of_set_byte_loaded_and_used_is_realized(self):
        reasons, unrealized = self.run_body(0x5A)
        self.assertEqual(len(reasons), 1)
        self.assertIn("wr_rf_freq_mem a1+8 = 0x5a read", reasons[0])

    def test_in_set_byte_is_not_realized(self):
        reasons, unrealized = self.run_body(0)
        self.assertEqual(reasons, [])
        self.assertEqual(unrealized, ["ptrfield wr_rf_freq_mem a1"])

    def test_byte_stored_to_first_is_not_checked(self):
        reasons, _ = self.run_body(0x5A, prelude=[("write", enc_sw(0, 11, 8))])
        self.assertEqual(reasons, [])

    def test_object_handed_to_a_callee_first_is_not_checked(self):
        # jal ra,+0x400 (outside the body) with a1 = the object: the callee may write it
        reasons, _ = self.run_body(0x5A, prelude=[("call", enc_jal(1, 0x400))])
        self.assertEqual(reasons, [])

    def test_loaded_value_never_used_is_not_realized(self):
        reasons, _ = self.run_body(0x5A, use=False)
        self.assertEqual(reasons, [])

    def test_control_a_widened_set_admits_the_byte(self):
        reasons, _ = self.run_body(0x5A, offsets={"8": [0, 0x5A], "9": [0], "10": [0], "11": [0]})
        self.assertEqual(reasons, [])


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (UnderUv runs these with it)")
class Screen(unittest.TestCase):
    NAME = "wr_rf_freq_mem"   # (a0, a1): a1 the callers' frame array {result, result, 0}

    def screen(self, args, mem, name=None):
        stub = targets._phy_stub_domain(name or self.NAME, ARENA)
        args2, out = stub((tuple(a & 0xFFFFFFFF for a in args), mem))
        return out, list(stub.twins)

    def mem(self, fill):
        raw = bytearray(0x4000)
        raw[0x120:0x120 + 44] = bytes([fill]) * 44
        return bytes(raw)

    def ptr_conds(self, memory):
        return [c for c in domain_label.conditions_of(memory) if c["kind"] == "ptrfield"]

    def test_out_of_set_case_carries_the_condition_and_gets_a_twin(self):
        out, twins = self.screen((0, ARENA + 0x120), self.mem(0x33))
        (c,) = self.ptr_conds(out)
        self.assertEqual((c["reg"], c["base"]), (11, ARENA + 0x120))
        self.assertIsNone(domain_label.reason_of(out))     # realized (or not) on the retail run only
        self.assertEqual(len(twins), 1)
        targs, tmem = twins[0]
        self.assertEqual(targs, (0, ARENA + 0x120))
        self.assertEqual(bytes(tmem[0x128:0x12C]), bytes(4))
        self.assertEqual(bytes(tmem[0x120:0x128]), bytes([0x33]) * 8)   # unconstrained bytes kept
        self.assertTrue(getattr(tmem, "domain_twin", False))
        self.assertEqual(len(self.ptr_conds(tmem)), 1)

    def test_in_set_case_carries_the_condition_without_a_twin(self):
        out, twins = self.screen((0, ARENA + 0x120), self.mem(0))
        self.assertEqual(len(self.ptr_conds(out)), 1)
        self.assertEqual(twins, [])

    def test_control_without_the_row_no_condition(self):
        rows = json.loads(TABLE.read_text())["bodies"]
        rows.pop(self.NAME)
        with mock.patch.object(targets, "_PHY_PTR_ROWS", rows):
            out, twins = self.screen((0, ARENA + 0x120), self.mem(0x33))
        self.assertEqual(self.ptr_conds(out), [])
        self.assertEqual(twins, [])

    def test_out_parameter_only_body_gets_no_condition(self):
        self.assertEqual(targets.phy_ptr_rows("get_iq_value"), {})
        out, _ = self.screen((ARENA + 0x120,), self.mem(0x33), "get_iq_value")
        self.assertEqual(self.ptr_conds(out), [])


class UnderUv(unittest.TestCase):
    def test_screen_with_pinned_unicorn(self):
        if HAVE_UNICORN:
            self.skipTest("unicorn importable: Screen ran directly")
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_phy_ptr_fields.Screen"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        for n in [n for n in dir(Screen) if n.startswith("test_")]:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


CTL = """
    .text
    .globl writer_a
writer_a:
    lui a5,%hi(phy_param)
    addi a5,a5,%lo(phy_param)
    li a4,{a}
    sb a4,200(a5)
    ret
{extra}
"""
SECOND = """
    .globl writer_b
writer_b:
    lui a5,%hi(phy_param)
    addi a5,a5,%lo(phy_param)
    {value}
    sb a4,200(a5)
    ret
"""


@unittest.skipUnless(shutil.which("riscv32-esp-elf-as"), "needs riscv32-esp-elf-as")
class Census(unittest.TestCase):
    def byte200(self, extra=""):
        with tempfile.TemporaryDirectory() as d:
            src, obj = Path(d) / "c.S", Path(d) / "c.o"
            src.write_text(CTL.format(a=5, extra=extra))
            subprocess.run(["riscv32-esp-elf-as", "-march=rv32imc_zicsr", "-o", str(obj), str(src)], check=True)
            a = types.SimpleNamespace(objs=[str(obj)], targets="230,239", rev="-", rom_dis=None, rom_elf=None, ld=None)
            pg, roots, escapes = pf.run_census(a, "phy_param")
            table, _ = pf.byte_table(pg, escapes, "phy_param", bytes(844))
        return table[200]

    def test_constant_writer_puts_its_value_in_the_set(self):
        self.assertEqual(self.byte200(), {"values": [0, 5]})

    def test_mutated_second_writer_widens_the_set(self):
        self.assertEqual(self.byte200(SECOND.format(value="li a4,9")), {"values": [0, 5, 9]})

    def test_writer_storing_a_loaded_value_makes_the_field_unconstrained(self):
        got = self.byte200(SECOND.format(value="lbu a4,0(a0)"))
        self.assertIn("unconstrained", got)
        self.assertIn("writer_b+0x", got["unconstrained"][0])


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
