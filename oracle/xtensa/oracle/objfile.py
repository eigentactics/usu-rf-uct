# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ar and ELF32 little-endian readers: members, sections, symbols, relocations, Xtensa property
tables.  Pure Python, so the catalog and its tests need no toolchain."""
import struct

R_XTENSA_32, R_XTENSA_ASM_EXPAND, R_XTENSA_SLOT0_OP = 1, 11, 20
RELOC_NAMES = {0: "R_XTENSA_NONE", 1: "R_XTENSA_32", 11: "R_XTENSA_ASM_EXPAND", 12: "R_XTENSA_ASM_SIMPLIFY",
               17: "R_XTENSA_DIFF8", 18: "R_XTENSA_DIFF16", 19: "R_XTENSA_DIFF32", 20: "R_XTENSA_SLOT0_OP"}
SHT_PROGBITS, SHT_SYMTAB, SHT_RELA, SHT_NOBITS = 1, 2, 4, 8
SHF_WRITE, SHF_ALLOC, SHF_EXEC = 1, 2, 4
STT_NOTYPE, STT_OBJECT, STT_FUNC, STT_SECTION = 0, 1, 2, 3
PROP_LITERAL, PROP_INSN, PROP_DATA, PROP_UNREACHABLE = 1, 2, 4, 8
PROP_BRANCH_TARGET = 0x20


def ar_members(blob):
    """[(name, bytes)] of a GNU ar archive, in archive order, without the symbol and name tables."""
    if blob[:8] != b"!<arch>\n":
        raise ValueError("not an ar archive")
    out, longnames, position = [], b"", 8
    while position + 60 <= len(blob):
        header = blob[position:position + 60]
        if header[58:60] != b"`\n":
            raise ValueError(f"bad ar member header at {position:#x}")
        name, size = header[:16].decode().rstrip(), int(header[48:58])
        data = blob[position + 60:position + 60 + size]
        position += 60 + size + (size & 1)
        if name == "//":
            longnames = data
        elif name in ("/", "/SYM64/"):
            continue
        elif name.startswith("/"):
            start = int(name[1:])
            out.append((longnames[start:longnames.index(b"/\n", start)].decode(), data))
        else:
            out.append((name[:-1] if name.endswith("/") else name, data))
    return out


class Section:
    __slots__ = ("index", "name", "type", "flags", "addr", "offset", "size", "link", "info", "align", "data")

    def __init__(self, index, name, fields, data):
        self.index, self.name = index, name
        (_, self.type, self.flags, self.addr, self.offset, self.size, self.link, self.info, self.align, _) = fields
        self.data = data

    @property
    def executable(self):
        return bool(self.flags & SHF_EXEC) and bool(self.flags & SHF_ALLOC)

    @property
    def kind(self):
        """text, rodata, data, bss or None (not allocated)."""
        if not self.flags & SHF_ALLOC:
            return None
        if self.flags & SHF_EXEC:
            return "text"
        if self.type == SHT_NOBITS:
            return "bss"
        return "data" if self.flags & SHF_WRITE else "rodata"


class Symbol:
    __slots__ = ("name", "value", "size", "type", "bind", "shndx")

    def __init__(self, name, value, size, info, shndx):
        self.name, self.value, self.size, self.type, self.bind, self.shndx = name, value, size, info & 15, info >> 4, shndx

    @property
    def defined(self):
        return 0 < self.shndx < 0xFF00


class Reloc:
    __slots__ = ("offset", "type", "symbol", "addend")

    def __init__(self, offset, type_, symbol, addend):
        self.offset, self.type, self.symbol, self.addend = offset, type_, symbol, addend


class Obj:
    """One ELF32-LE file (relocatable or linked)."""

    def __init__(self, blob):
        if blob[:6] != b"\x7fELF\x01\x01":
            raise ValueError("not an ELF32 little-endian file")
        self.blob = blob
        (self.etype, self.machine, _, self.entry, self.phoff, shoff, _, _, self.phentsize, self.phnum, shentsize, shnum,
         shstrndx) = struct.unpack_from("<HHIIIIIHHHHHH", blob, 16)
        raw = [struct.unpack_from("<IIIIIIIIII", blob, shoff + i * shentsize) for i in range(shnum)]
        names = raw[shstrndx]

        def text(table, offset):
            start = table[4] + offset
            return blob[start:blob.index(b"\0", start)].decode()
        self.sections = []
        for index, fields in enumerate(raw):
            data = b"" if fields[1] == SHT_NOBITS else blob[fields[4]:fields[4] + fields[5]]
            self.sections.append(Section(index, text(names, fields[0]), fields, data))
        self.symbols = []
        for section in self.sections:
            if section.type == SHT_SYMTAB:
                strtab = raw[section.link]
                for j in range(section.size // 16):
                    name, value, size, info, _, shndx = struct.unpack_from("<IIIBBH", section.data, 16 * j)
                    label = text(strtab, name)
                    if info & 15 == STT_SECTION and 0 < shndx < len(self.sections):
                        label = self.sections[shndx].name
                    self.symbols.append(Symbol(label, value, size, info, shndx))
        self._relocs = {}
        for section in self.sections:
            if section.type == SHT_RELA:
                entries = []
                for j in range(section.size // 12):
                    offset, info, addend = struct.unpack_from("<IIi", section.data, 12 * j)
                    entries.append(Reloc(offset, info & 0xFF, self.symbols[info >> 8], addend))
                self._relocs.setdefault(section.info, []).extend(entries)

    def section(self, name):
        found = [s for s in self.sections if s.name == name and s.kind is not None]
        if len(found) != 1:
            raise KeyError(f"{len(found)} allocated sections named {name!r}")
        return found[0]

    def relocs(self, section):
        return self._relocs.get(section.index, [])

    def defined(self, types=(STT_FUNC, STT_OBJECT, STT_NOTYPE)):
        return [s for s in self.symbols if s.defined and s.name and s.type in types]

    def undefined(self):
        return sorted({s.name for s in self.symbols if s.shndx == 0 and s.name})

    def property_ranges(self):
        """{section index: [(offset, size, flags)]} from .xt.prop (the assembler's record of which
        bytes are literals, instructions and padding)."""
        out = {}
        for prop in self.sections:
            if prop.name.startswith(".xt.prop"):
                where = {r.offset: r for r in self.relocs(prop)}
                for j in range(len(prop.data) // 12):
                    address, size, flags = struct.unpack_from("<III", prop.data, 12 * j)
                    reloc = where.get(12 * j)
                    if reloc is None or not reloc.symbol.defined:
                        continue
                    out.setdefault(reloc.symbol.shndx, []).append((address + reloc.symbol.value + reloc.addend, size, flags))
        for ranges in out.values():
            ranges.sort()
        return out

    def segments(self):
        """[(vaddr, file bytes, memsz, flags)] of the PT_LOAD segments of a linked file."""
        out = []
        for i in range(self.phnum):
            kind, offset, vaddr, _, filesz, memsz, flags, _ = struct.unpack_from("<IIIIIIII", self.blob, self.phoff + i * self.phentsize)
            if kind == 1:
                out.append((vaddr, self.blob[offset:offset + filesz], memsz, flags))
        return out
