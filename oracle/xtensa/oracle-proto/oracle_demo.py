#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Function-level differential oracle for ESP32-S3 (Xtensa) bodies: PROTOTYPE on three retail
libphy.a bodies.  Mirrors what oracle/rv32/verify.py observes on RV32:

  return register, arena bytes, ordered callee calls with their arguments (and the bytes behind
  pointer arguments, and an arena hash at each call), every MMIO store as (call ordinal, address,
  size, value), every MMIO load as (address, size, value), the caller's window (the windowed-ABI
  form of "preserved registers"), an instruction bound, both edges of each retail conditional
  branch, a retail opcode mutation the cases must catch, and wrong-C mutants that must fail.

Usage: oracle_demo.py            (builds under demo/build, prints one line per check)
"""
import glob, hashlib, os, re, struct, subprocess, sys, time
from pathlib import Path
import xtemu, xtelf

HERE = Path(__file__).resolve().parent
TOOLS = Path(sorted(glob.glob(os.path.expanduser("~/.espressif/tools/xtensa-esp-elf/*/xtensa-esp-elf/bin")))[-1])
LIBPHY = Path.home() / "esp/esp-idf/components/esp_phy/lib/esp32s3/libphy.a"
PFX = "xtensa-esp32s3-elf-"
CODE, RODATA = 0x40380000, 0x3FC90000
ARENA, ARENA_BYTES = 0x3FCA0000, 0x10000
PHY_PARAM, PHYFUNS_PTR, PHYFUNS_TABLE = ARENA + 0x2000, ARENA + 0x2400, ARENA + 0x2800
STUBS, SLOTS = 0x40390000, 0x403A0000        # 16 bytes per external function / per g_phyFuns slot
STACK_LO, STACK_HI, SP0, STOP = 0x3FCE0000, 0x3FD00000, 0x3FD00000 - 0x100, 0x403FFFF0
MMIO_LO, MMIO_HI = 0x60000000, 0x600D0FFF
# Window passes.  "clean": the body's caller is the only live frame.  "deep": seven older call8
# frames are live (windows 0, 2, .., 12; the body enters at 14), so the body's own calls overflow
# into them through the same stores _WindowOverflow8 makes.  "forced": the deep chain, and at every
# callee all older frames are spilled and their registers poisoned, as a context switch does; the
# body's retw then underflows.  A body that keeps data in the 16 bytes below its stack pointer, or
# writes into its caller's save areas, fails "forced" (values change, or the caller comes back wrong).
MODES = ("clean", "deep", "forced")
CHAIN, FRAME = 7, 64                          # older frames in the deep chain, bytes per frame
SPD = STACK_HI - 0x200                        # stack pointer of the body's caller in deep/forced
DATA = {"phy_param": PHY_PARAM, "g_phyFuns": PHYFUNS_PTR}
# callee argument kinds: i = integer register, s = C string, pN = N bytes behind the pointer
SPEC = {"phy_printf": "s", "ets_delay_us": "i", "phyfun_slot_0x1c0": "i", "phyfun_slot_0x1cc": "p8"}


def run(*argv, **kwargs):
    return subprocess.run([str(a) for a in argv], check=True, capture_output=True, text=True, **kwargs)


def tool(name):
    return TOOLS / (PFX + name)


def build(directory, member, target, candidate):
    """Link the pinned retail member and the candidate C against the same stub and data addresses."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "retail.o").write_bytes(subprocess.check_output([tool("ar"), "p", LIBPHY, member]))
    names = set()
    for line in run(tool("nm"), directory / "retail.o").stdout.splitlines():
        parts = line.split()
        if parts[-2] in "UTtWw":
            names.add(parts[-1])
    functions = sorted(names - set(DATA))
    sections = ["SECTIONS {", f" . = {CODE:#x}; .text : {{ *(.literal .literal.* .iram1.literal .iram1 .iram1.* .text .text.*) }}",
                f" . = {RODATA:#x}; .rodata : {{ *(.rodata .rodata.*) }} .data : {{ *(.data .data.*) }} .bss : {{ *(.bss .bss.* COMMON) }}",
                " /DISCARD/ : { *(.xt.prop*) *(.xt.lit*) *(.xtensa.info) *(.comment) *(.debug*) }", "}"]
    cc = [tool("gcc"), "-Os", "-mlongcalls", "-ffreestanding", "-fno-common", "-ffunction-sections", "-c"]
    run(*cc, candidate, "-o", directory / "candidate.o")
    for image in ("retail", "candidate"):
        # an external is bound to its stub or arena address only in the image that does not define it
        defined = {line.split()[-1] for line in run(tool("nm"), "--defined-only", directory / f"{image}.o").stdout.splitlines()}
        script = sections + [f"{name} = {STUBS + 16 * i:#x};" for i, name in enumerate(functions) if name not in defined]
        script += [f"{name} = {address:#x};" for name, address in DATA.items() if name not in defined]
        (directory / f"{image}.ld").write_text("\n".join(script) + "\n")
        run(tool("ld"), "--no-relax", "--gc-sections", "-e", target, "--require-defined", target, "-T", f"{image}.ld",
            f"{image}.o", "-o", f"{image}.elf", cwd=directory)
    return functions


