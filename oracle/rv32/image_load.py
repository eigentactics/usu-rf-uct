# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (iv): data loads into the image through a case-supplied pointer.

A real pointer never points into code for data, and a real pointer into read-only data points at
a real object. A searched case can make up a pointer into the image: a field set to an image
address, or a misaligned read of case memory that assembles one. Retail then reads its own code
or constants and the candidate reads its own, different, bytes. That divergence says nothing about
the C. Such a case is labelled beyond domain (domain_label.py; coordinator ruling 2026-12-20).

During each retail run:
- the case-supplied values are the arguments plus every 32-bit word retail loads from the case
  arena (any alignment). Taint is by value, so a pointer spilled to the stack and reloaded keeps it;
- a data load that lands in the image's code (an executable section) labels the case. Retail
  keeps no literals in code (GCC RV32 places constants in .rodata/.srodata), so only made-up
  input reaches one;
- a data load that lands in read-only data labels the case when the load's base register holds a
  case-supplied value, unless that value is the start of a sized read-only object that contains
  the load (a real pointer to a real object);
- the ranges come from the linked image's section headers, not from a fixed window, plus the
  machine's whole mapped code window (`window`): a load from code-window bytes that no section
  covers (padding past a one-function .text) is a load from the image's code too.

Limit: a case-supplied pointer that reaches read-only data only after arithmetic (base plus a
computed index) is not traced, because the base register then holds a derived value.
"""
CODE, RO = "code", "read-only data"
SHF_WRITE, SHF_ALLOC, SHF_EXECINSTR = 0x1, 0x2, 0x4


def ranges_from_sections(sections):
    """[(lo, hi, kind)] from (name, addr, size, flags) section headers: allocated, executable
    sections are code; allocated, non-writable, non-executable ones are read-only data."""
    out = []
    for _name, addr, size, flags in sections:
        if not (flags & SHF_ALLOC) or not size or not addr:
            continue
        if flags & SHF_EXECINSTR:
            out.append((addr, addr + size, CODE))
        elif not flags & SHF_WRITE:
            out.append((addr, addr + size, RO))
    return sorted(out)


def base_register(insn):
    """The base register of the load instruction whose first bytes are INSN (RV32IC), or None.
    32-bit loads: rs1; c.lw: rs1' + 8; c.lwsp: sp."""
    half = int.from_bytes(insn[:2], "little")
    if half & 3 == 3:
        word = int.from_bytes(insn[:4], "little")
        return (word >> 15) & 31 if word & 0x7F == 0x03 else None
    quadrant, funct3 = half & 3, half >> 13
    if quadrant == 0 and funct3 == 0b010:
        return ((half >> 7) & 7) + 8
    if quadrant == 2 and funct3 == 0b010:
        return 2
    return None


class ImageLoads:
    """Screen (iv) for one Machine. `objects`: {start: size} of sized read-only objects."""

    def __init__(self, ranges, objects, arena, arena_bytes, window=None):
        self.ranges, self.objects, self.window = ranges, objects, window
        self.arena, self.arena_end = arena, arena + arena_bytes
        self.supplied, self.reason = set(), None

    @classmethod
    def from_elf(cls, path, arena, arena_bytes, window=None):
        from elftools.elf.elffile import ELFFile
        with open(path, "rb") as f:
            elf = ELFFile(f)
            secs = [(s.name, s["sh_addr"], s["sh_size"], s["sh_flags"]) for s in elf.iter_sections()]
            ranges = ranges_from_sections(secs)
            objects = {}
            st = elf.get_section_by_name(".symtab")
            for s in (st.iter_symbols() if st else ()):
                if s["st_info"]["type"] == "STT_OBJECT" and s["st_size"] and \
                        any(lo <= s["st_value"] < hi and k == RO for lo, hi, k in ranges):
                    objects[s["st_value"]] = max(objects.get(s["st_value"], 0), s["st_size"])
        return cls(ranges, objects, arena, arena_bytes, window)

    def kind(self, address):
        for lo, hi, k in self.ranges:
            if lo <= address < hi:
                return k
        if self.window is not None and self.window[0] <= address < self.window[1]:
            return CODE
        return None

    def reset(self, args):
        self.supplied = {a & 0xFFFFFFFF for a in args if isinstance(a, int)}
        self.reason = None

    def arena_word(self, value):
        self.supplied.add(value & 0xFFFFFFFF)

    def decide(self, address, base):
        """The label reason for a data load at ADDRESS whose base register holds BASE, or None."""
        k = self.kind(address)
        if k == CODE:
            return f"retail loads data from its own code at {address:#x} (case-made pointer; image-load screen)"
        if k == RO and base is not None and (base & 0xFFFFFFFF) in self.supplied:
            size = self.objects.get(base)
            if size is not None and base <= address < base + size:
                return None
            return (f"retail loads read-only data at {address:#x} through case-supplied pointer {base:#x} "
                    "(image-load screen)")
        return None

    def on_read(self, cpu, address, size, pc, regs):
        """Unicorn read hook body: REGS(n) reads register x<n>."""
        if self.arena <= address < self.arena_end:
            if size == 4:
                self.arena_word(int.from_bytes(bytes(cpu.mem_read(address, 4)), "little"))
            return
        if self.reason is not None or self.kind(address) is None:
            return
        reg = base_register(bytes(cpu.mem_read(pc, 4)))
        self.reason = self.decide(address, regs(reg) if reg is not None else None)

    def attach(self, cpu, uc, rv):
        def hook(cpu, access, address, size, value, _):
            self.on_read(cpu, address, size, cpu.reg_read(rv.UC_RISCV_REG_PC),
                         lambda n: cpu.reg_read(rv.UC_RISCV_REG_X0 + n))
        cpu.hook_add(uc.UC_HOOK_MEM_READ, hook)
