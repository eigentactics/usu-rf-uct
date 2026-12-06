# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Map the real ESP32-C3 rev3 mask ROM into a verifier Machine and run ROM callees.

The opt-in ROM-real pass (rom_real.py, verify.py evaluate()) builds a second
retail Machine and a second candidate Machine with `rom_real=Spec(...)`. In
those two machines, and only there:

  * ROM .fixed.text/.init.text/.bt_text/.text is mapped read+exec at
    0x40000000 and ROM .rodata/.rodata.interface read-only at 0x3ff19c00;
  * the app-reserved ROM DRAM window (ets_rom_layout_p->dram0_rtos_reserved_start
    0x3fcdf060 to 0x3fce0000, the only ROM .data/.bss IDF keeps) is rebuilt
    before every case the way ROM `_init` does it: the unpack descriptor
    table at 0x40059200..0x40059400 (dst, dst_end, src; 16-byte stride) says
    which ranges are copied, then the clear table at 0x40059410..0x40059590
    (start, end; 12-byte stride) which are zeroed, both clipped to that window;
  * optional bindings write the linked address of a fixture symbol into a ROM
    pointer slot (e.g. lmacConfMib_ptr), as the app's init code does on the chip;
  * at each opted-in callee's stub (the callee's symbol in the linked image) a
    pre-hook, registered before the family's hooks, snapshots x1..x31; the
    family hook then runs unchanged (its call record and argument snapshots stay
    in the trace); a post-hook, registered after it, restores x1..x31 and jumps
    to the ROM body, which returns to the caller's ra. The stub's synthetic
    return value and out-parameter writes are thus replaced by the ROM's own;
  * any access to MMIO (0x60000000..0x600d0fff) while the PC is in ROM text
    fails the run (rom_exec.json is the static guard; this is the dynamic one);
  * after the run the trace gains ("rom_dram", sha256 of the window), so ROM
    state changes are compared too.

