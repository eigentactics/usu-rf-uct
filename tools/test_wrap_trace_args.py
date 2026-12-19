# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/wrap_trace.py --args-ring: the argument-recording trampoline is register-neutral.

Hermetic (no board): the generated trampoline for a body is assembled with the RISC-V toolchain and
run in Unicorn from __wrap_F to __real_F with every register holding a distinct sentinel. At
__real_F every register (ra, sp, gp, tp, t0-t6, s0-s11, a0-a7) must be unchanged, the ring
record must hold (index, ra, a0..a5), the call count must advance by one, and no memory outside
the ring and the trampoline's own 16 bytes below sp may change. The default (no --args-ring)
trampoline text is unchanged."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import wrap_trace  # noqa: E402

GCC = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc"))

RUN = textwrap.dedent('''
    import json, sys
    from elftools.elf.elffile import ELFFile
    from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32
    from unicorn import riscv_const as R
    elf = sys.argv[1]
    with open(elf, "rb") as f:
        e = ELFFile(f)
        sym = {s.name: s["st_value"] for s in e.get_section_by_name(".symtab").iter_symbols()}
        segs = [(s["p_vaddr"], s.data()) for s in e.iter_segments() if s["p_type"] == "PT_LOAD"]
    mu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    mu.mem_map(0, 0x60000)
    for addr, data in segs:
        mu.mem_write(addr, data)
    regs = {n: getattr(R, "UC_RISCV_REG_" + n.upper()) for n in
            ["ra", "sp", "gp", "tp", "t0", "t1", "t2", "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
             "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6"]}
    want = {}
    for i, (n, r) in enumerate(regs.items()):
        v = 0x11110000 + i * 0x101 if n != "sp" else 0x48000
        mu.reg_write(r, v)
        want[n] = v
    before = bytes(mu.mem_read(0, 0x60000))
    mu.emu_start(sym["__wrap_f"], sym["__real_f"], count=200)
    pc = mu.reg_read(R.UC_RISCV_REG_PC)
    got = {n: mu.reg_read(r) for n, r in regs.items()}
    after = bytes(mu.mem_read(0, 0x60000))
    ring, pos = sym["c3w_ring"], sym["c3w_ring_pos"]
    changed = [i for i in range(len(after)) if after[i] != before[i]]
    rec = [int.from_bytes(after[ring + 4 * k: ring + 4 * k + 4], "little") for k in range(8)]
    print(json.dumps({"pc": pc, "real": sym["__real_f"], "want": want, "got": got, "rec": rec,
                      "pos": int.from_bytes(after[pos:pos + 4], "little"),
                      "changed": changed, "ring": ring, "sp": want["sp"]}))
''')


@unittest.skipUnless(GCC and shutil.which("uv"), "needs the RISC-V toolchain (ESP-IDF tools) and uv")
class ArgsTrampolineIsRegisterNeutral(unittest.TestCase):
    def run_trampoline(self, trampoline_text):
        source = trampoline_text + textwrap.dedent('''
            .section .text.real,"ax",@progbits
            .globl __real_f
        __real_f:
            j __real_f
            .section .data
            .balign 4
            .globl c3w_ring_pos
        c3w_ring_pos:
            .word 0
            .globl c3w_ring
        c3w_ring:
            .space 2048 * 32
        ''')
        with tempfile.TemporaryDirectory() as tmp:
            src, elf = Path(tmp) / "t.S", Path(tmp) / "t.elf"
            src.write_text(source)
            subprocess.run([str(GCC[-1]), "-march=rv32imc", "-mabi=ilp32", "-nostdlib", "-Wl,-Ttext=0x10000",
                            "-Wl,-Tdata=0x20000", "-Wl,-e,__wrap_f", str(src), "-o", str(elf)], check=True)
            (Path(tmp) / "run.py").write_text(RUN)
            out = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "unicorn==2.1.4", "--with",
                                  "pyelftools==0.33", "python", str(Path(tmp) / "run.py"), str(elf)],
                                 capture_output=True, text=True, check=True).stdout
        return json.loads(out.strip().splitlines()[-1])

    def test_registers_and_record(self):
        index, ring = 3, 2048
        r = self.run_trampoline(wrap_trace.args_trampoline("f", index, ".text.c3w.3", ring))
        self.assertEqual(r["pc"], r["real"])
        self.assertEqual(r["got"], r["want"])
        w = r["want"]
        self.assertEqual(r["rec"], [index, w["ra"], w["a0"], w["a1"], w["a2"], w["a3"], w["a4"], w["a5"]])
        self.assertEqual(r["pos"], 1)
        pos_addr = r["ring"] - 4   # c3w_ring_pos is the word before the ring in this test's layout
        allowed = set(range(r["sp"] - 16, r["sp"])) | set(range(r["ring"], r["ring"] + 32)) | \
            set(range(pos_addr, pos_addr + 4))
        self.assertEqual([a for a in r["changed"] if a not in allowed], [])


    def test_negative_control_detects_a_clobber(self):
        # The same harness on a trampoline that forgets to restore t1 must see t1 changed.
        text = wrap_trace.args_trampoline("f", 3, ".text.c3w.3", 2048)
        broken = text.replace("    lw t1, 8(sp)\n", "", 1)
        self.assertNotEqual(broken, text)
        r = self.run_trampoline(broken)
        self.assertNotEqual(r["got"]["t1"], r["want"]["t1"])


class DefaultUnchanged(unittest.TestCase):
    def test_default_trampoline_text(self):
        self.assertEqual(wrap_trace.trampoline("g", 1, ".text.c3w.1"),
                         wrap_trace.TRAMPOLINE.format(name="g", index=1, text_section=".text.c3w.1"))


if __name__ == "__main__":
    unittest.main()
