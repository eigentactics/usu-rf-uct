# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's comparison of the contents behind a stack-pointer argument, spmem
(evidence/verifier-audit-01, class C; section-spmem.md).

spmem.py has no imports, so it is loaded by path here without touching sys.path. The store
hook runs on a real Unicorn RV32 CPU, and spmem_extent.py on a real -g build, in child
processes (uv; the extent test also needs the IDF toolchain). verify.py's wiring is checked
by the committed mutant evidence.

- Stores are marked WRITTEN; a 4-byte store of a callee-saved entry value or STOP is SPILL.
- A site is kept for every "SP" field; one whose register holds no stack address is a marker.
  compare() skips a field off the stack on both sides ("outside_stack") and fails one on the
  stack on one side only. REGISTER_FIELDS limits which fields are registers, with a reason.
- With an extent, every byte retail wrote must be written by the candidate with the same
  value; bytes retail left unwritten are not compared; spills count as unwritten.
- Fallback compares the written run exactly: length, truncation and bytes.
- Stack-address words compare equal at any alignment; other words do not.
- Extents: a typed pointee wins over a smaller local; uint8_t * takes a length parameter or
  the local; the -g twin's code must equal the graded build's.
- C1 and C2 are behavior_failures in both modes with an spmem diagnostic, and the unmutated
  copies are accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "unicorn==2.1.4", "--with", "pyelftools==0.33"]
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/spmem"


