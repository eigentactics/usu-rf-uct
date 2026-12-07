# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Execute a body of a linked firmware image with its real linked callees.

The machine maps the image's flash and RAM, a private stack and scratch
objects beyond the device RAM, and peripheral pages on first access.  A run
reports the whole AAPCS-visible exit state, the ordered peripheral traffic,
the entries to chosen callees and, on request, the register state before each
executed instruction of a code range for lockstep comparison.
"""

from dataclasses import dataclass
from hashlib import sha256
from random import Random
import struct

from unicorn import (UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_READ_UNMAPPED,
                     UC_HOOK_MEM_WRITE, UC_HOOK_MEM_WRITE_UNMAPPED, UC_MEM_WRITE, UC_MODE_MCLASS, UC_MODE_THUMB,
                     UC_PROT_ALL, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE, Uc, UcError)
from unicorn.arm_const import (UC_ARM_REG_APSR, UC_ARM_REG_BASEPRI, UC_ARM_REG_CONTROL, UC_ARM_REG_FAULTMASK,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_PRIMASK, UC_ARM_REG_R0, UC_ARM_REG_R12,
                               UC_ARM_REG_SP, UC_ARM_REG_XPSR)

from .engine import ARM_M33_MODEL, IT_STATE

PAGE = 0x1000
FLASH_END = 0x100000
RAM_BASE = 0x20000000
RAM_SIZE = 0x80000
DEVICE_RAM = 0x18000
# Scratch objects and the private stack lie beyond the 96 KiB device RAM, so
# they cannot overlap linked data.
SCRATCH = RAM_BASE + 0x20000
STACK_TOP = RAM_BASE + RAM_SIZE - PAGE
STACK_DEPTH = 0x4000
RETURN = FLASH_END - PAGE
PERIPHERALS = ((0x40000000, 0x60000000), (0xa0000000, 0xc0000000), (0xe0000000, 0xe0100000))
GENERAL = tuple(range(UC_ARM_REG_R0, UC_ARM_REG_R12 + 1))
STATE = (*GENERAL, UC_ARM_REG_SP, UC_ARM_REG_LR)
MASKS = (UC_ARM_REG_PRIMASK, UC_ARM_REG_BASEPRI, UC_ARM_REG_FAULTMASK, UC_ARM_REG_CONTROL)
APSR_BITS = 0xf80f0000  # N, Z, C, V, Q and GE
NAMES = (*(f"r{index}" for index in range(13)), "sp", "lr")


@dataclass(frozen=True)
class Case:
    """One entry state.  Unlisted RAM beyond the image and peripheral words derive from the seed."""
    registers: tuple[int, ...]                      # r0..r12
    flags: int = 0                                  # APSR N, Z, C, V in bits 3..0
    ram: tuple[tuple[int, bytes], ...] = ()
    peripherals: tuple[tuple[int, int], ...] = ()   # (word address, value) before the run
    stack: tuple[int, ...] = ()                     # stack arguments
    seed: int = 0
    havoc_calls: bool = False                       # replace some watched callees by arbitrary AAPCS callees
    primask: int = 0                                # interrupts masked at entry
    tag: str = ""


@dataclass(frozen=True)
class Injection:
    """Replace state just before the `occurrence`-th execution of the traced instruction at `pc`."""
    pc: int
    occurrence: int
    state: tuple[tuple[str, int], ...]              # "r0".."r12", "lr" or "flags" (N, Z, C, V in bits 3..0)
    memory: tuple[tuple[int, bytes], ...] = ()


@dataclass(frozen=True)
class Outcome:
    error: str | None
    registers: tuple[int, ...]       # r0..r12, sp, lr
    apsr: int
    masks: tuple[int, ...]           # PRIMASK, BASEPRI, FAULTMASK, CONTROL
    ram: str                         # digest of RAM outside the dead stack
    dead_stack: str
    peripherals: str                 # digest of the final peripheral words
    traffic: tuple                   # ordered peripheral reads (address, size) and writes (address, size, value)
    writes: tuple                    # ordered writes to the device RAM (address, size, value)
    calls: tuple                     # ordered watched-callee entries with the arguments compared for each
    trace: tuple | None = None       # (pc, r0..r12, sp, lr, apsr) before each executed instruction in the range
    path: bytes | None = None        # addresses of the blocks entered outside the traced range, 4 bytes each
    order: bytes = b""               # which log each effect went to, in the order they happened: t, w or c


def boundary(random):
    """A 32-bit value biased towards the edges where arithmetic and width facts change."""
    kind = random.randrange(8)
    if kind < 3:
        return random.choice((0, 1, 2, 3, 4, 7, 8, 0x7f, 0x80, 0xff, 0x100, 0x7fff, 0x8000, 0xffff, 0x10000,
                              0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff))
    if kind == 3:
        return 1 << random.randrange(32)
    if kind == 4:
        return random.getrandbits(8)
    return random.getrandbits(32)


class Machine:
    def __init__(self, sections, *, watch=None, budget=200000, body=None, learn=False, real=(), dictionary=()):
        """`sections` are (address, bytes) of the linked image; `watch` maps a callee entry to the
        argument-register indices it reads; `body` is the (first, end) code range a run can trace;
        `learn` lets a run collect the device-RAM words it reads.  In a case with arbitrary
        callees every watched callee is replaced except those in `real`, and their results
        favour the `dictionary` values (the constants the body compares against).
        """
        self.ram = bytearray(RAM_SIZE)
        self.flash = bytearray(FLASH_END)
        for address, data in sections:
            if address + len(data) <= FLASH_END:
                self.flash[address:address + len(data)] = data
            elif RAM_BASE <= address and address + len(data) <= RAM_BASE + RAM_SIZE:
                self.ram[address - RAM_BASE:address - RAM_BASE + len(data)] = data
            else:
                raise ValueError(f"image section at {address:#x} lies outside the modeled flash and RAM")
        self.patch = None
        self.budget = budget
        self.watch = dict(watch or {})
        self.real = frozenset(real)
        self.dictionary = tuple(sorted({(value + delta) & 0xffffffff for value in dictionary for delta in (-1, 0, 1)}))
        self.range = body
        self.learn = learn
        self.case = None
        self.traffic = []
        self.writes = []
        self.calls = []
        self.order = bytearray()
        self.replaced = ()
        self.trace = None
        self.random = None
        self.inject = ()
        self.arrivals = []
        self.reads = None
        self.tracing = False
        self.path = None
        self._build()

    def _build(self):
        """Create the emulator.  Every hook is installed here, once: Unicorn compiles hook calls
        into the code it translates, so a hook added between runs would miss code translated
        before it.  A run that faults leaves the M-profile core in an exception state, so the
        emulator is rebuilt after each fault."""
        self.uc = uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.ctl_set_cpu_model(ARM_M33_MODEL)
        uc.mem_map(0, FLASH_END, UC_PROT_READ | UC_PROT_EXEC)
        uc.mem_map(RAM_BASE, RAM_SIZE, UC_PROT_ALL)
        uc.mem_write(0, bytes(self.flash))
        if self.patch is not None:
            uc.mem_write(self.patch[0], self.patch[2])
        self.pages = set()
        uc.hook_add(UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED, self._unmapped)
        for first, last in PERIPHERALS:
            uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self._peripheral, begin=first, end=last - 1)
        uc.hook_add(UC_HOOK_MEM_WRITE, self._store, begin=RAM_BASE, end=RAM_BASE + DEVICE_RAM - 1)
        for address in self.watch:
            uc.hook_add(UC_HOOK_CODE, self._callee, begin=address, end=address)
        if self.range is not None:
            uc.hook_add(UC_HOOK_CODE, self._step, begin=self.range[0], end=self.range[1] - 1)
            uc.hook_add(UC_HOOK_BLOCK, self._block)
        if self.learn:
            uc.hook_add(UC_HOOK_MEM_READ, self._read, begin=RAM_BASE, end=RAM_BASE + DEVICE_RAM - 1)

    def set_patch(self, address=None, data=b""):
        """Replace the bytes at a flash address; the previous patch is undone."""
        if self.patch is not None:
            old, size, _ = self.patch
            self.uc.mem_write(old, bytes(self.flash[old:old + size]))
            self.uc.ctl_remove_cache(old, old + size)
        self.patch = None
        if address is not None:
            self.uc.mem_write(address, data)
            self.uc.ctl_remove_cache(address, address + len(data))
            self.patch = (address, len(data), bytes(data))

    def _page(self, page):
        data = bytearray(Random(f"{self.case.seed}:{page}").randbytes(PAGE))
        for address, value in self.case.peripherals:
            if address & -PAGE == page:
                struct.pack_into("<I", data, address - page, value)
        return bytes(data)

    @staticmethod
    def _leave_it_state(uc):
        """Undo what Unicorn does to xPSR before a memory hook.

        It restores the IT state of the accessing instruction into xPSR and never clears it,
        so after an access inside an IT block the first instruction of the next translated
        block would run as a stale IT slot: skipped, or executed without setting flags.
        Translated code does not read these bits again within the block.
        """
        uc.reg_write(UC_ARM_REG_XPSR, uc.reg_read(UC_ARM_REG_XPSR) & ~IT_STATE)

    def _unmapped(self, uc, access, address, size, value, _):
        self._leave_it_state(uc)
        page = address & -PAGE
        if not any(first <= page < last for first, last in PERIPHERALS) or (address + size - 1) & -PAGE != page:
            return False
        uc.mem_map(page, PAGE, UC_PROT_READ | UC_PROT_WRITE)
        uc.mem_write(page, self._page(page))
        self.pages.add(page)
        return True

    def _peripheral(self, uc, access, address, size, value, _):
        self._leave_it_state(uc)
        if access == UC_MEM_WRITE:
            self.traffic.append((address, size, value & ((1 << (8 * size)) - 1)))
            self.order += b"t"
        else:
            self.traffic.append((address, size))
            self.order += b"t"

    def _store(self, uc, access, address, size, value, _):
        # A store that repeats what the word already holds would not show in the final RAM.
        self._leave_it_state(uc)
        self.writes.append((address, size, value & ((1 << (8 * size)) - 1)))
        self.order += b"w"

    def _callee(self, uc, address, size, _):
        stack = uc.reg_read(UC_ARM_REG_SP)
        arguments = []
        for index in self.watch[address]:
            value = (uc.reg_read(UC_ARM_REG_R0 + index) if index < 4
                     else int.from_bytes(uc.mem_read(stack + 4 * (index - 4), 4), "little"))
            if STACK_TOP - STACK_DEPTH <= value < STACK_TOP:
                # A pointer into the body's own frame: where the buffer sits is not observable, what it holds is.
                value = ("frame", bytes(uc.mem_read(value, 8)))
            arguments.append(value)
        self.calls.append((address, *arguments))
        self.order += b"c"
        if address in self.replaced:
            # An arbitrary AAPCS callee: any result, scratch registers and flags.
            for register in (*GENERAL[:4], UC_ARM_REG_R12):
                known = self.dictionary and self.random.randrange(2)
                uc.reg_write(register, self.random.choice(self.dictionary) if known else boundary(self.random))
            uc.reg_write(UC_ARM_REG_APSR, self.random.randrange(16) << 28)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def _step(self, uc, address, size, _):
        if not self.tracing:
            return
        for number, inject in enumerate(self.inject):
            if address != inject.pc:
                continue
            if self.arrivals[number] == inject.occurrence:
                for name, value in inject.state:
                    if name == "flags":
                        uc.reg_write(UC_ARM_REG_APSR, (uc.reg_read(UC_ARM_REG_APSR) & 0x0fffffff) | (value & 15) << 28)
                    else:
                        uc.reg_write(STATE[NAMES.index(name)], value)
                for target, data in inject.memory:
                    uc.mem_write(target, data)
            self.arrivals[number] += 1
        self.trace.append((address, *(uc.reg_read(register) for register in STATE),
                           uc.reg_read(UC_ARM_REG_APSR) & APSR_BITS))

    def _block(self, uc, address, size, _):
        if self.tracing and not self.range[0] <= address < self.range[1]:
            self.path += address.to_bytes(4, "little")

    def _read(self, uc, access, address, size, value, _):
        self._leave_it_state(uc)
        if self.reads is not None:
            self.reads.add(address & -4)

    def run(self, entry, case, *, trace=False, inject=None, reads=None, budget=None):
        """Call `entry` with the case's state.

        `trace` records the machine's body range, `inject` changes state at one
        traced instruction (or at several, given a sequence of injections),
        `reads` collects the device-RAM words read, and `budget` replaces the
        machine's instruction budget for this run.
        """
        uc = self.uc
        self.case = case
        self.random = Random(f"{case.seed}:callees")
        # A case with arbitrary callees replaces all of them or its own subset, so that a real
        # callee also runs after an arbitrary one.
        chooser = Random(f"{case.seed}:subset")
        candidates = sorted(set(self.watch) - self.real)
        self.replaced = ()
        if case.havoc_calls and candidates:
            everything = chooser.randrange(3) == 0
            self.replaced = frozenset(address for address in candidates if everything or chooser.randrange(2))
            if not self.replaced:
                self.replaced = frozenset((chooser.choice(candidates),))
        ram = bytearray(self.ram)
        fill = Random(f"{case.seed}:ram").randrange(256)
        ram[SCRATCH - RAM_BASE:] = bytes([fill]) * (RAM_SIZE - (SCRATCH - RAM_BASE))
        for address, data in case.ram:
            if not RAM_BASE <= address <= RAM_BASE + RAM_SIZE - len(data):
                raise ValueError("case RAM lies outside the modeled RAM")
            ram[address - RAM_BASE:address - RAM_BASE + len(data)] = data
        for index, value in enumerate(case.stack):
            struct.pack_into("<I", ram, STACK_TOP - RAM_BASE + 4 * index, value)
        uc.mem_write(RAM_BASE, bytes(ram))
        # The image keeps some functions in RAM, and a mutant can overwrite them or run data.
        # Writing RAM from here does not discard code Unicorn translated from the old bytes.
        uc.ctl_remove_cache(RAM_BASE, RAM_BASE + RAM_SIZE)
        for page in self.pages:
            uc.mem_write(page, self._page(page))
        for register, value in zip(GENERAL, case.registers, strict=True):
            uc.reg_write(register, value)
        uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
        uc.reg_write(UC_ARM_REG_LR, RETURN | 1)
        uc.reg_write(UC_ARM_REG_XPSR, (case.flags & 15) << 28 | 1 << 24)
        for register in MASKS:
            uc.reg_write(register, 0)
        uc.reg_write(UC_ARM_REG_PRIMASK, case.primask & 1)
        self.traffic, self.calls, self.writes, self.order = [], [], [], bytearray()
        if trace and self.range is None:
            raise ValueError("this machine was built without a body range to trace")
        injections = () if inject is None else (inject,) if isinstance(inject, Injection) else tuple(inject)
        if injections and not trace:
            raise ValueError("an injection needs a traced run")
        self.trace = [] if trace else None
        self.tracing = bool(trace)
        self.inject, self.arrivals, self.reads = injections, [0] * len(injections), reads
        self.path = bytearray()
        error = None
        try:
            uc.emu_start(entry | 1, RETURN, count=budget or self.budget)
            if uc.reg_read(UC_ARM_REG_PC) != RETURN:
                error = "budget"
        except UcError as fault:
            error = f"fault: {fault} at {uc.reg_read(UC_ARM_REG_PC):#x}"
        except Exception:
            self._build()
            raise
        self.tracing = False
        low = STACK_TOP - STACK_DEPTH - RAM_BASE
        high = STACK_TOP - RAM_BASE
        memory = bytes(uc.mem_read(RAM_BASE, RAM_SIZE))
        devices = sha256()
        # Pages mapped by earlier runs stay mapped, so only this run's pages are part of its result.
        for page in sorted({entry[0] & -PAGE for entry in self.traffic} & self.pages):
            devices.update(page.to_bytes(4, "little") + bytes(uc.mem_read(page, PAGE)))
        result = Outcome(error, tuple(uc.reg_read(register) for register in STATE),
                         uc.reg_read(UC_ARM_REG_APSR) & APSR_BITS,
                         tuple(uc.reg_read(register) for register in MASKS),
                         sha256(memory[:low] + memory[high:]).hexdigest(), sha256(memory[low:high]).hexdigest(),
                         devices.hexdigest(), tuple(self.traffic), tuple(self.writes), tuple(self.calls),
                         None if self.trace is None else tuple(self.trace),
                         bytes(self.path) if trace else None, bytes(self.order))
        if error:
            # A fault leaves the core in an exception state and a cut-off run stops anywhere.
            self._build()
        return result
