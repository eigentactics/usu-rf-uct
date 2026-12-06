# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tiny ELF32-LE reader (segments, allocated sections, symbols) so the prototype needs no packages."""
import struct


class Elf:
    def __init__(self, path):
        d = self.data = open(path, "rb").read()
        assert d[:6] == b"\x7fELF\x01\x01"
        (self.entry, phoff, shoff, _flags, _ehsize, phentsize, phnum, shentsize, shnum, shstrndx) = struct.unpack_from("<IIIIHHHHHH", d, 24)
        self.segments = []
        for i in range(phnum):
            p_type, off, vaddr, _paddr, filesz, memsz, flags, _align = struct.unpack_from("<IIIIIIII", d, phoff + i * phentsize)
            if p_type == 1:
                self.segments.append((vaddr, d[off:off + filesz], memsz, flags))
        sh = [struct.unpack_from("<IIIIIIIIII", d, shoff + i * shentsize) for i in range(shnum)]
        names = sh[shstrndx]
        self.sections = {}
        for name, typ, flags, addr, off, size, link, info, align, entsize in sh:
            label = d[names[4] + name:d.index(b"\0", names[4] + name)].decode()
            self.sections[label] = (addr, size, typ, flags, off)
        self.symbols = {}
        for name, typ, flags, addr, off, size, link, info, align, entsize in sh:
            if typ == 2:
                strtab = sh[link][4]
                for j in range(size // 16):
                    st_name, value, st_size, st_info, _other, shndx = struct.unpack_from("<IIIBBH", d, off + 16 * j)
                    if st_name and shndx:
                        label = d[strtab + st_name:d.index(b"\0", strtab + st_name)].decode()
                        self.symbols[label] = (value, st_size, st_info & 15)

    def load(self, xt):
        for vaddr, blob, memsz, flags in self.segments:
            lo, hi = vaddr & ~0xFFF, (vaddr + max(memsz, 1) + 0xFFF) & ~0xFFF
            if all(page >> 12 not in xt.pages for page in range(lo, hi, 0x1000)):
                xt.mem_map(lo, hi - lo)
            xt.mem_write(vaddr, blob)
