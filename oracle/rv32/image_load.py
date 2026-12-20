# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (iv): data loads from the image's code.

A real pointer never points into code for data. A searched case can make up such a pointer: a field
set to an image address, or a misaligned read of case memory that assembles one. Retail then reads its
own code and the candidate reads its own, different, bytes. That divergence says nothing about the C.
Such a case is labelled beyond domain (domain_label.py; coordinator ruling 2026-12-20).

During each retail run, a data load that lands in the image's code labels the case. Retail keeps no
literals in code (GCC RV32 places constants in .rodata/.srodata), so only made-up input reaches one.
The code ranges are the linked image's executable sections plus the machine's whole mapped code window
(`window`): a load from code-window bytes that no section covers (padding past a one-function .text) is
a load from the image's code too. Read-only data sections are excluded from the window.

The label is realized on the run by construction, so it is the only label whose mismatch
domain_label.mismatch_fails excuses (review 45). An earlier read-only-data branch, which labelled loads
through a case-supplied pointer by value equality, was dropped (review 45 R3): retail's own
`lui`/`lw` of a constant whose page base equals a case value was labelled.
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


class ImageLoads:
    """Screen (iv) for one Machine."""

    def __init__(self, ranges, window=None):
        self.ranges, self.window = ranges, window
        self.reason = None

    @classmethod
    def from_elf(cls, path, window=None):
        from elftools.elf.elffile import ELFFile
        with open(path, "rb") as f:
            secs = [(s.name, s["sh_addr"], s["sh_size"], s["sh_flags"]) for s in ELFFile(f).iter_sections()]
        return cls(ranges_from_sections(secs), window)

    def kind(self, address):
        for lo, hi, k in self.ranges:
            if lo <= address < hi:
                return k
        if self.window is not None and self.window[0] <= address < self.window[1]:
            return CODE
        return None

    def reset(self, args=()):
        self.reason = None

    def decide(self, address):
        """The label reason for a data load at ADDRESS, or None."""
        if self.kind(address) == CODE:
            return f"retail loads data from its own code at {address:#x} (case-made pointer; image-load screen)"
        return None

    def on_read(self, address):
        """Unicorn read hook body: the first labelling load's reason is kept."""
        if self.reason is None:
            self.reason = self.decide(address)

    def attach(self, cpu, uc, rv=None):
        def hook(cpu, access, address, size, value, _):
            self.on_read(address)
        cpu.hook_add(uc.UC_HOOK_MEM_READ, hook)