Nothing here is reached by a Machine built without rom_real, so the default
(stubbed) pass and every target that does not opt in run exactly as before.
"""
import hashlib
from functools import lru_cache
from pathlib import Path

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import riscv_const as rv

ROM_ELF = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf"
TEXT_BASE, TEXT_SIZE = 0x40000000, 0x60000
RODATA_BASE, RODATA_SIZE = 0x3FF19000, 0x7000
RESERVED = (0x3FCDF060, 0x3FCE0000)
UNPACK = (0x40059200, 0x40059400)
CLEAR = (0x40059410, 0x40059590)
MMIO = (0x60000000, 0x600D0FFF)
PAGE = 0x1000
REGS = [getattr(rv, f"UC_RISCV_REG_X{i}") for i in range(1, 32)]


@lru_cache(maxsize=1)
def rom():
    """(text, rodata, dram_window, symbols) of the pinned ROM, built once per process."""
    text = bytearray(TEXT_SIZE)
    rodata = bytearray(RODATA_SIZE)
    dram = {}  # VMA image of the ROM's DRAM sections, address -> byte
    symbols = {}
    with ROM_ELF.open("rb") as stream:
        elf = ELFFile(stream)
        for section in elf.iter_sections():
            if section["sh_type"] != "SHT_PROGBITS" or not section.data_size:
                continue
            address, data = section["sh_addr"], section.data()
            if TEXT_BASE <= address < TEXT_BASE + TEXT_SIZE:
                text[address - TEXT_BASE:address - TEXT_BASE + len(data)] = data
            elif RODATA_BASE <= address < RODATA_BASE + RODATA_SIZE:
                rodata[address - RODATA_BASE:address - RODATA_BASE + len(data)] = data
            elif RESERVED[0] <= address < RESERVED[1]:
                dram.update(zip(range(address, address + len(data)), data))
        for symbol in elf.get_section_by_name(".symtab").iter_symbols():
            if symbol.name and symbol["st_info"]["type"] in ("STT_FUNC", "STT_OBJECT", "STT_NOTYPE"):
                symbols.setdefault(symbol.name, symbol["st_value"])
    return bytes(text), bytes(rodata), init_window(text, dram), symbols


def _word(text, address):
    offset = address - TEXT_BASE
    return int.from_bytes(text[offset:offset + 4], "little")


def init_window(text, dram):
    """The reserved DRAM window after ROM _init's unpack and clear loops.

    The ELF carries each .data section at its run address, not the load image
    the descriptors' src fields point at (past the end of .text in silicon), so
    the copied bytes come from the section contents at dst: the same bytes."""
    lo, hi = RESERVED
    window = bytearray(hi - lo)
    for desc in range(UNPACK[0], UNPACK[1], 16):
        dst, end = _word(text, desc), _word(text, desc + 4)
        for address in range(dst, end):
            if lo <= address < hi:
                window[address - lo] = dram.get(address, 0)
    for desc in range(CLEAR[0], CLEAR[1], 12):
        start, end = _word(text, desc), _word(text, desc + 4)
        for address in range(start, end):  # signed compare in _init; all below 2**31 here
            if lo <= address < hi:
                window[address - lo] = 0
    return bytes(window)


def address_of(name):
    return rom()[3][name]


def _mapped(cpu):
    return [(begin, end) for begin, end, _perms in cpu.mem_regions()]


def _map_missing(cpu, base, size, perms):
    """Map [base, base+size) page by page wherever nothing is mapped yet."""
    regions = _mapped(cpu)
    page = base & ~(PAGE - 1)
    while page < base + size:
        if not any(b <= page <= e for b, e in regions):
            cpu.mem_map(page, PAGE, perms)
        page += PAGE


class Spec:
    """What one target runs for real: ROM callee names and ROM pointer-slot bindings."""

    def __init__(self, callees, binds=None):
        self.callees = tuple(sorted(callees))
        self.binds = dict(binds or {})
        self.resolved = {}

    def __repr__(self):
        return f"Spec({list(self.callees)}, {self.binds})"


class Attachment:
    """The ROM-real wiring of one Machine (see the module docstring for the order)."""

    def __init__(self, machine, image, spec):
        self.machine, self.spec = machine, spec
        cpu = machine.cpu
        text, rodata, _window, symbols = rom()
        missing = [c for c in spec.callees if c not in symbols]
        if missing:
            raise ValueError(f"rom_real callees not in the ROM ELF: {missing}")
        cpu.mem_map(TEXT_BASE, TEXT_SIZE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        cpu.mem_write(TEXT_BASE, text)
        cpu.mem_map(RODATA_BASE, RODATA_SIZE, uc.UC_PROT_READ)
        cpu.mem_write(RODATA_BASE, rodata)
        with Path(image).open("rb") as stream:
            table = ELFFile(stream).get_section_by_name(".symtab")
            linked = {}
            for symbol in table.iter_symbols():
                if symbol.name and symbol["st_shndx"] != "SHN_UNDEF":
                    linked.setdefault(symbol.name, symbol["st_value"])
        self.stubs = {}
        for callee in spec.callees:
            if callee in linked:
                self.stubs[linked[callee]] = callee
        # A binding resolves in the first image attached (verify.py attaches retail
        # first); a candidate that never names the symbol gets the same fixture address.
        self.binds = {}
        for slot, target in spec.binds.items():
            value = linked.get(target, spec.resolved.get(slot))
            if slot not in symbols or value is None:
                raise ValueError(f"rom_real binding {slot} -> {target}: symbol missing")
            spec.resolved.setdefault(slot, value)
            self.binds[symbols[slot]] = value
        self.snapshot = {}
        self.entries = {c: 0 for c in spec.callees}
        self.violation = None
        for address in self.stubs:
            cpu.hook_add(uc.UC_HOOK_CODE, self.pre, begin=address, end=address)

    def finish(self):
        """Second half, after the family's own mappings and hooks."""
        cpu = self.machine.cpu
        _map_missing(cpu, RESERVED[0], RESERVED[1] - RESERVED[0], uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        for address in self.stubs:
            cpu.hook_add(uc.UC_HOOK_CODE, self.post, begin=address, end=address)
        # MMIO the family maps would otherwise serve ROM reads silently.
        if any(b <= MMIO[1] and e >= MMIO[0] for b, e in _mapped(cpu)):
            cpu.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE, self.mmio, begin=MMIO[0], end=MMIO[1])

    def pre(self, cpu, address, size, _):
        self.snapshot[address] = [cpu.reg_read(r) for r in REGS]

    def post(self, cpu, address, size, _):
        for reg, value in zip(REGS, self.snapshot.pop(address)):
            cpu.reg_write(reg, value)
        callee = self.stubs[address]
        self.entries[callee] += 1
        cpu.reg_write(rv.UC_RISCV_REG_PC, address_of(callee))

    def mmio(self, cpu, access, address, size, value, _):
        pc = cpu.reg_read(rv.UC_RISCV_REG_PC)
        if TEXT_BASE <= pc < TEXT_BASE + TEXT_SIZE and self.violation is None:
            self.violation = (pc, address)
            cpu.emu_stop()

    def reset(self):
        """Before each case: ROM DRAM as _init leaves it, then the bindings."""
        cpu = self.machine.cpu
        cpu.mem_write(RESERVED[0], rom()[2])
        for slot, value in self.binds.items():
            cpu.mem_write(slot, value.to_bytes(4, "little"))
        self.violation = None
        self.snapshot.clear()

    def observe(self):
        """After each case: the records appended to the compared trace."""
        if self.violation is not None:
            pc, address = self.violation
            raise ValueError(f"ROM code at {pc:#x} accessed MMIO {address:#x}")
        window = bytes(self.machine.cpu.mem_read(RESERVED[0], RESERVED[1] - RESERVED[0]))
        return (("rom_dram", hashlib.sha256(window).hexdigest()),)


