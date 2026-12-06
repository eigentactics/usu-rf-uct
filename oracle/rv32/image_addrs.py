# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which callback arguments are really addresses into a linked image (BT callback traces).

The BT families' callback traces used to turn every argument in the image window
(0x10000..0x2B000 or 0x30000) into "RODATA", because retail and candidate images lay out
their code and constants differently. That also hid plain values in the window, such as
a packed `(link << 16) | x` for links 1 and 2. A machine now carries an ImageAddrs built
from its own ELF, and an argument becomes "RODATA" only if it is also

  - inside (or one past the end of) an allocated non-executable section of that image
    (.rodata, .member_ro, .data, ...), or
  - the entry of a function symbol in an executable section (a handler pointer).

Every other value in the window is compared exactly. Each side classifies against its
own image, so a pointer to the same constant in both images still compares equal."""
SHF_ALLOC, SHF_EXECINSTR = 0x2, 0x4


class ImageAddrs:
    def __init__(self, path, lo=0x10000, hi=0x30000):
        from elftools.elf.elffile import ELFFile
        self.lo, self.hi = lo, hi
        self.ranges = []
        self.entries = set()
        with open(path, "rb") as stream:
            elf = ELFFile(stream)
            for section in elf.iter_sections():
                flags, addr, size = section["sh_flags"], section["sh_addr"], section["sh_size"]
                if not flags & SHF_ALLOC or not size or flags & SHF_EXECINSTR:
                    continue
                if addr < hi and addr + size > lo:
                    self.ranges.append((addr, addr + size))
            table = elf.get_section_by_name(".symtab")
            for symbol in table.iter_symbols() if table else ():
                kind = symbol["st_info"]["type"]
                bind = symbol["st_info"]["bind"]
                if symbol["st_shndx"] in ("SHN_UNDEF", "SHN_ABS"):
                    continue
                value = symbol["st_value"]
                if not lo <= value < hi:
                    continue
                if kind == "STT_FUNC" or (kind == "STT_NOTYPE" and bind == "STB_GLOBAL"):
                    self.entries.add(value)

    def __contains__(self, value):
        if value in self.entries:
            return True
        return any(start <= value <= end for start, end in self.ranges)


def is_image_addr(machine, value, lo, hi):
    """VALUE lies in the old window [lo, hi) and, when MACHINE carries image_addrs, is a
    real address into its image. Machines without image_addrs keep the window rule."""
    if not isinstance(value, int) or not lo <= value < hi:
        return False
    addrs = getattr(machine, "image_addrs", None)
    return True if addrs is None else value in addrs