class Machine:
    def __init__(self, path, target, functions, track=False, mutate=None):
        self.elf = elf = xtelf.Elf(path)
        self.xt = xt = xtemu.Xt()
        xt.unaligned = "silicon"                  # grading policy (integrator, 2026-12-03): region-aware
        for base, size in ((ARENA, ARENA_BYTES), (STACK_LO, STACK_HI - STACK_LO), (STUBS, 0x1000), (SLOTS, 0x2000),
                           (MMIO_LO, 0xD1000)):
            xt.mem_map(base, size)
        elf.load(xt)
        self.entry, self.size, _ = elf.symbols[target]
        for name in functions:                      # every other function is a recorded stub
            if name != target and name in elf.symbols:
                xt.hook_code(elf.symbols[name][0], lambda x, pc, name=name: self.stub(name, pc))
        for index in range(0x200):
            xt.hook_code(SLOTS + 16 * index, lambda x, pc, name=f"phyfun_slot_{4 * index:#x}": self.stub(name, pc))
        xt.hook_mem(MMIO_LO, MMIO_HI, read=self.mmio_load, write=self.mmio_store)
        self.edges, self.pending, self.mode, self.forced = {}, None, "clean", 0
        if track:
            dump = run(tool("objdump"), "-d", "--disassemble=" + target, path).stdout
            lo, hi = self.entry, self.entry + self.size - 1
            for pc, name in re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(b[a-z.]+)\s", dump, re.M):
                if lo <= int(pc, 16) <= hi and name != "break":
                    self.edges[int(pc, 16)] = set()
            xt.hook_code(lo, self.observe_branch, end=hi)
        if mutate:
            offset, original, replacement = mutate
            if xt.mem_read(self.entry + offset, len(original)) != original:
                raise ValueError("negative-control opcode differs from the pinned image")
            xt.mem_write(self.entry + offset, replacement)

    def observe_branch(self, xt, pc):
        if self.pending is not None:
            self.edges[self.pending].add(pc)
        self.pending = pc if pc in self.edges else None

    def cstring(self, address):
        out = bytearray()
        while len(out) < 96:
            byte = self.xt.load(address + len(out), 1, hooked=False)
            if not byte:
                break
            out.append(byte)
        return out.decode(errors="replace")

    def force_spill(self):
        """At a callee: spill every older live frame, oldest first, and poison its a0..a7."""
        xt = self.xt
        for i in range(CHAIN):
            window = 2 * i
            if xt.ws >> window & 1:
                xt._spill(window)
                for n in range(8):
                    xt.ar[(4 * window + n) & 63] = (0xF00D0000 + 0x100 * window + n) & xtemu.M32
                self.forced += 1

    def stub(self, name, pc):
        xt = self.xt
        if self.mode == "forced":
            self.force_spill()
        record = [name]
        for index, kind in enumerate(re.findall(r"i|s|p\d+", SPEC.get(name, ""))):
            value = xt.reg(10 + index)
            if kind == "s":
                record.append(self.cstring(value))
            elif kind[0] == "p":
                where = "SP" if STACK_LO <= value < STACK_HI else hex(value - ARENA) if ARENA <= value < ARENA + ARENA_BYTES else hex(value)
                record.append((where, xt.mem_read(value, int(kind[1:])).hex()))
            else:
                record.append(value)
        record.append(hashlib.sha256(xt.mem_read(ARENA, ARENA_BYTES)).hexdigest()[:16])
        self.calls.append(tuple(record))
        serial = len(self.calls)
        xt.reg(10, self.returns.get(name, (0x51EED000 ^ serial * 0x9E3779B1 ^ self.index) & xtemu.M32))
        for register in (9, 11, 12, 13, 14, 15):          # what a real callee leaves behind is garbage
            xt.reg(register, (0xDEAD0000 + register * 0x1111 + serial) & xtemu.M32)
        back = xt.reg(8)
        if back >> 30 != 2:
            raise xtemu.XtFault(f"{name} was not reached by call8/callx8 (a8={back:#x})")
        xt.reg(8, 0xBAD00000 + serial)
        xt.pc = (pc & 0xC0000000) | (back & 0x3FFFFFFF)

    def mmio_load(self, xt, address, size):
        sequence = self.reads.get(address)
        count = self.read_count[address] = self.read_count.get(address, 0) + 1
        if sequence:
            value = sequence[min(count, len(sequence)) - 1]
            xt.store(address, 4, value, hooked=False)        # the model's word is what the register holds now
        value = xt.load(address, size, hooked=False)
        self.loads.append((len(self.calls), address, size, value))
        return value

    def mmio_store(self, xt, address, size, value):
        self.stores.append((len(self.calls), address, size, value))

    def run(self, case, index):
        xt = self.xt
        self.forced = 0
        xt.unaligned_log = []
        self.index, self.calls, self.loads, self.stores, self.read_count = index, [], [], [], {}
        self.reads, self.returns = case.get("reads", {}), case.get("returns", {})
        seed = case.get("seed", index)
        fill = bytearray()
        state = (seed * 0x9E3779B1 + 0x7F4A7C15) & xtemu.M32
        for _ in range(ARENA_BYTES // 4):
            state = (state * 1664525 + 1013904223) & xtemu.M32
            fill += state.to_bytes(4, "little")
        xt.mem_write(ARENA, bytes(fill))
        xt.mem_write(PHYFUNS_PTR, PHYFUNS_TABLE.to_bytes(4, "little"))
        xt.mem_write(PHYFUNS_TABLE, b"".join((SLOTS + 16 * i).to_bytes(4, "little") for i in range(0x200)))
        for offset, blob in case.get("memory", {}).items():
            xt.mem_write(ARENA + offset, blob)
        xt.mem_write(STACK_LO, bytes([index & 255]) * (STACK_HI - STACK_LO))
        xt.mem_write(MMIO_LO, struct.pack("<I", (0x5A5A0000 ^ seed * 0x01000193) & xtemu.M32) * (0xD1000 // 4))
        xt.callinc, xt.lcount, xt.sar = 2, 0, index & 31
        for i in range(64):
            xt.ar[i] = (0x9158CA1D * (i + 1) ^ index * 0x9137) & xtemu.M32
        if self.mode == "clean":
            xt.wb, xt.ws = 0, 1
            xt.reg(1, SP0)
            xt.mem_write(SP0 - 12, (SP0 + 32).to_bytes(4, "little"))
            live = 8                                   # the caller's a0..a7 must come back
        else:
            # frame i at window 2i, sp SPD + FRAME * (CHAIN - 1 - i); each called by call8 from the one before
            xt.ws = sum(1 << (2 * i) for i in range(CHAIN))
            for i in range(CHAIN):
                xt.wb = 2 * i
                xt.reg(1, SPD + FRAME * (CHAIN - 1 - i))
                if i:
                    xt.reg(0, 2 << 30 | (STOP - 0x100 + 4 * i) & 0x3FFFFFFF)
            oldest_sp = SPD + FRAME * (CHAIN - 1)
            xt.mem_write(oldest_sp - 12, (oldest_sp + FRAME).to_bytes(4, "little"))
            live = 8 * CHAIN                           # a0..a7 of every older frame must come back
        xt.reg(8, 2 << 30 | STOP & 0x3FFFFFFF)
        for i, value in enumerate(case.get("args", ())):
            xt.reg(10 + i, value)
        caller_wb, caller_ws = xt.wb, xt.ws
        base = (4 * caller_wb + 8 - live) & 63
        keep = [xt.ar[(base + i) & 63] for i in range(live)]
        self.pending = None
        xt.emu_start(self.entry, STOP, count=500000)
        if xt.wb != caller_wb:
            raise xtemu.XtFault("caller window not restored (wrong return sequence or frame damage)")
        if self.mode != "clean":
            # unwind: the older frames return in turn; a spilled one is reloaded as _WindowUnderflow8 does
            for i in range(CHAIN - 2, -1, -1):
                if not xt.ws >> (2 * i) & 1:
                    xt._fill(2 * i, 2, xt._frame(2 * i + 2, 1))
        if xt.ws != caller_ws or [xt.ar[(base + i) & 63] for i in range(live)] != keep:
            raise xtemu.XtFault(f"caller window not restored ({self.mode} pass: wrong return sequence or frame damage)")
        # unaligned accesses are compared by (call ordinal-free) address and size: a candidate that
        # adds or removes one differs even where silicon would give the same bytes
        return dict(ret=xt.reg(10), arena=hashlib.sha256(xt.mem_read(ARENA, ARENA_BYTES)).hexdigest(),
                    calls=tuple(self.calls), stores=tuple(self.stores), loads=tuple(self.loads),
                    unaligned=tuple((address, size) for _, address, size in xt.unaligned_log))


def observe(machine, case, index, void, mode="clean"):
    machine.mode = mode
    try:
        seen = machine.run(case, index)
    except xtemu.XtFault as fault:
        return {"fault": str(fault)}
    if void:
        seen.pop("ret")
    return seen


def first_difference(cases, retail, other, void, modes=MODES):
    for mode in modes:
        for index, case in enumerate(cases):
            want, got = observe(retail, case, index, void, mode), observe(other, case, index, void, mode)
            if "fault" in want:
                raise SystemExit(f"retail faulted on case {index} ({mode} pass): {want['fault']}")
            for key in want:
                if got.get(key) != want[key]:
                    detail = got.get("fault") or f"retail {str(want[key])[:70]} candidate {str(got.get(key))[:70]}"
                    where = "" if mode == "clean" else f" [{mode} pass]"
                    return f"case {index}{where} {key if 'fault' not in got else 'fault'}: {detail}"
    return None


# ---- the three targets: cases, retail mutation, wrong-C mutants ---------------------------------
BUSY, IDLE = 0x80000001, 0x00000001


def wait_cases():
    out = []
    for start in (0x1000, 0xFFFFFE00):                       # the second start makes the timer wrap
        out.append(dict(reads={0x60035000: [start], 0x6000E168: [IDLE]}))
        for deltas in ([10], [10, 20, 30], [400, 800, 1000, 1001], [1000, 1000, 1000], [1001], [999, 1000, 5000]):
            polls = [BUSY] * len(deltas) + [IDLE]
            out.append(dict(reads={0x60035000: [start] + [(start + d) & xtemu.M32 for d in deltas], 0x6000E168: polls}))
    return out


def i2c_cases():
    out = []
    for first0 in (0, 1 << 25, 0xFDFFFFFF, 0xFFFFFFFF, 1 << 24):
        for first1 in (0, 1 << 25, 0x01000000):
            for polls in (0, 1, 3):
                out.append(dict(reads={0x6000E000: [first0] + [1 << 25] * polls + [0x40], 0x6000E004: [first1] + [0x0200FF00] * polls + [0]}))
    return out


def sat_cases():
    field = lambda v: (v & 0x7F) << 12 | 0xABC00F3F
    out = [dict(reads={0x6001C08C: [field(100)]}), dict(reads={0x6001C08C: [field(0)]}),
           dict(reads={0x6001C08C: [field(70)]}), dict(reads={0x6001C08C: [field(69)] + [field(70)]}),
           dict(reads={0x6001C08C: [field(127)] * 99 + [field(3)]}), dict(reads={0x6001C08C: [field(127)] * 100 + [field(3)]}),
           dict(reads={0x6001C08C: [field(90 - i) for i in range(100)]})]
    for case in list(out):
        out.append(dict(case, seed=77, memory={0x22DA: b"\x00"}))
    return out


TARGETS = {
    "wait_freq_set_busy": dict(member="phy_hw_freq.o", void=False, cases=wait_cases,
        mutation=(0x10, bytes.fromhex("c2a3e8"), bytes.fromhex("c2a3e9")),          # movi a12, 1000 -> 1001
        mutants={"timeout >= 1000": ("- start > 1000", "- start >= 1000"),
                 "timer read before busy flag": ("while ((int32_t)REG(0x6000e168) < 0) {\n        waited = 1;\n        if (REG(0x60035000) - start > 1000) {",
                                                 "for (;;) {\n        uint32_t now = REG(0x60035000);\n        if ((int32_t)REG(0x6000e168) >= 0) break;\n        waited = 1;\n        if (now - start > 1000) {"),
                 "printf before reset": ("phy_freq_module_resetn();\n            phy_printf(\"phy wait timeout\\n\");", "phy_printf(\"phy wait timeout\\n\");\n            phy_freq_module_resetn();"),
                 "wrong format text": ("phy wait timeout\\n", "phy wait timeout"),
                 "naked ret (S3 port bug class)": ("uint32_t wait_freq_set_busy(void)\n{", "__attribute__((naked)) uint32_t wait_freq_set_busy(void)\n{\n    __asm__(\"movi a2, 0\\nret\");\n}\nuint32_t unused_body(void)\n{")}),
    "ram_i2c_master_reset": dict(member="phy_basic.o", void=True, cases=i2c_cases,
        mutation=(0x11, bytes.fromhex("97f910"), bytes.fromhex("87f910")),          # bbsi a9, 25 -> bbsi a9, 24
        mutants={"wrong register (e008 for e004)": ("reset_one(0x6000e004)", "reset_one(0x6000e008)"),
                 "store after exit_critical": ("    reset_one(0x6000e004);\n    phy_i2c_exit_critical();", "    phy_i2c_exit_critical();\n    reset_one(0x6000e004);"),
                 "pulse (extra store, same final value)": ("REG(address) = 1u << 26;", "REG(address) = 0; REG(address) = 1u << 26;"),
                 "no poll": ("while (REG(address) & (1u << 25)) {\n        }", ""),
                 "tests bit 24": ("if (REG(address) & (1u << 25))", "if (REG(address) & (1u << 24))")}),
    "phy_check_rx_sat": dict(member="phy_rx_cal.o", void=True, cases=sat_cases,
        mutation=(0x53, bytes.fromhex("c2a045"), bytes.fromhex("c2a044")),          # movi a12, 69 -> 68
        mutants={"threshold < 69": ("<= 69", "< 69"), "99 polls": ("i < 100", "i < 99"),
                 "wrong gain table": ("{0x100, 0x100, 0x100, 0x100}", "{0x100, 0x100, 0x100, 0x101}"),
                 "flag at 0x2db": ("phy_param[0x2da]", "phy_param[0x2db]"),
                 "delay 50": ("ets_delay_us(5)", "ets_delay_us(50)"),
                 "keeps data below its stack pointer": ("    phy_force_rx_gain_trig();",
                     "    __asm__ volatile(\"movi a15, 1\\n addi a14, a1, -12\\n s32i a15, a14, 0\" ::: \"a14\", \"a15\", \"memory\");\n"
                     "    phy_force_rx_gain_trig();\n"
                     "    uint32_t stash;\n"
                     "    __asm__ volatile(\"addi a14, a1, -12\\n l32i %0, a14, 0\" : \"=r\"(stash) :: \"a14\", \"memory\");\n"
                     "    if (stash != 1) phy_param[0x2db] ^= 1;"),
                 "same bytes through an unaligned store": ("        phy_param[0x2da] = 1;",
                     "        { volatile uint8_t *p = &phy_param[0x2d9]; uint32_t t;\n"
                     "          __asm__ volatile(\"l16ui %0, %1, 0\\n extui %0, %0, 0, 8\\n movi a15, 256\\n or %0, %0, a15\\n s16i %0, %1, 0\"\n"
                     "                           : \"=&r\"(t) : \"r\"(p) : \"a15\", \"memory\"); }"),
                 "slot 0x1b4 moved before the polls": (("    for (int i = 0;", "    SLOT(0x1b4, void (*)(void))();\n    for (int i = 0;"),
                                                        ("    }\n    SLOT(0x1b4, void (*)(void))();", "    }"))}),
}


SEEN = set()


def main():
    failures = 0
    for target, spec in TARGETS.items():
        directory = HERE / "demo/build" / target
        source = (HERE / f"demo/cand_{target}.c").read_text()
        cases = spec["cases"]()
        started = time.perf_counter()
        functions = build(directory, spec["member"], target, HERE / f"demo/cand_{target}.c")
        built = time.perf_counter() - started
        make = lambda image, **kw: Machine(directory / image, target, functions, **kw)
        started = time.perf_counter()
        retail = make("retail.elf", track=True)
        windows = {}
        for mode in MODES:
            spills, fills, forced = retail.xt.spills, retail.xt.fills, 0
            for index, case in enumerate(cases):
                seen = observe(retail, case, index, spec["void"], mode)
                if "fault" in seen:
                    raise SystemExit(f"{target}: retail faulted on case {index} ({mode} pass): {seen['fault']}")
                forced += retail.forced
            windows[mode] = (retail.xt.spills - spills, retail.xt.fills - fills, forced)
        if not windows["deep"][0] or not windows["forced"][2]:
            raise SystemExit(f"{target}: window passes did not exercise overflow/forced spills: {windows}")
        one_way = [hex(pc) for pc, nexts in retail.edges.items() if len(nexts) < 2]
        instructions = retail.xt.icount
        verdict = first_difference(cases, retail, make("candidate.elf"), spec["void"])
        mutated = first_difference(cases, retail, make("retail.elf", mutate=spec["mutation"]), spec["void"])
        elapsed = time.perf_counter() - started
        SEEN.update(retail.xt.seen)
        print(f"{target}: {len(cases)} cases, {len(retail.edges)} conditional branches, one-way {one_way or 'none'}; "
              f"candidate {'ACCEPTED' if verdict is None else 'REJECTED ' + verdict}; "
              f"retail mutation {'caught: ' + mutated if mutated else 'NOT CAUGHT'}; "
              f"window passes (overflows, underflows, forced spills): "
              + ", ".join(f"{m} {w[0]}/{w[1]}/{w[2]}" for m, w in windows.items()) + "  "
              f"[build {built:.2f}s, 3 machines x {len(cases)} cases {elapsed:.2f}s, {instructions} retail insns]")
        failures += verdict is not None or mutated is None or bool(one_way)
        for label, edits in spec["mutants"].items():
            text = source
            for old, new in (edits if isinstance(edits[0], tuple) else (edits,)):
                assert old in text, (target, label)
                text = text.replace(old, new)
            mutant = directory / "mutant.c"
            mutant.write_text(text)
            build(directory, spec["member"], target, mutant)
            verdict = first_difference(cases, retail, make("candidate.elf"), spec["void"])
            print(f"   wrong C [{label}]: {'REJECTED ' + verdict if verdict else 'ACCEPTED (hole!)'}")
            failures += verdict is None
    print("retail mnemonics executed:", len(SEEN), " ".join(sorted(SEEN)))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