def load():
    spec = importlib.util.spec_from_file_location("spmem_under_test", RV / "spmem.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeRv:
    UC_RISCV_REG_A0 = 10
    UC_RISCV_REG_RA = 1


class FakeUc:
    UC_HOOK_MEM_WRITE = 99


class FakeCpu:
    def __init__(self):
        self.hooks, self.regs, self.mem = [], {}, {}

    def hook_add(self, kind, fn, begin, end):
        self.hooks.append((kind, fn, begin, end))

    def reg_read(self, reg):
        return self.regs.get(reg, 0)

    def mem_read(self, address, size):
        return bytearray(self.mem.get(address + i, 0xee) for i in range(size))


class FakeExtents:
    def __init__(self, result):
        self.result = result

    def extent(self, ra, reg, address, read_reg):
        return self.result


class Sites(unittest.TestCase):
    def setUp(self):
        self.s = load()
        self.base = self.s.STACK_LO + 0x2f00

    def side(self, stores, extent=None, index=0, regs=None):
        cpu = FakeCpu()
        t = self.s.Tracker(cpu, FakeUc, FakeRv)
        t.reset(index)
        t.extents = FakeExtents(extent) if extent else None
        for address, data in stores:
            for i, b in enumerate(data):
                cpu.mem[address + i] = b
            t.on_write(cpu, None, address, len(data), int.from_bytes(data, "little"), None)
        cpu.regs.update(regs or {10: self.base})
        return t, cpu

    def sites(self, stores, extent=None, item=("send", "SP"), **kw):
        t, _ = self.side(stores, extent, **kw)
        t.capture(item)
        return t.observed

    def test_hook_range_and_marks(self):
        t, cpu = self.side([(self.base, b"\x01\x02")])
        kind, _, begin, end = cpu.hooks[0]
        self.assertEqual((kind, begin, end), (99, self.s.STACK_LO, self.s.STACK_LO + self.s.STACK_BYTES - 1))
        spill = (((0x9158ca1d * 8) ^ (3 * 0x9137)) & 0xffffffff).to_bytes(4, "little")  # s0, case 3
        t, _ = self.side([(self.base, spill), (self.base + 4, self.s.STOP.to_bytes(4, "little")),
                          (self.base + 8, b"\x00\x00\x01\x00")], index=3)
        self.assertEqual(bytes(t.marks[0x2f00:0x2f0c]), b"\x02" * 8 + b"\x01" * 4)

    def test_sites_keep_record_and_register(self):
        got = self.sites([(self.base, b"\x07")], item=("send", 5, "SP", "SP"),
                         regs={11: self.base, 12: 0x7f0000})
        self.assertEqual([(s[0], s[1], s[2], s[3]) for s in got], [(0, "send", 1, self.base), (0, "send", 2, None)])

    def test_extent_written_bytes_must_match(self):
        ext = ("type", 4)
        r = self.sites([(self.base, b"\x04\x01")])                       # retail wrote 2 of 4
        same = self.sites([(self.base, b"\x04\x01")], ext)
        more = self.sites([(self.base, b"\x04\x01\x00\x00")], ext)      # C also fills the rest
        short = self.sites([(self.base, b"\x04")], ext)                  # C leaves byte 1 unwritten
        other = self.sites([(self.base, b"\x03\x01")], ext)
        self.assertIsNone(self.s.compare(r, same))
        self.assertIsNone(self.s.compare(r, more))
        self.assertIn("unwritten at +1", self.s.compare(r, short)["why"])
        self.assertIn("byte differs at +0", self.s.compare(r, other)["why"])

    def test_spill_is_not_data(self):
        ext = ("local", 4)
        spill = (((0x9158ca1d * 9) ^ 0) & 0xffffffff).to_bytes(4, "little")  # s1, case 0
        r = self.sites([])
        c = self.sites([(self.base, spill)], ext)
        self.assertIsNone(self.s.compare(r, c))
        r = self.sites([(self.base, b"\x01\x02\x03\x04")])
        self.assertIn("unwritten", self.s.compare(r, c)["why"])

    def test_fallback_is_exact(self):
        r = self.sites([(self.base, b"\x01\x02\x03\x04")])
        self.assertIsNone(self.s.compare(r, self.sites([(self.base, b"\x01\x02\x03\x04")])))
        self.assertEqual(self.s.compare(r, self.sites([(self.base, b"\x01\x02\x03")]))["cls"], "fallback")
        longer = self.sites([(self.base, b"\x01\x02\x03\x04\x05")])
        self.assertIsNotNone(self.s.compare(r, longer))

    def test_cap_truncation_in_fallback(self):
        cap = self.s.CAP
        r = self.sites([(self.base, bytes(cap))])
        c = self.sites([(self.base, bytes(cap + 1))])
        d = self.s.compare(r, c)
        self.assertEqual((d["retail"][1], d["candidate"][1]), (False, True))

    def test_stack_words_normalised(self):
        ext = ("type", 7)
        r = self.sites([(self.base, b"\x02\x18\x00\xd8\x2f\x80\x00")])      # packed: address at +3
        c = self.sites([(self.base, b"\x02\x18\x00\xdc\x2f\x80\x00")], ext)
        self.assertIsNone(self.s.compare(r, c))
        c = self.sites([(self.base, b"\x02\x18\x00\xdc\x2f\x40\x00")], ext)  # 0x402fdc: not stack
        self.assertIsNotNone(self.s.compare(r, c))

    def test_outside_stack_skipped_and_counted(self):
        r = self.sites([], item=("send", "SP"), regs={10: 0x7f0000})
        c = self.sites([], ("type", 4), item=("send", "SP"), regs={10: 0x7f0004})
        counts = {}
        self.assertIsNone(self.s.compare(r, c, counts))
        self.assertEqual(counts["outside_stack"], 1)

    def test_stack_pointer_on_one_side_only_fails(self):
        r = self.sites([], item=("send", "SP"), regs={10: 0x7f0000})
        c = self.sites([], ("type", 4), item=("send", "SP"), regs={10: self.base})
        self.assertEqual(self.s.compare(r, c)["why"], "stack pointer on one side only")
        self.assertEqual(self.s.compare(c, r)["why"], "stack pointer on one side only")

    def test_register_fields(self):
        got = self.sites([], item=("ppSubFromAMPDU", 1, 2, "SP"), regs={10: 1, 11: 2, 12: self.base})
        self.assertEqual(got, [])
        self.assertEqual(self.s.register_fields("send"), 8)
        for name in self.s.REGISTER_FIELDS:
            self.s.register_fields(name)
        self.s.REGISTER_FIELDS["probe"] = (1, "short")
        with self.assertRaises(ValueError):
            self.s.register_fields("probe")

    def test_register_fields_agree_with_arity(self):
        """A REGISTER_FIELDS entry may not disagree with the ARITY of a family that declares the same
        callee. Derived from ARITY outright, the table lost 207 real spmem sites: ARITY describes a
        family's generic recording path, not every record (wave42 hal_get_sta_tsf is ARITY 0 but is
        recorded as ('hal_get_sta_tsf', 'SP', 'SP')). r3 item 2, rejected; see section-spmem."""
        import ast
        declared = {}
        for path in sorted(RV.glob("wave*_callbacks.py")):
            for node in ast.parse(path.read_text()).body:
                if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                        and any(isinstance(t, ast.Name) and t.id == "ARITY" for t in node.targets)):
                    for k, v in zip(node.value.keys, node.value.values):
                        if isinstance(k, ast.Constant) and isinstance(v, ast.Constant):
                            declared.setdefault(k.value, {})[path.stem] = v.value
        for name, (n, _) in self.s.REGISTER_FIELDS.items():
            for family, count in declared.get(name, {}).items():
                self.assertEqual(n, count, f"REGISTER_FIELDS[{name!r}] = {n}, {family} ARITY = {count}")
        self.assertEqual(declared["ppSubFromAMPDU"], {"wave41_callbacks": 2})

    def test_site_lists_must_pair(self):
        r = self.sites([], item=("send", "SP", "SP"), regs={10: self.base, 11: self.base})
        c = self.sites([], ("type", 1), item=("send", "SP"))
        self.assertEqual(self.s.compare(r, c)["reason"], "site lists differ")

    def test_exemptions(self):
        self.assertEqual(self.s.SPMEM_EXEMPT, {})
        self.assertIsNone(self.s.exempt_reason("anything"))
        for bad in ("", "   ", 3):
            self.s.SPMEM_EXEMPT["probe"] = bad
            with self.assertRaises(ValueError):
                self.s.exempt_reason("probe")


