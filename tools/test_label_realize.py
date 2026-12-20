# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Path-sensitive libmesh labels (oracle/rv32/label_realize.py; review 45 R1/R4/R5).

Tier 1: the argument-provenance Realizer on hand-encoded instruction sequences, the condition helpers,
and source mutants each fact must catch. Tier 2 (needs ESP-IDF): the decoder against objdump over every
instruction of the pinned libmesh.a.
"""
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "oracle/rv32/label_realize.py"
A0, A1, A2, A4, S0, S1, SP, RA, T1, A5 = 10, 11, 12, 14, 8, 9, 2, 1, 6, 15
STACK, BODY, LOG, STUB = (0x7F00, 0x8000), (0x1000, 0x2000), 0x5000, 0x5010


def load(text=None):
    mod = types.ModuleType("label_realize_under_test")
    exec(compile(text or SOURCE.read_text(), str(SOURCE), "exec"), mod.__dict__)
    return mod


def i_type(op, f3, rd, rs1, imm):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op).to_bytes(4, "little")


def lw(rd, rs1, imm=0):
    return i_type(0x03, 2, rd, rs1, imm)


def addi(rd, rs1, imm):
    return i_type(0x13, 0, rd, rs1, imm)


def sw(rs2, rs1, imm=0):
    return ((imm >> 5 & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | 2 << 12 | (imm & 31) << 7 | 0x23).to_bytes(4, "little")


def beq(rs1, rs2):
    return (rs2 << 20 | rs1 << 15 | 0x63).to_bytes(4, "little")


def jalr(rd, rs1, imm=0):
    return i_type(0x67, 0, rd, rs1, imm)


def c_mv(rd, rs2):
    return (0b100 << 13 | rd << 7 | rs2 << 2 | 0b10).to_bytes(2, "little") + b"\0\0"


def run(m, flagged, program, regs=None):
    """PROGRAM: [(insn bytes, {reg: value} before it)]; returns the used origins."""
    r = m.Realizer(flagged, STACK, {LOG}, BODY)
    pc = BODY[0]
    for insn, values in program:
        state = {**(regs or {}), **values}
        r.step(pc, insn, lambda n: state.get(n, 0))
        pc += 4
    return r.used


def f_copy_then_branch(m):
    return run(m, [A0], [(c_mv(S0, A0), {}), (beq(S0, 0), {})]) == {A0}


def f_log_only_not_used(m):
    # R5: esp_mesh_txupQ_pending's __LINE__ argument reaches only the log call
    used = run(m, [A4], [(c_mv(A2, A4), {}), (jalr(RA, T1), {T1: LOG}), (addi(A4, 0, 5), {}), (beq(A4, 0), {})])
    return used == set()


def f_spill_and_reload(m):
    used = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (addi(A0, 0, 1), {}), (lw(S1, SP, 8), {SP: 0x7F80}),
                         (beq(S1, 0), {})])
    spill_only = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (addi(A0, 0, 1), {})])
    return used == {A0} and spill_only == set()


def f_overwritten_first(m):
    return run(m, [A0], [(addi(A0, 0, 5), {}), (beq(A0, 0), {})]) == set()


def f_call_and_return_use(m):
    call = run(m, [A1], [(jalr(RA, T1), {T1: STUB})]) == {A1}
    ret = run(m, [A0], [(jalr(0, RA), {RA: 0x9000})]) == {A0}
    clobbered = run(m, [A2], [(jalr(RA, T1), {T1: LOG}), (beq(A2, 0), {})]) == set()
    return call and ret and clobbered


def f_pointer_and_store_use(m):
    ptr = run(m, [A0], [(lw(A5, A0, 92), {A0: 0x402800})]) == {A0}
    store = run(m, [A1], [(sw(A1, A0, 4), {A0: 0x402800})]) == {A1}
    return ptr and store


def f_jump_within_body(m):
    jal_local = (0x100 << 21 | 0x6F).to_bytes(4, "little")          # jal x0, +0x200 (inside BODY)
    return run(m, [A1], [(jal_local, {})]) == set()


def f_sites(m):
    cond = {"wrong": [[A0], [A1, A2]]}
    return (m.arg_realized(cond, {A0, A2}) and not m.arg_realized(cond, {A0}) and not m.arg_realized(cond, {A1})
            and m.stub_realized({"real": [0, 1]}, 2) and not m.stub_realized({"real": [0, 1]}, 1)
            and m.stub_realized({"real": [0]}, -1) and m.global_realized({"values": [0]}, 3)
            and not m.global_realized({"values": [0, 3]}, 3))


def f_decode16(m):
    d = m.decode
    c_lw = (0b010 << 13 | (A1 - 8) << 7 | (A4 - 8) << 2).to_bytes(2, "little") + b"\0\0"
    c_swsp = (0b110 << 13 | (2 << 9) | S0 << 2 | 0b10).to_bytes(2, "little") + b"\0\0"    # sw s0,8(sp)
    c_jr = (0b100 << 13 | RA << 7 | 0b10).to_bytes(2, "little") + b"\0\0"
    return (d(c_mv(S0, A0))[:4] == (2, "copy", S0, [A0]) and d(c_lw)[1:5] == ("load", A4, [A1], (A1, 0))
            and d(c_swsp)[1:5] == ("store", 0, [SP, S0], (SP, 8)) and d(c_jr)[1:5] == ("jump", 0, [RA], (RA, 0)))


FACTS = {n[2:]: f for n, f in globals().items() if n.startswith("f_")}
MUTANTS = [
    ("copy_then_branch", '        if kind == "copy":\n            self._set(rd, self._of(srcs))', '        if kind == "copy":\n            self._set(rd, set())'),
    ("log_only_not_used", "            if target not in self.log_targets:", "            if True:"),
    ("spill_and_reload", "            if self.stack[0] <= addr < self.stack[1]:\n                o = self._of([value])",
     "            if False:\n                o = self._of([value])"),
    ("overwritten_first", "            self._set(rd, set())", "            pass"),
    ("call_and_return_use", "                self.used |= self._of([10, 11])", "                pass"),
    ("pointer_and_store_use", "            else:\n                self.used |= self._of([value])", "            else:\n                pass"),
    ("jump_within_body", '            if kind == "jump" and self.body[0] <= target < self.body[1]:', '            if False:'),
    ("sites", '    return all(any(k in used for k in wrong) for wrong in condition["wrong"])',
     '    return any(any(k in used for k in wrong) for wrong in condition["wrong"])'),
    ("decode16", "        return \"load\", rdp, [rs1p], (rs1p, off)                           # c.lw",
     "        return \"load\", rs1p, [rdp], (rdp, off)                           # c.lw"),
]


class Facts(unittest.TestCase):
    pass


for _n, _f in FACTS.items():
    setattr(Facts, f"test_{_n}", (lambda f: lambda self: self.assertTrue(f(load())))(_f))


class NegativeControls(unittest.TestCase):
    def test_every_fact_has_a_mutant(self):
        self.assertEqual({m[0] for m in MUTANTS}, set(FACTS))

    def test_each_mutant_fails_its_fact(self):
        text = SOURCE.read_text()
        for fact, find, repl in MUTANTS:
            with self.subTest(fact=fact):
                self.assertEqual(text.count(find), 1, "mutation anchor not unique")
                try:
                    holds = FACTS[fact](load(text.replace(find, repl)))
                except Exception:
                    holds = False
                self.assertFalse(holds, f"mutant not caught: {fact}")


REG = {n: i for i, n in enumerate("zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 "
                                  "s10 s11 t3 t4 t5 t6".split())}


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-objdump"), "needs ESP-IDF (tier 2)")
class DecoderAgainstObjdump(unittest.TestCase):
    """Every load, store, register move and branch in the pinned libmesh.a: the decoder's kind, destination
    and base/value registers agree with objdump's reading."""

    def test_libmesh(self):
        m = load()
        lib = Path(os.environ["IDF_PATH"], "components/esp_wifi/lib/esp32c3/libmesh.a")
        text = subprocess.run(["riscv32-esp-elf-objdump", "-d", "-M", "no-aliases", str(lib)], capture_output=True,
                              text=True, check=True).stdout
        checked = 0
        for line in text.splitlines():
            mm = re.match(r"\s+[0-9a-f]+:\s+([0-9a-f]{4}(?:[0-9a-f]{4})?)\s+(\S+)\s*(.*)$", line)
            if not mm:
                continue
            raw, mnem, ops = mm.group(1), mm.group(2), mm.group(3).split("#")[0].strip()
            word = int(raw, 16)
            insn = word.to_bytes(len(raw) // 2, "little") + b"\0\0"
            size, kind, rd, srcs, extra = m.decode(insn)
            args = [o.strip() for o in ops.split(",")] if ops else []
            with self.subTest(line=line.strip()):
                self.assertEqual(size, len(raw) // 2)
                if mnem in ("lw", "lh", "lhu", "lb", "lbu", "c.lw", "c.lwsp"):
                    base = re.match(r"(-?\d+)\((\w+)\)", args[1])
                    self.assertEqual((kind, rd, extra), ("load", REG[args[0]], (REG[base.group(2)], int(base.group(1)))))
                elif mnem in ("sw", "sh", "sb", "c.sw", "c.swsp"):
                    base = re.match(r"(-?\d+)\((\w+)\)", args[1])
                    self.assertEqual((kind, srcs, extra[1]), ("store", [REG[base.group(2)], REG[args[0]]], int(base.group(1))))
                elif mnem == "c.mv":
                    self.assertEqual((kind, rd, srcs), ("copy", REG[args[0]], [REG[args[1]]]))
                elif mnem in ("beq", "bne", "blt", "bge", "bltu", "bgeu"):
                    self.assertEqual((kind, srcs), ("branch", [REG[args[0]], REG[args[1]]]))
                elif mnem in ("c.beqz", "c.bnez"):
                    self.assertEqual((kind, srcs), ("branch", [REG[args[0]]]))
                elif mnem in ("jal", "c.jal", "jalr", "c.jalr", "c.jr", "c.j"):
                    self.assertIn(kind, ("call", "jump"))
                else:
                    continue
                checked += 1
        self.assertGreater(checked, 10000)


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-gcc"), "needs ESP-IDF (tier 2)")
class Integration(unittest.TestCase):
    """The realization end to end on a real body (base cases only, so no generated pools are needed)."""

    @unittest.skipUnless((ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                         "needs the generated calleeargs tables (oracle/rv32/calleeargs_live.json)")
    def test_mesh_select_parent_empty_list_is_in_domain(self):
        # review 45's counterexample: base case 2 has an empty candidate list; retail reads it, returns 0 and
        # calls nothing, so its s_layer_backoff_times condition is attached but never realized
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["python3", "-B", str(ROOT / "tools/regress.py"), "mesh_select_parent", "--receipts", d,
                                "--report", str(Path(d, "report.json"))], capture_output=True, text=True, timeout=900)
            r = __import__("json").loads(Path(d, "mesh_select_parent.json").read_text())
        labelled = {c["case"] for c in r.get("beyond_domain_cases") or []}
        unrealized = {u["case"]: u["conditions"] for u in r.get("unrealized_conditions") or []}
        self.assertEqual(r["outcome"], "accepted", p.stdout[-2000:])
        self.assertNotIn(2, labelled)
        self.assertIn("global s_layer_backoff_times+0", unrealized.get(2, []))

    def test_image_load_ranges_from_a_built_image(self):
        # review 45 R6: from_elf on a linked retail image: its executable sections are code
        import importlib.util
        spec = importlib.util.spec_from_file_location("image_load_t", ROOT / "oracle/rv32/image_load.py")
        il = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(il)
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, "t.S")
            src.write_text(".section .text.f\n.globl f\nf: ret\n.section .rodata.k\nk: .word 1\n.section .data.v\nv: .word 2\n")
            subprocess.run(["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-nostdlib", "-Wl,-Ttext=0x10000",
                            "-Wl,-e,f", "-o", str(Path(d, "t.elf")), str(src)], check=True)
            s = il.ImageLoads.from_elf(Path(d, "t.elf"), window=(0x10000, 0x30000))
        kinds = {k for _, _, k in s.ranges}
        self.assertEqual(kinds, {il.CODE, il.RO})
        self.assertIsNotNone(s.decide(0x10000))
        ro = next(lo for lo, _, k in s.ranges if k == il.RO)
        self.assertIsNone(s.decide(ro))


RATE = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
# Review 47's candidate mutants: real C bugs whose mismatches fall only on cases with over-realized labels.
# They must FAIL (mismatch_fails excuses only realized code loads until R-A/R-B/R-C land).
CANDIDATE_MUTANTS = [
    ("A", "mesh_nwk_process_nvs_settings", "    esp_mesh_ap_list_clear(s_parent_root_children_list);\n", ""),
    ("B", "candidate_monitor_timer_start", "        return mesh_disable_parent_switch_monitor(event, switched);\n",
     "        return 0x5a5a;\n"),
]


UV_PY = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python", "-B"]
OSI_ELF = ROOT / "local/cumulative-check/removed/c3_diagnostic.elf"


def _prepare_tier2():
    """Tier 2: make the generated tables and the two searched pools these controls need, deterministically
    (oracle/regenerate-cases.py, PYTHONHASHSEED=0). Raises AssertionError when anything is missing: a negative
    control must not skip silently in CI (coordinator ruling, 2026-12-20)."""
    if not shutil.which("uv"):
        raise AssertionError("tier 2: uv is required to run the Mutant A/B controls")
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    if not (ROOT / "oracle/rv32/calleeargs_live.json").is_file():
        if not OSI_ELF.is_file():
            raise AssertionError(f"tier 2: {OSI_ELF} missing (tier 2's C3 diagnostic build makes it)")
        for cmd in (["oracle/rv32/calleeargs_live.py", "--osi-elf", str(OSI_ELF)],
                    ["oracle/rv32/btdm_live_args.py", "--calleeargs"], ["oracle/rv32/table_links.py"]):
            p = subprocess.run(UV_PY + cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600, env=env)
            if p.returncode:
                raise AssertionError(f"tier 2: {cmd[0]} failed: {p.stderr[-1500:]}")
    for _, name, _, _ in CANDIDATE_MUTANTS:
        if not (ROOT / f"oracle/rv32/mesh_cases/{name}.json").is_file():
            p = subprocess.run(UV_PY + ["oracle/regenerate-cases.py", "--target", "rv32", "--only", name, "--no-tables"],
                               cwd=ROOT, capture_output=True, text=True, timeout=7200, env=env)
            if p.returncode or not (ROOT / f"oracle/rv32/mesh_cases/{name}.json").is_file():
                raise AssertionError(f"tier 2: regenerating the {name} pool failed: {p.stdout[-800:]} {p.stderr[-800:]}")


@unittest.skipUnless(os.environ.get("IDF_PATH"), "tier 1: the Mutant A/B controls run at tier 2 (they need ESP-IDF, "
                     "the generated calleeargs tables and the searched libmesh pools, which tier 2 makes)")
class CandidateMutantsFail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _prepare_tier2()

    def test_each_mutant_fails(self):
        for mid, name, find, repl in CANDIDATE_MUTANTS:
            with self.subTest(mutant=mid):
                src = (RATE / f"{name}.c").read_text()
                self.assertEqual(src.count(find), 1)
                with tempfile.TemporaryDirectory() as d:
                    c = Path(d, f"{name}.c")
                    c.write_text(src.replace(find, repl))
                    r = Path(d, "r.json")
                    p = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/verify.py"), name, str(c),
                                        "--receipt", str(r)], cwd=ROOT, capture_output=True, text=True, timeout=900)
                    self.assertTrue(r.is_file(), p.stderr[-2000:])
                    outcome = __import__("json").loads(r.read_text())["outcome"]
                self.assertNotEqual(outcome, "accepted", f"mutant {mid} accepted")


if __name__ == "__main__":
    unittest.main()