def call(name, args=(), scratch=b"", scratch_base=0x3FC90000):
    """Run one ROM function standalone (tests, spot checks): a0..a7 = args, with
    `scratch` at scratch_base and the reserved DRAM window initialised. Returns
    (a0, a1, scratch bytes after the call)."""
    text, rodata, window, symbols = rom()
    cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
    cpu.mem_map(TEXT_BASE, TEXT_SIZE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    cpu.mem_write(TEXT_BASE, text)
    cpu.mem_map(RODATA_BASE, RODATA_SIZE, uc.UC_PROT_READ)
    cpu.mem_write(RODATA_BASE, rodata)
    _map_missing(cpu, RESERVED[0], RESERVED[1] - RESERVED[0], uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    cpu.mem_write(RESERVED[0], window)
    stack, stop = 0x3FCA0000, 0x3FCB0000
    cpu.mem_map(stack, 0x10000)
    cpu.mem_map(stop, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    size = (len(scratch) + PAGE - 1) & ~(PAGE - 1)
    if size:
        cpu.mem_map(scratch_base, size)
        cpu.mem_write(scratch_base, scratch)
    for i, value in enumerate(args):
        cpu.reg_write(rv.UC_RISCV_REG_A0 + i, value & 0xFFFFFFFF)
    cpu.reg_write(rv.UC_RISCV_REG_SP, stack + 0xFF00)
    cpu.reg_write(rv.UC_RISCV_REG_RA, stop)
    cpu.emu_start(symbols[name], stop, count=2_000_000)
    if cpu.reg_read(rv.UC_RISCV_REG_PC) != stop:
        raise ValueError(f"{name} did not return")
    out = bytes(cpu.mem_read(scratch_base, len(scratch))) if scratch else b""
    return cpu.reg_read(rv.UC_RISCV_REG_A0), cpu.reg_read(rv.UC_RISCV_REG_A1), out