HOOK = r"""
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("spmem_child", Path(sys.argv[1]) / "spmem.py")
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
import unicorn as uc
from unicorn import riscv_const as rv
cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
cpu.mem_map(0x10000, 0x1000)
cpu.mem_map(s.STACK_LO, s.STACK_BYTES)
cpu.mem_write(s.STACK_LO, b"\x55" * s.STACK_BYTES)   # harness fill: not marked
t = s.Tracker(cpu, uc, rv)
code = (0x00b52023).to_bytes(4, "little") + (0x00c50223).to_bytes(4, "little")   # sw a1,0(a0); sb a2,4(a0)
cpu.mem_write(0x10000, code)
base = s.STACK_LO + 0x2f00
cpu.reg_write(rv.UC_RISCV_REG_A0, base)
cpu.reg_write(rv.UC_RISCV_REG_A1, 0x04030201)
cpu.reg_write(rv.UC_RISCV_REG_A2, 0x99)
cpu.emu_start(0x10000, 0x10008)
print(json.dumps(list(t.marks[0x2f00:0x2f06])))
"""

EXTENT_C = r"""
#include <stdint.h>
struct pdu { uint8_t op; uint8_t body[11]; };
extern void send_pdu(struct pdu *p);
extern void sink(uint8_t *data, uint32_t len);
__attribute__((noipa)) void send_bytes(uint8_t *data, uint32_t len) { sink(data, len); }
extern void send_raw(uint8_t *data);
void probe(void)
{
    uint8_t small[4] = {1, 2, 3, 4};
    struct pdu p = {4, {0}};
    send_pdu((struct pdu *)small);   /* typed pointee (12) wins over the 4-byte local */
    send_bytes(small, 3);            /* length parameter */
    send_raw(&p.op + 2);             /* no size: rest of the covering local */
    send_pdu(&p);
}
extern void get_word(void *w);
extern void get_block(void *b);
extern void use(uint32_t v);
void scoped(int which)
{
    if (which) { uint32_t w = 0; get_word(&w); use(w); }        /* one slot, two scopes */
    else { uint8_t b[8] = {0}; get_block(b); use(b[3]); }
}
"""

