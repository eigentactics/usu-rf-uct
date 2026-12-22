# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave49's allocating init stub models (wave49_callbacks.INIT_MODELS) agree with the pinned bodies.

TOUCH_Init_glob, KISS_Init_Glob_Trans, KISS_Init_Glob_Diret and KISS_Init_guide_glob are stubs in
their callers' per-body grades; retail and C call the same stub, so a wrong model would hide behind
identical runs. For each, this links the pinned body alone (its OS adapter table, with no log slot,
and its tail callee at fixed addresses), runs it in Unicorn with _wifi_calloc succeeding and failing
and with the global already set, and checks the model against it: the allocation size, the global's
final value, the block's bytes over the allocated size and whether an allocation happens at all (on a
failed allocation, only the stub's own global and count). A control checks the comparison catches a
TOUCH_Init_glob model with the wrong initial byte.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"

CHECK = r"""
import sys, types
sys.path.insert(0, sys.argv[1])
import elftools.elf.elffile as E
import unicorn as uc
from unicorn import riscv_const as rv
import wave49_callbacks as w

OSI_P, OSI_TBL, CALLOC, RESTART, DONE, HEAP, STACK = 0x50000, 0x51000, 0x52000, 0x60000, 0x70000, 0x80000, 0x90000

FUNC, GLOB = sys.argv[3], sys.argv[4]
SIZE = w.INIT_MODELS[FUNC][1]()[0]

with open(sys.argv[2], "rb") as f:
    elf = E.ELFFile(f)
    syms = {s.name: s["st_value"] for s in elf.get_section_by_name(".symtab").iter_symbols() if s.name}
    segs = [(s["p_vaddr"], s.data(), s["p_memsz"]) for s in elf.iter_segments() if s["p_type"] == "PT_LOAD"]


def retail(calloc_ok, preset):
    cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
    for base, size in ((0xf000, 0x11000), (0x40000, 0x10000), (OSI_P, 0x3000), (RESTART, 0x1000),
                       (DONE, 0x1000), (HEAP, 0x1000), (STACK - 0x1000, 0x1000)):
        cpu.mem_map(base, size)
    for vaddr, data, memsz in segs:
        cpu.mem_write(vaddr, data + bytes(memsz - len(data)))
    cpu.mem_write(OSI_P, OSI_TBL.to_bytes(4, "little"))
    cpu.mem_write(OSI_TBL + 368, CALLOC.to_bytes(4, "little"))
    glob = syms[GLOB]
    cpu.mem_write(glob, (preset or 0).to_bytes(4, "little"))
    cpu.mem_write(HEAP, b"\xa5" * 0x400)          # calloc zeroes what it hands out
    calls = []

    def stub(c, addr, size, _):
        a0, a1 = c.reg_read(rv.UC_RISCV_REG_A0), c.reg_read(rv.UC_RISCV_REG_A1)
        if addr == CALLOC:
            calls.append(("calloc", a0, a1))
            if calloc_ok:
                c.mem_write(HEAP, bytes(a0 * a1))
            c.reg_write(rv.UC_RISCV_REG_A0, HEAP if calloc_ok else 0)
        else:
            calls.append(("restart", a0))

    for at in (CALLOC, RESTART):
        cpu.mem_write(at, bytes.fromhex("8280"))   # each stub returns through ra after its hook

    cpu.hook_add(uc.UC_HOOK_CODE, stub, begin=CALLOC, end=CALLOC)
    cpu.hook_add(uc.UC_HOOK_CODE, stub, begin=RESTART, end=RESTART)
    cpu.reg_write(rv.UC_RISCV_REG_SP, STACK - 16)
    cpu.reg_write(rv.UC_RISCV_REG_RA, DONE)
    cpu.emu_start(syms[FUNC], DONE, count=1000)
    ptr = int.from_bytes(cpu.mem_read(glob, 4), "little")
    block = bytes(cpu.mem_read(ptr, SIZE)) if ptr == HEAP else None
    return calls, ptr, block


def model(calloc_ok, preset, init=None):
    arena = 0x400000
    cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
    cpu.mem_map(arena, 0x4000)
    cpu.mem_write(arena, b"\xa5" * 0x4000)
    slot = arena + w.LAYOUT[w.INIT_MODELS[FUNC][0]][1]
    cpu.mem_write(slot, (preset or 0).to_bytes(4, "little"))
    cpu.mem_write(w.RET_MAP["osi_slot_368"], (1).to_bytes(4, "little"))
    m = types.SimpleNamespace(_w49_alloc_n=0, _w49_alloc_fail=0 if calloc_ok else 1, _w49_bump=0)
    saved = w.TOUCH_GLOB_INIT
    if init is not None:
        w.TOUCH_GLOB_INIT = init
    try:
        w._init_glob(m, cpu, arena, FUNC)
    finally:
        w.TOUCH_GLOB_INIT = saved
    ptr = int.from_bytes(cpu.mem_read(slot, 4), "little")
    block = bytes(cpu.mem_read(ptr, SIZE)) if ptr and not preset else None
    return m._w49_alloc_n, ptr, block


def agree(calloc_ok, preset, init=None):
    calls, rptr, rblock = retail(calloc_ok, preset)
    allocs, mptr, mblock = model(calloc_ok, preset, init)
    rallocs = [c for c in calls if c[0] == "calloc"]
    assert len(rallocs) == allocs, (calloc_ok, preset, calls, allocs)
    if rallocs:
        assert rallocs[0][1:] == (SIZE, 1), rallocs
    if preset:
        assert rptr == preset and mptr == preset, (rptr, mptr)
        return
    assert (rptr != 0) == (mptr != 0) == calloc_ok, (rptr, mptr)
    if not calloc_ok:
        return
    assert rblock == mblock, [i for i in range(SIZE) if rblock[i] != mblock[i]]


for ok, preset in ((True, 0), (False, 0), (True, 0x3fc81234), (False, 0x3fc81234)):
    agree(ok, preset)
if FUNC == "TOUCH_Init_glob":
    try:
        agree(True, 0, init=((118, 0xfe),))
    except AssertionError:
        pass
    else:
        raise SystemExit("control: a model with the wrong initial byte was not caught")
print("ok", FUNC)
"""


