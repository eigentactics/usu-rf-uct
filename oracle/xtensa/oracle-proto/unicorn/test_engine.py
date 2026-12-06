#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The Unicorn engine's API and the adapter's hook handling.

  * the library: Xtensa and RISC-V (the C3 harness's architecture) in one libunicorn, built from
    the pinned commit;
  * the model registers: their reset values are the measured ESP32-S3, bad values are refused,
    and they are part of a saved context;
  * several instances alive at once, run in turn, do not disturb each other;
  * a read hook that supplies a value does not change memory (xtemu's hook semantics);
  * a code hook that changes WindowStart without moving the PC: the next instruction must see
    the new window (the engine translates a block for the window it started in);
  * older frames spilled from a hook before each instruction of a body in turn, as the S3
    harness's preemption sweep does: every run equal to xtemu's;
  * a code hook is called once per executed instruction, whatever exceptions the instruction
    takes into guest handlers on the way;
  * bytes written into code after it has run are what runs next;
  * more unaligned accesses than the engine's log holds are all logged, in order;
  * a helper result in an FP register is not a value through the register API either.
"""
import hashlib, os
from uxt import *
from uxt_test import *
from unicorn.riscv_const import UC_RISCV_REG_A0


def library():
    stamp = (BUILD / "UNICORN_COMMIT").read_text().strip() if (BUILD / "UNICORN_COMMIT").exists() else "unstamped"
    check(uc_arch_supported(UC_ARCH_XTENSA) and uc_arch_supported(UC_ARCH_RISCV),
          f"libunicorn {'.'.join(map(str, uc_version()[:2]))} at {stamp[:12]}{'' if stamp == PIN else ' (NOT the pinned ' + PIN[:12] + ')'}: "
          f"Xtensa and RISC-V in one library")
    rv = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    rv.mem_map(0x10000, 0x1000)
    rv.mem_write(0x10000, bytes.fromhex("1305a002" "13051500"))     # addi a0, zero, 42 ; addi a0, a0, 1
    rv.emu_start(0x10000, 0x10008)
    check(rv.reg_read(UC_RISCV_REG_A0) == 43, "RV32 runs in the same library")


def model_registers():
    uc = Uc(UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN)
    reset = {UC_XTENSA_REG_MODEL: 0, UC_XTENSA_REG_UNALIGNED: UC_XTENSA_UNALIGNED_REGION, UC_XTENSA_REG_DRAM_LO: xtemu.DRAM_LO,
             UC_XTENSA_REG_DRAM_HI: xtemu.DRAM_HI, UC_XTENSA_REG_IRAM_LO: xtemu.IRAM_LO, UC_XTENSA_REG_IRAM_HI: xtemu.IRAM_HI,
             UC_XTENSA_REG_GUEST_EXC: 0, UC_XTENSA_REG_FAULT: 0, UC_XTENSA_REG_FR_HELPER: 0, UC_XTENSA_REG_UNALIGNED_COUNT: 0}
    got = {reg: uc.reg_read(reg) for reg in reset}
    check(got == reset, "reset state of the model registers: every deviation off, unaligned access by region, the ESP32-S3 "
                        "internal DRAM and IRAM ranges (equal to xtemu's), no general exception delivered to the guest")
    refused = 0
    for reg, value in ((UC_XTENSA_REG_MODEL, 0x4000), (UC_XTENSA_REG_UNALIGNED, 3), (UC_XTENSA_REG_UNALIGNED, 0x200),
                       (UC_XTENSA_REG_FR_HELPER, 1), (UC_XTENSA_REG_UNALIGNED_LOG0, 1)):
        try:
            uc.reg_write(reg, value)
        except UcError:
            refused += 1
    check(refused == 5 and {reg: uc.reg_read(reg) for reg in reset} == reset,
          "undefined model bits, an undefined policy and writes to read-only registers are refused and change nothing")
    uc.reg_write(UC_XTENSA_REG_MODEL, UC_XTENSA_MODEL_NAN_FIRST)
    uc.reg_write(UC_XTENSA_REG_UNALIGNED, UC_XTENSA_UNALIGNED_MASK)
    uc.reg_write(UC_XTENSA_REG_FCR, 0xFFFFFFFF)
    saved = uc.context_save()
    uc.reg_write(UC_XTENSA_REG_MODEL, 0)
    uc.reg_write(UC_XTENSA_REG_UNALIGNED, UC_XTENSA_UNALIGNED_FAULT)
    uc.reg_write(UC_XTENSA_REG_FCR, 1)
    uc.context_restore(saved)
    check((uc.reg_read(UC_XTENSA_REG_MODEL), uc.reg_read(UC_XTENSA_REG_UNALIGNED), uc.reg_read(UC_XTENSA_REG_FCR)) ==
          (UC_XTENSA_MODEL_NAN_FIRST, UC_XTENSA_UNALIGNED_MASK, 0xFFFFFFFF),
          "the model registers and FCR (all 32 bits read back) are saved and restored with the context")
    uc.reg_write(UC_XTENSA_REG_MODEL, UC_XTENSA_MODEL_FCR_FSR_QEMU5)
    check(uc.reg_read(UC_XTENSA_REG_FCR) == 0xFFFFF07F, "switching to QEMU 5.0.1's FCR fields drops the bits that model lacks")


def instances(elf):
    """Three machines created together and run in turn, in an interleaved order, on the torture file."""
    import subprocess
    torture = xtelf.Elf(HERE.parent / "torture/torture_O2.elf")
    seeds = (1, 0xC0FFEE, 0x9E3779B9)
    xts = []
    for seed in seeds:
        xt = ucxt.UcXt(trace_all=False)
        xt.mem_map(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)
        xt.mem_map(rt.OUT, 0x1000)
        torture.load(xt)
        xts.append(xt)
    ok = True
    for order in ((0, 1, 2), (2, 0, 1), (1, 2, 0)):
        for index in order:
            xt, seed = xts[index], seeds[index]
            rt.call(xt, torture.symbols["torture"][0], [seed, rt.OUT])
            got = [xt.mem_read(rt.OUT + 4 * i, 4)[::-1].hex() for i in range(7)]
            want = subprocess.check_output([str(HERE.parent / "torture/torture_host"), str(seed)], text=True).split()
            ok &= got == want
    check(ok, "three instances alive together, each run three times in interleaved order: 9 of 9 digest sets equal the host's")


def read_hook(elf):
    seen = {}
    for engine in ENGINES:
        for trace_all in ((True,) if engine == "xtemu" else (True, False)):
            xt = machine(engine, elf, **({} if engine == "xtemu" else {"trace_all": trace_all}))
            xt.mem_map(0x60008000, 0x1000)
            xt.mem_write(0x60008010, (0xAABBCCDD).to_bytes(4, "little"))
            log = []
            xt.hook_mem(0x60008000, 0x60008FFF, read=lambda x, a, s: log.append((a, s)) or 0x12345678 & ((1 << 8 * s) - 1))
            first = outcome(xt, elf, "p_l32i", [0x60008010])
            second = outcome(xt, elf, "p_l16ui", [0x60008012])
            seen[engine, trace_all] = (first, second, xt.mem_read(0x60008010, 4).hex(), tuple(log))
    values = set(seen.values())
    check(len(values) == 1 and seen["xtemu", True] == (("value", 0x12345678), ("value", 0x5678), "ddccbbaa", ((0x60008010, 4), (0x60008012, 2))),
          f"a read hook that returns a value: the load gets it, memory keeps its bytes, on xtemu and on Unicorn (both hook modes): {seen['unicorn', True]}")


def window_resync(elf):
    """At resync_at the hook makes the windows above the current frame live (as if older frames wrapped
    round to them).  `mov a5, a3` must then take a window overflow and store a4..a7 below the pointer in a9."""
    scratch = rt.STACK_HI - 0x4000
    def hook(xt, pc):
        wb = xt.wb
        for n in range(4, 8):
            xt.reg(n, 0x0A0A0000 + n)
        xt.reg(9, scratch)
        xt.ws = xt.ws | 1 << ((wb + 1) & 15) | 1 << ((wb + 2) & 15)
    seen = {}
    for name, engine, stale, ranged in (("xtemu", "xtemu", False, False), ("unicorn", "unicorn", False, False),
                                        ("unicorn, range hook", "unicorn", False, True), ("unicorn, stale block", "unicorn", True, False)):
        xt = machine(engine, elf)
        if stale:
            xt.deviations = UC_XTENSA_MODEL_STALE_BLOCK
        at = elf.symbols["resync_at"][0]
        if ranged:                           # the same write from a hook over the whole body
            xt.hook_code(elf.symbols["resync"][0], lambda x, pc: hook(x, pc) if pc == at else None, end=at + 16)
        else:
            xt.hook_code(at, hook)
        result = outcome(xt, elf, "resync", [0, 0x77])
        seen[name] = (result, xt.mem_read(scratch - 16, 16).hex(), xt.spills, xt.icount)
    want = b"".join((0x0A0A0000 + n).to_bytes(4, "little") for n in range(4, 8)).hex()
    check(seen["xtemu"] == seen["unicorn"] == seen["unicorn, range hook"] and seen["unicorn"][1] == want and seen["unicorn"][2] == 1,
          f"a hook changes WindowStart and leaves the PC alone: the next instruction takes the window overflow on both engines "
          f"(spills {seen['unicorn'][2]}, instruction count {seen['unicorn'][3]}, the four registers on the stack), "
          f"from an address hook and from a range hook")
    check(seen["unicorn, stale block"] != seen["xtemu"] and seen["unicorn, stale block"][2] == 0,
          "negative control (UC_XTENSA_MODEL_STALE_BLOCK, the engine before hardening): the block translated for the old "
          f"window runs on and the overflow is missed (spills {seen['unicorn, stale block'][2]})")


def preemption_sweep(elf):
    """Before instruction k of a deep windowed body (alloca_a8: a call12 chain 16 deep, movsp, every
    underflow size), spill every older frame from a range hook, for each k: what the S3 harness's
    forced pass does to find code that depends on registers surviving an interrupt."""
    lo = min(elf.symbols[name][0] for name in ("sweep16", "alloca_b", "alloca_a8"))
    hi = max(elf.symbols[name][0] + 0x60 for name in ("sweep16", "alloca_b", "alloca_a8"))
    def run(engine, point):
        xt = machine(engine, elf)
        state = {"step": 0, "forced": 0}
        def on_text(x, pc):
            if state["step"] == point:
                state["forced"] = ucxt.spill_older(x)
            state["step"] += 1
        xt.hook_code(lo, on_text, end=hi)
        result = outcome(xt, elf, "alloca_a8", [DATA], count=2_000_000)
        words = xt.mem_read(DATA, 20).hex()
        stack = hashlib.sha256(xt.mem_read(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)).hexdigest()[:16]
        return result, words, stack, xt.spills, xt.fills, xt.icount, state["forced"], state["step"]
    steps = run("xtemu", None)[-1]
    same = forced = 0
    for point in range(steps):
        x, u = run("xtemu", point), run("unicorn", point)
        same += x == u and x[0][0] == "value"
        forced += u[6]
        if x != u:
            print(f"      preempted before instruction {point}: xtemu {x} unicorn {u}")
    check(same == steps and forced > steps,
          f"older frames spilled from a range hook before each of {steps} instructions in turn ({forced} frames forced out in all): "
          f"{same} of {steps} runs identical on both engines (result, record, stack bytes, spills, fills, instruction count)")


def hook_once(elf):
    """The torture file through per-instruction hooks: the count must be xtemu's.  It executes 179 window
    overflows and 179 underflows; each of those instructions is restarted after its handler."""
    torture = xtelf.Elf(HERE.parent / "torture/torture_O2.elf")
    counts = {}
    for name, engine, deviation in (("xtemu", "xtemu", 0), ("unicorn", "unicorn", 0), ("replay", "unicorn", UC_XTENSA_MODEL_HOOK_REPLAY)):
        xt = xtemu.Xt() if engine == "xtemu" else ucxt.UcXt()
        if deviation:
            xt.deviations = deviation
        xt.mem_map(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)
        xt.mem_map(rt.OUT, 0x1000)
        torture.load(xt)
        ranged = [0]
        xt.hook_code(0x40380000, lambda x, pc: ranged.__setitem__(0, ranged[0] + 1), end=0x4038FFFF)
        rt.call(xt, torture.symbols["torture"][0], [1, rt.OUT])
        counts[name] = (xt.icount, ranged[0], xt.spills, xt.fills)
    x, u, r = counts["xtemu"], counts["unicorn"], counts["replay"]
    check(x == u, f"one hook call per executed instruction: {u[0]} instructions, {u[1]} range-hook calls, {u[2]} overflows and "
                  f"{u[3]} underflows, all equal to xtemu's")
    check(r[0] == x[0] + x[2] + x[3] and r[1] == r[0],
          f"negative control (UC_XTENSA_MODEL_HOOK_REPLAY, the engine before hardening): {r[0]} hook calls, "
          f"{r[0] - x[0]} more, one per overflow and underflow")


def code_patch(elf):
    """Run, patch an instruction with mem_write, run again: the new bytes must execute.  This is how the
    S3 harness applies retail byte mutations, on a machine that has already run the body."""
    seen = {}
    for name, engine, stale in (("xtemu", "xtemu", False), ("unicorn", "unicorn", False), ("unicorn, fast", "unicorn", False),
                                ("unicorn, stale code", "unicorn", True)):
        xt = machine(engine, elf, **({"trace_all": False} if name == "unicorn, fast" else {}))
        at = elf.symbols["resync_at"][0] + 3                     # movi a2, 7  (22 a0 07)
        original = xt.mem_read(at, 3)
        runs = [outcome(xt, elf, "resync", [0, 0])]
        before = os.environ.get("UXT_STALE_CODE")              # negative_controls.py may have set it for the whole run
        if stale:
            os.environ["UXT_STALE_CODE"] = "1"
        try:
            xt.mem_write(at, bytes([0x22, 0xA0, 0x09]))          # movi a2, 9
            runs.append(outcome(xt, elf, "resync", [0, 0]))
            xt.mem_write(at, original)                            # and back
            runs.append(outcome(xt, elf, "resync", [0, 0]))
        finally:
            if before is None:
                os.environ.pop("UXT_STALE_CODE", None)
            else:
                os.environ["UXT_STALE_CODE"] = before
        seen[name] = (original.hex(), runs)
    want = ("22a007", [("value", 7), ("value", 9), ("value", 7)])
    check(seen["xtemu"] == seen["unicorn"] == seen["unicorn, fast"] == want,
          f"an instruction patched after a first run: the second run executes the new bytes and the third the restored ones, "
          f"on xtemu and on Unicorn in both hook modes: {seen['unicorn'][1]}")
    check(seen["unicorn, stale code"][1] == [("value", 7)] * 3,
          "negative control (UXT_STALE_CODE=1, stock Unicorn): the old translation keeps running after the bytes changed: "
          f"{seen['unicorn, stale code'][1]}")


def late_hooks(elf):
    """A hook added after the code has run must fire (xtemu's hooks are looked up at run time)."""
    seen = {}
    for engine in ENGINES:
        for trace_all in ((True,) if engine == "xtemu" else (True, False)):
            xt = machine(engine, elf, **({} if engine == "xtemu" else {"trace_all": trace_all}))
            xt.mem_map(0x60008000, 0x1000)
            first = outcome(xt, elf, "resync", [0, 0]), outcome(xt, elf, "p_l32i", [0x60008010])
            hits = []
            xt.hook_code(elf.symbols["resync_at"][0], lambda x, pc: hits.append(pc))
            xt.hook_mem(0x60008000, 0x60008FFF, read=lambda x, a, s: hits.append(a) or 0x55)
            second = outcome(xt, elf, "resync", [0, 0]), outcome(xt, elf, "p_l32i", [0x60008010])
            seen[engine, trace_all] = (first, second, len(hits))
    check(len(set(seen.values())) == 1 and seen["unicorn", True][2] == 2 and seen["unicorn", True][1][1] == ("value", 0x55),
          f"a code hook and a read hook added after a first run both fire on the second, on both engines: {seen['unicorn', False]}")


def unaligned_log(elf):
    seen = {}
    for engine in ENGINES:
        for trace_all in ((True,) if engine == "xtemu" else (True, False)):
            xt = machine(engine, elf, **({} if engine == "xtemu" else {"trace_all": trace_all}))
            xt.unaligned = "silicon"
            xt.mem_write(DATA, bytes(i * 7 & 255 for i in range(0x1000)))
            result = outcome(xt, elf, "p_sum", [DATA + 1, 200])
            log = tuple(xt.unaligned_log)
            seen[engine, trace_all] = (result, hashlib.sha256(repr(log).encode()).hexdigest()[:16], len(log), xt.icount if trace_all else None)
    x, u, fast = seen["xtemu", True], seen["unicorn", True], seen["unicorn", False]
    check(x == u and fast[:3] == x[:3] and x[2] == 200,
          f"200 unaligned loads in DRAM (the engine's log holds {UC_XTENSA_UNALIGNED_LOG_SIZE}): all logged in order with pc, address "
          f"and size, the sum and the instruction count ({u[3]}) equal to xtemu's; the same log without per-instruction hooks")


def helper_register(elf):
    uc = Uc(UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN)
    uc.mem_map(0x40380000, 0x1000)
    code = assemble("wfr f0, a2\n div0.s f1, f0\n mov.s f2, f1\n neg.s f3, f2\n const.s f4, 1\n")
    uc.mem_write(0x40380000, code)
    uc.reg_write(UC_XTENSA_REG_CPENABLE, 0xFF)
    uc.reg_write(UC_XTENSA_REG_A0 + 2, 0x40000000)
    uc.emu_start(0x40380000, 0x40380000 + len(code))
    mask = uc.reg_read(UC_XTENSA_REG_FR_HELPER)
    saved = uc.context_save()
    uc.reg_write(UC_XTENSA_REG_F0 + 1, 0x3F800000)                  # an ordinary value replaces the helper result
    after_write = uc.reg_read(UC_XTENSA_REG_FR_HELPER)
    uc.context_restore(saved)
    check(mask == 0b1110 and after_write == 0b1100 and uc.reg_read(UC_XTENSA_REG_FR_HELPER) == 0b1110
          and uc.reg_read(UC_XTENSA_REG_F0 + 4) == 0x3F800000,
          "div0.s marks its register, mov.s and neg.s carry the mark, const.s gives a value; writing the register "
          "through the API clears the mark, and the marks are part of a saved context")


def state_reset(elf):
    """What a harness sets between runs must be settable the same way on both engines, FP state included."""
    seen = {}
    for engine in ENGINES:
        xt = machine(engine, elf)
        first = outcome(xt, elf, "f_helper", [0x40000000])           # leaves a helper result in f1 and a value in f0
        marked = xt.fr[1] is None or not isinstance(xt.fr[1], int)
        for name in ("br", "fcr", "fsr", "scompare1", "threadptr", "lbeg", "lend"):
            setattr(xt, name, 0xFFFF)
        values = {name: getattr(xt, name) for name in ("br", "fcr", "fsr", "scompare1", "threadptr", "lbeg", "lend")}
        for name in values:
            setattr(xt, name, 0)
        xt.fr = [0x3F800000 + i for i in range(16)]
        xt.fr[5] = 0x40490FDB
        second = outcome(xt, elf, "p_ssi", [DATA, 7])               # an FP instruction that uses f1 runs again
        seen[engine] = (first[0], marked, values, [xt.fr[i] for i in range(16)][:6], second,
                        [getattr(xt, name) for name in values])
    x, u = seen["xtemu"], seen["unicorn"]
    check(x == u and x[1] and x[3][5] == 0x40490FDB and x[5] == [0] * 7,
          f"br, fcr, fsr, scompare1, threadptr, lbeg, lend and the sixteen FP registers set and reset through the same "
          f"attributes on both engines; a helper result in an FP register is replaced by the reset: {u[3]}")


def assemble(text):
    import subprocess
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    (build / "snippet.S").write_text("    .text\n    .begin no-transform\n" + text + "    .end no-transform\n")
    subprocess.run([tool("gcc"), "-c", "-o", str(build / "snippet.o"), str(build / "snippet.S")], check=True)
    subprocess.run([tool("objcopy"), "-O", "binary", "-j", ".text", str(build / "snippet.o"), str(build / "snippet.bin")], check=True)
    return (build / "snippet.bin").read_bytes()


def main():
    elf = probes()
    library()
    model_registers()
    instances(elf)
    read_hook(elf)
    window_resync(elf)
    preemption_sweep(elf)
    hook_once(elf)
    code_patch(elf)
    late_hooks(elf)
    state_reset(elf)
    unaligned_log(elf)
    helper_register(elf)
    finish()


if __name__ == "__main__":
    main()