EXTENT = r"""
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("e", Path(sys.argv[1]) / "spmem_extent.py")
e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
from elftools.elf.elffile import ELFFile
d = Path(sys.argv[2])
x = e.Extents(d / "g.elf", "probe", 0x803000)
pcs = sorted(x.sites)
out = {"identical": e.identical_text(d / "n.elf", d / "g.elf"), "differs": e.identical_text(d / "n.elf", d / "other.elf")}
# the call sites in order; the a0 value each passes is the stack address of the argument
import re
out["sites"] = []
for pc in pcs:
    params = x.sites[pc]
    out["sites"].append([None if params is None else len(params)])
out["locals"] = sorted([hi - lo for lo, hi, _ in x.locals])
small = next(lo for lo, hi, _ in x.locals if hi - lo == 4)
pdu = next(lo for lo, hi, _ in x.locals if hi - lo == 12)
by = lambda name: [pc for pc in pcs if x.callees[pc] == name]
out["callees"] = [x.callees[pc] for pc in pcs]
out["typed_small"] = x.extent(by("send_pdu")[0], 0, small, lambda r: 0)
out["length"] = x.extent(by("send_bytes")[0], 0, small, lambda r: 3 if r == 1 else 0)
out["raw_inner"] = x.extent(by("send_raw")[0], 0, pdu + 2, lambda r: 0)
out["typed_pdu"] = x.extent(by("send_pdu")[1], 0, pdu, lambda r: 0)
out["nowhere"] = x.extent(0x12345, 0, 0x803ff0, lambda r: 0)
y = e.Extents(d / "g.elf", "scoped", 0x803000)
shared = [lo for lo, hi, sc in y.locals if [l for l, h, s in y.locals if l == lo and s != sc]]
out["shared_slot"] = bool(shared)
pc = {y.callees[k]: k for k in y.sites}
if shared:
    out["scoped_word"] = y.local_rest(shared[0], pc["get_word"] - 1)
    out["scoped_block"] = y.local_rest(shared[0], pc["get_block"] - 1)
print(json.dumps(out))
"""