@unittest.skipUnless(shutil.which("uv") and shutil.which("riscv32-esp-elf-ld") and os.environ.get("IDF_PATH"),
                     "needs uv, ESP-IDF and its toolchain")
class TouchInitGlobModel(unittest.TestCase):
    BODIES = (("sc_esptouch.o", "TOUCH_Init_glob", "pTouchGlob"),
              ("sc_airkiss.o", "KISS_Init_Glob_Trans", "pAkTrans"),
              ("sc_airkiss.o", "KISS_Init_Glob_Diret", "pAkDiret"),
              ("sc_airkiss.o", "KISS_Init_guide_glob", "pAKGuideGlob"))

    def test_model_matches_retail(self):
        archive = Path(os.environ["IDF_PATH"]) / "components/esp_wifi/lib/esp32c3/libsmartconfig.a"
        for member, func, glob in self.BODIES:
            with self.subTest(func=func), tempfile.TemporaryDirectory() as d:
                subprocess.run(["riscv32-esp-elf-ar", "x", str(archive), member], cwd=d, check=True)
                elf = Path(d) / "init.elf"
                subprocess.run(["riscv32-esp-elf-ld", "-nostdlib", "--gc-sections", "-e", func,
                                "-Ttext=0x10000", "-Tdata=0x40000", "-Tbss=0x48000",
                                "--defsym=g_osi_funcs_p=0x50000", "--defsym=sc_smartconfig_restart=0x60000",
                                "--defsym=SC_TAG=0x40ff0",
                                "-o", str(elf), str(Path(d) / member)], check=True, capture_output=True)
                p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with",
                                    "unicorn==2.1.4", "python", "-B", "-c", CHECK, str(RV), str(elf), func, glob],
                                   capture_output=True, text=True, cwd=ROOT)
                self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr[-2000:])
                self.assertIn("ok", p.stdout)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