TWIN = r"""
import importlib.util, json, shutil, sys
from pathlib import Path
here, d = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32_spmem", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
cc = ["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
      "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-g", "-c"]
ld = json.loads(sys.argv[3])
out = {}
for label, src in (("same", "p.c"), ("other", "q.c")):
    w = d / label
    w.mkdir()
    shutil.copy(d / "n.elf", w / "candidate.elf")
    shutil.copy(d / src, w / src)
    v.SPMEM_TWIN[str(w)] = ([*cc, src, "-o", "candidate-g.o"], [*ld, "candidate-g.o", "-o", "candidate-g.elf"])
    out[label] = v.spmem_twin(w, "probe", [])
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class UnicornHook(unittest.TestCase):
    def test_emulated_stores_are_marked(self):
        p = subprocess.run([*UV, "python", "-B", "-c", HOOK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]), [1, 1, 1, 1, 1, 0])


@unittest.skipUnless(shutil.which("uv") and shutil.which("riscv32-esp-elf-gcc"), "needs uv and the IDF toolchain")
class DwarfExtents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "p.c").write_text(EXTENT_C)
        (d / "q.c").write_text(EXTENT_C.replace("{1, 2, 3, 4}", "{1, 2, 3, 5}"))
        cc = ["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
              "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-c"]
        ld = ["riscv32-esp-elf-ld", "-melf32lriscv", "--no-relax", "-e", "probe", "-Ttext", "0x10000",
              "--defsym", "send_pdu=0x20000", "--defsym", "sink=0x20010", "--defsym", "send_raw=0x20020", "--defsym", "memcpy=0x20030", "--defsym", "memset=0x20040",
              "--defsym", "get_word=0x20050", "--defsym", "get_block=0x20060", "--defsym", "use=0x20070",
              "--require-defined", "scoped"]
        for src, extra, obj, elf in (("p.c", [], "n.o", "n.elf"), ("p.c", ["-g"], "g.o", "g.elf"),
                                     ("q.c", ["-g"], "o.o", "other.elf")):
            subprocess.run([*cc, *extra, src, "-o", obj], cwd=d, check=True)
            subprocess.run([*ld, obj, "-o", elf], cwd=d, check=True)
        p = subprocess.run([*UV, "python", "-B", "-c", EXTENT, str(RV), str(d)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])
        p = subprocess.run([*UV, "python", "-B", "-c", TWIN, str(RV), str(d), json.dumps(ld)],
                           capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.twin = json.loads(p.stdout.strip().splitlines()[-1])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_identity(self):
        self.assertIsNone(self.out["identical"])
        self.assertIn("code differs", self.out["differs"])

    def test_verify_twin_fails_closed(self):
        self.assertIsNone(self.twin["same"])
        self.assertIn("code differs", self.twin["other"] or "")

    def test_classes(self):
        self.assertEqual(self.out["locals"], [4, 12])
        self.assertEqual(self.out["typed_small"], ["type", 12])
        self.assertEqual(self.out["length"], ["length", 3])
        self.assertEqual(self.out["raw_inner"], ["local", 10])
        self.assertEqual(self.out["typed_pdu"], ["type", 12])
        self.assertEqual(self.out["nowhere"], ["fallback", None])

    def test_shared_slot_uses_the_local_in_scope(self):
        self.assertTrue(self.out["shared_slot"], "gcc no longer shares the slot; rewrite the probe")
        self.assertEqual((self.out["scoped_word"], self.out["scoped_block"]), (4, 8))


REGMAP = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32_regmap", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
out = {}
for family in ("wave54", "wave55", "wave57", "wave41"):
    m = v.record_registers_of(family, "probe_body")
    out[family] = {label: m(label) for label in ("plf_slot_8", "ip_slot_1668", "ppSubFromAMPDU", "phy_printf")}
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class RecordRegisters(unittest.TestCase):
    """Which register each record field holds is the family's own recording rule (integrator #954):
    the BT families record plf_slot_8 as (a1, a2) and ip_slot_1668 as (a0, a2), live-table order."""

    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", REGMAP, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_live_order(self):
        self.assertEqual(self.out["wave54"]["plf_slot_8"], [1, 2])
        self.assertEqual(self.out["wave54"]["ip_slot_1668"], [0, 2])
        old = list(range(2))  # the old reading: field i is a(i-1)
        self.assertNotEqual(self.out["wave54"]["plf_slot_8"], old)
        self.assertNotEqual(self.out["wave54"]["ip_slot_1668"], old)

    def test_unaligned_and_default(self):
        self.assertEqual(self.out["wave54"]["phy_printf"], [])
        self.assertEqual(self.out["wave41"]["ppSubFromAMPDU"], [0, 1])
        self.assertEqual(self.out["wave41"]["plf_slot_8"], list(range(8)))

    def test_tracker_uses_the_map(self):
        s = load()
        cpu = FakeCpu()
        base = s.STACK_LO + 0x2f00
        t = s.Tracker(cpu, FakeUc, FakeRv, regmap=lambda label: [1, 2])
        t.reset(0)
        cpu.regs.update({10: 0x7f0000, 11: base, 12: 5})
        t.capture(("plf_slot_8", "SP", 5))       # field 1 is a1, a stack address; a0 is not
        self.assertEqual([(x[2], x[3]) for x in t.observed], [(1, base)])
        old = s.Tracker(cpu, FakeUc, FakeRv)
        old.reset(0)
        old.capture(("plf_slot_8", "SP", 5))     # the old reading looked at a0
        self.assertEqual([(x[2], x[3]) for x in old.observed], [(0, None)])


class ClassCEvidence(unittest.TestCase):
    def test_c1_c2_fail_both_modes_and_unmutated_passes(self):
        files = sorted(EVIDENCE.glob("C[12]-*.json"))
        self.assertEqual(len(files), 2)
        for path in files:
            r = json.loads(path.read_text())
            self.assertEqual(r["baseline"]["outcome"], "accepted", path.name)
            for mode in ("normal", "strict"):
                self.assertEqual(r[mode]["outcome"], "behavior_failure", (path.name, mode))
                self.assertIn("spmem", r[mode]["diagnostic"], (path.name, mode))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
