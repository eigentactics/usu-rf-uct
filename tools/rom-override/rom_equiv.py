#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Static ROM-vs-archive equivalence audit of the ROM-bound ledger bodies (fixtures/rom-equiv-01).

A ROM-bound body has two retail copies: the one in the chip's mask ROM, which retail and every
normal image run, and the one in the pinned ESP-IDF archive, which the ledger's C is graded
against and which a C3_ROM_OVERRIDE image runs instead. Where the two differ, the override image
differs from retail even though every per-body oracle passes (Bug C1-1). rom_override.py's stub
audit compares sizes; this compares the code.

For each body in rom-override/bodies.json and bodies-bt.json:

  ROM copy      the rev3 ROM ELF: the bound address is a `.fixed.text` trampoline (`j BODY`), the
                body is the FUNC symbol it jumps to (its size from the symbol table);
  archive copy  the ledger's archive member, section and offset (size from the member's symtab);
  C copy        with `--image ELF` (an override image, repeatable): the linked body, when the
                image defines the name outside ROM.

Each is disassembled with objdump and reduced to the same form:

  * aliases removed (li/mv/ret/beqz/... -> addi/jalr/beq), `auipc+jalr` with R_RISCV_CALL and a
    linked `jal` both become `call NAME` / `tail NAME`, branch targets become instruction indices;
  * a forward dataflow over the CFG resolves what each register holds where that is cheap to know:
    constants, `%hi/%lo(sym+add)` pairs (archive: from relocations; linked code: absolute values
    looked up in the symbol table and IDF's ROM linker scripts), values loaded from such addresses
    and pointers derived from them (`[r_ip_funcs_p]+736`, `[[g_ic_ptr]+316]`);
  * from that, per copy: the calls (direct, tail, through a named table slot), the data references
    (load/store/address-of, width, symbol+offset or string contents), the accesses through unknown
    bases (width, offset: the struct offsets), the constants, and the operation mix.

Two designed indirections are folded before comparing, because the ROM copy reaches the image
through them and the archive copy does not have to:

  * ROM pointer slots the image's init code fills (`g_pm_ptr = g_pm` in wdev_data_init.c and
    net80211_data_ptr_init.c): `[g_pm_ptr]+180` is compared as `g_pm+180`;
  * RAM function tables (`pp_wdev_funcs`, `net80211_funcs`, `g_phyFuns`, the BT `r_*_funcs_p`):
    a call through slot N is compared as a call of the function retail stores in that slot
    (rom-survey/rom_tables.json `retail_target`). `via_slot` keeps the slot.

Classes (the `class` field):

  identical     the two instruction streams are equal after normalisation (same registers and
                order); every symbolic operand pairs with the same name;
  equivalent    not identical, but every feature multiset is equal: same calls, data references,
                struct offsets, constants and operation mix. Register allocation or scheduling
                differs (ROM is GCC 8.2.0; libpp, libnet80211 and libbtdm_app are GCC 11.2.0);
  similar       the same *sets* of callees, assert sites, data objects and struct offsets; only
                counts, access widths, constants or the operation mix differ. Not a proof: `diff`
                lists what differs, and the README says which were read;
  differs       a callee, assert site, data object or struct offset is in one copy only;
  placeholder   one copy is at most STUB_BYTES of code and the other is not;
  no_rom_code   the bound address holds no ROM function (the r_*_hook slots).

`assert_lines` is set when only the line numbers passed to assert-like calls differ: the source
file changed between the ROM and the archive, not necessarily this function.

`rom_private` lists the ROM-private data the ROM copy touches (mask-ROM .rodata and the
ROM-reserved DRAM window 0x3fcdf060..0x3fce0000, minus the `.interface` slots that exist to be
shared). `c_copy` says, per image, which of those the C copy still names and which it left for a
copy of its own (`left`): the split-state shape of Bug #57 and C1-1.

    python3 -B tools/rom-override/rom_equiv.py audit --out evidence/rom-equiv-01/pairs.json \\
        [--image local/.../romov.elf ...]
    python3 -B tools/rom-override/rom_equiv.py show NAME [--image ELF]   # normalised listings
    python3 -B tools/rom-override/rom_equiv.py users NAME|0xADDRESS ...  # ROM functions touching it

Needs the riscv32-esp-elf binutils on PATH (source ESP-IDF's export.sh) and IDF_PATH.
"""
import argparse
import bisect
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BODIES = ROOT / "tools/rom-override/bodies.json"
BT_BODIES = ROOT / "tools/rom-override/bodies-bt.json"
STUBS = ROOT / "tools/rom-override/stubs.json"
LEDGER = ROOT / "ledger/esp32c3.json"
PINS = ROOT / "sdk/c3-radio-archives.sha256"
TABLES = ROOT / "tools/rom-survey/rom_tables.json"
POINTER_INITS = ("targets/esp32c3/baseline/main/rate_helpers/wdev_data_init.c", "targets/esp32c3/baseline/main/rate_helpers/net80211_data_ptr_init.c")
ROM_SCRIPTS = ("esp32c3.rom.ld", "esp32c3.rom.eco3.ld", "esp32c3.rom.bt_funcs.ld",
               "esp32c3.rom.eco3_bt_funcs.ld", "esp32c3.rom.api.ld", "esp32c3.rom.libgcc.ld",
               "esp32c3.rom.newlib.ld", "esp32c3.rom.libc.ld", "esp32c3.rom.version.ld")
STUB_BYTES = 4
OBJDUMP = "riscv32-esp-elf-objdump"
ROM_TEXT = (0x40000000, 0x40060000)
ROM_RODATA = (0x3FF19C00, 0x3FF20000)
ROM_DRAM = (0x3FCDF060, 0x3FCE0000)   # ets_rom_layout_p->dram0_rtos_reserved_start .. end of DRAM
DRAM = (0x3FC80000, 0x3FCE0000)
IMAGE_RANGES = ((0x3C000000, 0x3C800000), (0x40380000, 0x403E0000), (0x42000000, 0x42800000))
MMIO = (0x60000000, 0x600D1000)
CALLER_SAVED = ("ra", "t0", "t1", "t2", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "t3", "t4", "t5", "t6")
ARGS = ("a0", "a1", "a2", "a3", "a4", "a5")
WIDTH = {"lb": 1, "lbu": 1, "lh": 2, "lhu": 2, "lw": 4, "sb": 1, "sh": 2, "sw": 4}
R_BRANCH, R_JAL, R_CALL, R_CALL_PLT = 16, 17, 18, 19
R_PCREL_HI20, R_PCREL_LO12_I, R_PCREL_LO12_S, R_HI20, R_LO12_I, R_LO12_S = 23, 24, 25, 26, 27, 28
R_RVC_BRANCH, R_RVC_JUMP = 44, 45
IGNORED_RELOCS = {43, 51}  # ALIGN, RELAX
SOURCE_FILE = re.compile(r'^str:"[\w./-]+\.[ch]"$')
# The value retail's libphy keeps in g_phyFuns is ROM's rom_phyFuns (phy_get_romfunc_addr).
ALIASES = {"rom_phyFuns": "g_phyFuns"}


# ---------------------------------------------------------------- ELF and ar readers

class Elf:
    """Just enough ELF32-LE: sections, symbols, RELA relocations, section bytes."""

    def __init__(self, data):
        if data[:6] != b"\x7fELF\x01\x01":
            raise ValueError("not an ELF32 little-endian file")
        self.data = data
        shoff, = struct.unpack_from("<I", data, 32)
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 46)
        raw = [struct.unpack_from("<10I", data, shoff + i * shentsize) for i in range(shnum)]
        names = raw[shstrndx]
        self.sections = [dict(name=self._str(names[4], r[0]), type=r[1], flags=r[2], addr=r[3], offset=r[4],
                              size=r[5], link=r[6], info=r[7], index=i) for i, r in enumerate(raw)]
        self.symbols, self.relocs = [], defaultdict(list)
        for section in self.sections:
            if section["type"] == 2:  # SHT_SYMTAB
                strtab = self.sections[section["link"]]["offset"]
                for i in range(section["size"] // 16):
                    name, value, size, info, _other, shndx = struct.unpack_from(
                        "<IIIBBH", data, section["offset"] + 16 * i)
                    self.symbols.append(dict(name=self._str(strtab, name), value=value, size=size,
                                             type=info & 15, bind=info >> 4, shndx=shndx))
        for section in self.sections:
            if section["type"] == 4:  # SHT_RELA
                for i in range(section["size"] // 12):
                    offset, info, addend = struct.unpack_from("<IIi", data, section["offset"] + 12 * i)
                    if info & 0xFF not in IGNORED_RELOCS:
                        self.relocs[section["info"]].append((offset, info & 0xFF, info >> 8, addend))

    def _str(self, table, offset):
        start = table + offset
        return self.data[start:self.data.index(b"\0", start)].decode("latin-1")

    def bytes_of(self, section):
        if section["type"] == 8:  # SHT_NOBITS
            return bytes(section["size"])
        return self.data[section["offset"]:section["offset"] + section["size"]]

    def section_at(self, address):
        for section in self.sections:
            if section["addr"] and section["flags"] & 2 or section["addr"] and section["name"].startswith((".data", ".bss")):
                if section["addr"] <= address < section["addr"] + section["size"]:
                    return section
        return None

    def read(self, address, size):
        """Bytes at a virtual address (linked ELFs), or None."""
        section = self.section_at(address)
        if section is None or address + size > section["addr"] + section["size"]:
            return None
        if section["type"] == 8:
            return bytes(size)
        start = section["offset"] + address - section["addr"]
        return self.data[start:start + size]


def read_ar(path):
    """{member name: bytes} of a GNU ar archive."""
    data = Path(path).read_bytes()
    if data[:8] != b"!<arch>\n":
        raise ValueError(f"{path}: not an ar archive")
    members, longnames, position = {}, b"", 8
    while position + 60 <= len(data):
        name = data[position:position + 16].decode().rstrip()
        size = int(data[position + 48:position + 58])
        body = data[position + 60:position + 60 + size]
        position += 60 + size + (size & 1)
        if name == "//":
            longnames = body
        elif name in ("/", "/SYM64/"):
            continue
        else:
            if name.startswith("/"):
                start = int(name[1:])
                name = longnames[start:longnames.index(b"\n", start)].decode()
            members.setdefault(name.rstrip("/"), body)
    return members


# ---------------------------------------------------------------- disassembly

LINE = re.compile(r"^\s*([0-9a-f]+):\t((?:[0-9a-f]{4}){1,2})\s+(\S+)\s*(.*)$")
MEMOP = re.compile(r"^(-?\w+)\((\w+)\)$")
ALIAS_BRANCH = {"beqz": ("beq", 0, "zero"), "bnez": ("bne", 0, "zero"), "bgez": ("bge", 0, "zero"),
                "bltz": ("blt", 0, "zero"), "blez": ("bge", "zero", 0), "bgtz": ("blt", "zero", 0)}
SWAP_BRANCH = {"bgt": "blt", "ble": "bge", "bgtu": "bltu", "bleu": "bgeu"}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu"}


def objdump(path):
    return subprocess.run([OBJDUMP, "-d", "-z", str(path)], capture_output=True, text=True, check=True).stdout


def parse_objdump(text):
    """{section: [(offset, size, mnemonic, operands)]} in address order."""
    out, current = {}, None
    for line in text.splitlines():
        if line.startswith("Disassembly of section "):
            current = out.setdefault(line[len("Disassembly of section "):].rstrip(":"), [])
            continue
        m = LINE.match(line)
        if m and current is not None:
            operands = re.sub(r"\s*(#.*|<[^>]*>)", "", m[4]).strip()
            current.append((int(m[1], 16), len(m[2]) // 2, m[3], operands))
    return out


def canon(mnemonic, operands):
    """One objdump line -> dict(op, rd, rs1, rs2, imm, target), aliases removed. target is an
    absolute address (or section offset) for branches and jal."""
    o = [x.strip() for x in operands.split(",")] if operands else []
    d = dict(op=mnemonic, rd=None, rs1=None, rs2=None, imm=None, target=None)
    imm = lambda text: int(text, 0)
    if mnemonic == "ret":
        d.update(op="jalr", rd="zero", rs1="ra", imm=0)
    elif mnemonic in ("jr", "jalr"):
        rd = "zero" if mnemonic == "jr" else "ra"
        if len(o) == 2:
            rd, o = o[0], o[1:]
        elif len(o) == 3:
            rd, o = o[0], [f"{o[2]}({o[1]})"]
        m = MEMOP.match(o[0])
        d.update(op="jalr", rd=rd, rs1=m[2] if m else o[0], imm=imm(m[1]) if m else 0)
    elif mnemonic in ("j", "jal"):
        d.update(op="jal", rd=o[0] if len(o) == 2 else ("zero" if mnemonic == "j" else "ra"), target=int(o[-1], 16))
    elif mnemonic == "li":
        d.update(op="addi", rd=o[0], rs1="zero", imm=imm(o[1]))
    elif mnemonic == "mv":
        d.update(op="addi", rd=o[0], rs1=o[1], imm=0)
    elif mnemonic == "nop":
        d.update(op="addi", rd="zero", rs1="zero", imm=0)
    elif mnemonic == "neg":
        d.update(op="sub", rd=o[0], rs1="zero", rs2=o[1])
    elif mnemonic == "not":
        d.update(op="xori", rd=o[0], rs1=o[1], imm=-1)
    elif mnemonic == "seqz":
        d.update(op="sltiu", rd=o[0], rs1=o[1], imm=1)
    elif mnemonic == "snez":
        d.update(op="sltu", rd=o[0], rs1="zero", rs2=o[1])
    elif mnemonic == "sltz":
        d.update(op="slt", rd=o[0], rs1=o[1], rs2="zero")
    elif mnemonic == "sgtz":
        d.update(op="slt", rd=o[0], rs1="zero", rs2=o[1])
    elif mnemonic == "zext.b":
        d.update(op="andi", rd=o[0], rs1=o[1], imm=255)
    elif mnemonic in ALIAS_BRANCH:
        op, a, b = ALIAS_BRANCH[mnemonic]
        d.update(op=op, rs1=o[0] if a == 0 else a, rs2=o[0] if b == 0 else b, target=int(o[1], 16))
    elif mnemonic in SWAP_BRANCH:
        d.update(op=SWAP_BRANCH[mnemonic], rs1=o[1], rs2=o[0], target=int(o[2], 16))
    elif mnemonic in BRANCHES:
        d.update(rs1=o[0], rs2=o[1], target=int(o[2], 16))
    elif mnemonic in WIDTH:
        m = MEMOP.match(o[1])
        d.update(rs1=m[2], imm=imm(m[1]), **({"rd": o[0]} if mnemonic[0] == "l" else {"rs2": o[0]}))
    elif mnemonic in ("lui", "auipc"):
        d.update(rd=o[0], imm=imm(o[1]))
    elif len(o) == 3:
        try:
            d.update(rd=o[0], rs1=o[1], imm=imm(o[2]))
        except ValueError:
            d.update(rd=o[0], rs1=o[1], rs2=o[2])
    else:
        d.update(raw=operands, rd=o[0] if mnemonic in ("csrr", "csrrw", "csrrs", "csrrc") and o else None)
    return d


def c_string(data):
    end = data.find(b"\0")
    if end < 3:
        return None
    text = data[:end]
    return text.decode() if all(32 <= c < 127 or c in (9, 10, 13) for c in text) else None


def address_hi(value, image=False):
    """Whether a linked `lui` value is the upper part of an address (ROM, DRAM, image)."""
    if DRAM[0] <= value <= DRAM[1] or ROM_RODATA[0] & ~0xFFF <= value <= ROM_TEXT[1]:
        return True
    return image and any(lo <= value <= hi for lo, hi in IMAGE_RANGES)


# ---------------------------------------------------------------- the worlds a body lives in

class Linked:
    """A linked ELF (the ROM, or an image): functions, names of addresses, bytes. `rom` is the
    ROM world an image defers to for ROM addresses."""

    def __init__(self, path, extra_names=None, rom=None):
        self.path, self.rom, self.is_image = Path(path), rom, rom is not None
        self.elf = Elf(self.path.read_bytes())
        self.functions, self.by_name, self.exact = {}, {}, defaultdict(set)
        sized = []
        for s in self.elf.symbols:
            if not s["name"] or s["type"] in (3, 4) or s["shndx"] == 0 or s["name"].startswith(("$", ".L")):
                continue
            if s["shndx"] == 0xFFF1 and not self.is_image:
                continue
            self.by_name.setdefault(s["name"], s["value"])
            if s["shndx"] == 0xFFF1:
                continue
            self.exact[s["value"]].add(s["name"])
            if s["type"] == 2 and s["size"]:
                self.functions.setdefault(s["value"], (s["name"], s["size"]))
            if s["size"]:
                sized.append((s["value"], s["size"], s["name"]))
        for name, address in (extra_names or {}).items():
            self.exact[address].add(name)
            self.by_name.setdefault(name, address)
        self.sized = sorted(sized)
        self.starts = [s[0] for s in self.sized]
        self._code = None

    def code(self):
        if self._code is None:
            self._code = sorted(line for lines in parse_objdump(objdump(self.path)).values() for line in lines)
            self._offsets = [line[0] for line in self._code]
        return self._code

    def body(self, address, size):
        code = self.code()
        return code[bisect.bisect_left(self._offsets, address):bisect.bisect_left(self._offsets, address + size)]

    def follow(self, address):
        """A bound address -> the body's address (through one `.fixed.text` trampoline)."""
        if address in self.functions:
            return address
        line = self.body(address, 4)
        return int(line[0][3], 16) if line and line[0][2] == "j" else None

    def names(self, address):
        """{(name, offset)} of every symbol whose extent covers address."""
        found = {(name, 0) for name in self.exact.get(address, ())}
        i = bisect.bisect_right(self.starts, address)
        for start, size, name in reversed(self.sized[max(0, i - 8):i]):
            if start <= address < start + size:
                found.add((name, address - start))
        return found

    def is_address(self, n):
        if DRAM[0] <= n < DRAM[1] or ROM_RODATA[0] <= n < ROM_RODATA[1] or ROM_TEXT[0] <= n < ROM_TEXT[1]:
            return True
        return self.is_image and any(lo <= n < hi for lo, hi in IMAGE_RANGES)

    def in_rom(self, n):
        return ROM_DRAM[0] <= n < ROM_DRAM[1] or ROM_RODATA[0] <= n < ROM_RODATA[1] or ROM_TEXT[0] <= n < ROM_TEXT[1]

    def label(self, address):
        if self.rom is not None and self.in_rom(address):
            return self.rom.label(address)
        names = self.names(address)
        if names:
            sized = {n for _a, _s, n in self.sized[max(0, bisect.bisect_right(self.starts, address) - 8):
                                                 bisect.bisect_right(self.starts, address)]}
            name, offset = min(names, key=lambda n: (n[0] not in sized, n[1], n[0].startswith("_"), n[0]))
            return name + (f"+{offset}" if offset else "")
        text = self.string(address)
        if text is not None:
            return "str:" + json.dumps(text)
        section = self.elf.section_at(address)
        prefix = "image" if self.is_image and not self.in_rom(address) else "rom"
        return f"{prefix}:0x{address:08x}" + (f"({section['name']})" if section else "")

    def string(self, address):
        section = self.elf.section_at(address)
        if section is None or section["flags"] & 1 or section["type"] == 8:  # writable, or .bss
            return None
        return c_string(self.elf.read(address, min(96, section["addr"] + section["size"] - address)) or b"")

    def section_of(self, address):
        section = (self.rom if self.rom is not None and self.in_rom(address) else self).elf.section_at(address)
        return section["name"] if section else None


def script_bindings(directory, scripts=ROM_SCRIPTS):
    """{name: address} for every hard or PROVIDEd assignment in IDF's ROM scripts."""
    found = {}
    pattern = re.compile(r"^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)\s*\)?\s*;")
    for script in scripts:
        path = Path(directory) / script
        if path.exists():
            for line in path.read_text().splitlines():
                m = pattern.match(line)
                if m:
                    found.setdefault(m[1], int(m[2], 16))
    return found


class Member:
    """One archive member: its disassembly by section, symbols and relocations."""

    def __init__(self, archive, name, data, workdir):
        self.archive, self.name, self.elf = archive, name, Elf(data)
        path = Path(workdir) / f"{archive}.{name}"
        path.write_bytes(data)
        self.code = parse_objdump(objdump(path))
        self.relocs = {}
        for index, entries in self.elf.relocs.items():
            table = defaultdict(list)
            for offset, kind, symbol, addend in entries:
                table[offset].append((kind, self.elf.symbols[symbol], addend))
            self.relocs[self.elf.sections[index]["name"]] = table
        self.functions, self.objects = {}, defaultdict(list)
        for s in self.elf.symbols:
            if s["shndx"] in (0, 0xFFF1) or s["shndx"] >= len(self.elf.sections) or not s["name"]:
                continue
            if s["type"] == 2:
                self.functions.setdefault(s["name"], (self.elf.sections[s["shndx"]]["name"], s["value"], s["size"]))
            elif s["type"] == 1 and not s["name"].startswith((".L", "$")):
                self.objects[s["shndx"]].append(s)

    def body(self, section, offset, size):
        return [line for line in self.code.get(section, ()) if offset <= line[0] < offset + size]

    def function_at(self, section, offset):
        for name, (sec, off, size) in self.functions.items():
            if sec == section and off == offset:
                return name, size
        return None, 0

    def is_address(self, _n):
        return False

    def describe(self, symbol, addend):
        """(key, info) for `symbol+addend`: strings by contents, objects by name, where known."""
        name = symbol["name"]
        if symbol["shndx"] in (0, 0xFFF1) or symbol["shndx"] >= len(self.elf.sections):
            return name + (f"+{addend}" if addend else ""), dict(defined="extern", name=name)
        section = self.elf.sections[symbol["shndx"]]
        position = symbol["value"] + addend
        if section["flags"] & 0x30 or ".str" in section["name"]:  # SHF_MERGE | SHF_STRINGS
            data = self.elf.bytes_of(section)
            text = c_string(data[position:position + 96])
            if text is not None:
                return "str:" + json.dumps(text), dict(defined="string")
        best = None
        for obj in self.objects.get(symbol["shndx"], ()):
            if obj["value"] <= position < obj["value"] + max(obj["size"], 1):
                if best is None or obj["bind"] > best["bind"]:
                    best = obj
        info = dict(section=section["name"], writable=bool(section["flags"] & 1))
        if best is not None:
            offset = position - best["value"]
            info.update(defined="global" if best["bind"] else "static", name=best["name"])
            prefix = "" if best["bind"] else "static:"
            return prefix + best["name"] + (f"+{offset}" if offset else ""), info
        if symbol["type"] != 3 and symbol["bind"]:
            info.update(defined="global", name=name)
            return name + (f"+{addend}" if addend else ""), info
        info.update(defined="static", name=f"{section['name']}")
        return f"static:{section['name']}+{position}", info


# ---------------------------------------------------------------- normalised functions

class Function:
    """A normalised body: `ins` (dicts from canon, plus `key`: the symbolic operand), `events`
    (what the dataflow resolved) and `feat` (the feature multisets)."""

    def __init__(self, name, lines, start, size, world, relocs=None):
        self.name, self.start, self.size, self.world = name, start, size, world
        self.linked = isinstance(world, Linked)
        self.ins, self.unknown_ops = [], Counter()
        relocs = relocs or {}
        kinds = {R_CALL: "call", R_CALL_PLT: "call", R_HI20: "hi", R_PCREL_HI20: "hi", R_LO12_I: "lo", R_LO12_S: "lo",
                 R_PCREL_LO12_I: "pclo", R_PCREL_LO12_S: "pclo", R_BRANCH: "br", R_JAL: "br", R_RVC_BRANCH: "br",
                 R_RVC_JUMP: "br"}
        pending = None
        for offset, length, mnemonic, operands in lines:
            try:
                d = canon(mnemonic, operands)
            except (ValueError, IndexError, TypeError):
                d = dict(op=mnemonic, rd=None, rs1=None, rs2=None, imm=None, target=None, raw=operands)
            d.update(offset=offset, size=length, rel=None)
            for kind, symbol, addend in relocs.get(offset, ()):
                if kind in kinds:
                    d["rel"] = (kinds[kind], symbol, addend)
            if pending is not None:  # auipc + jalr with R_RISCV_CALL -> one call
                if d["op"] == "jalr":
                    pending.update(op="tail" if d["rd"] == "zero" else "call", size=pending["size"] + length,
                                   callee=pending["rel"][1]["name"], rd=None, imm=None)
                    self.ins.append(pending)
                    pending = None
                    continue
                self.ins.append(pending)
                pending = None
            if d["op"] == "auipc" and d["rel"] and d["rel"][0] == "call":
                pending = d
                continue
            self.ins.append(d)
        if pending is not None:
            self.ins.append(pending)
        index = {d["offset"]: i for i, d in enumerate(self.ins)}
        end = start + size
        for d in self.ins:
            if d["op"] == "jal":
                target = d["target"]
                if d["rel"] and d["rel"][0] == "br":
                    symbol = d["rel"][1]
                    if symbol["shndx"] in (0, 0xFFF1) or symbol["type"] == 2:
                        d.update(op="tail" if d["rd"] == "zero" else "call", callee=symbol["name"], target=None)
                        continue
                    target = symbol["value"] + d["rel"][2]
                if d["rd"] == "zero" and start <= target < end and target in index:
                    d.update(op="jump", goto=index[target])
                else:
                    callee = world.label(target) if self.linked else f"0x{target:x}"
                    d.update(op="tail" if d["rd"] == "zero" else "call", callee=callee)
            elif d["op"] in BRANCHES:
                target = d["target"]
                if d["rel"] and d["rel"][0] == "br":
                    target = d["rel"][1]["value"] + d["rel"][2]
                d["goto"] = index.get(target, -1)
        self.analyse()

    # ---- abstract values: ("c", n) constant; ("hi", sym, add); ("a", sym, add) address of a
    # symbol; ("d", base, off) the pointer stored at address `base`, plus off; ("ix", base) base
    # plus something unknown.

    def key_of(self, value):
        """A printable name for an abstract value that is an address, or None."""
        if value is None:
            return None
        if value[0] == "a":
            return self.world.describe(value[1], value[2])[0]
        if value[0] == "c":
            n = value[1] & 0xFFFFFFFF
            if MMIO[0] <= n < MMIO[1]:
                return f"mmio:0x{n:08x}"
            return self.world.label(n) if self.linked and self.world.is_address(n) else None
        if value[0] == "d":
            inner = self.key_of(value[1])
            return f"[{inner}]" + (f"+{value[2]}" if value[2] else "") if inner else None
        if value[0] == "ix":
            inner = self.key_of(value[1])
            return f"{inner}[?]" if inner else None
        return None

    @staticmethod
    def base_of(value):
        """The absolute address under an abstract value (linked code), or None."""
        while value is not None and value[0] in ("d", "ix"):
            value = value[1]
        return value[1] & 0xFFFFFFFF if value is not None and value[0] == "c" else None

    @staticmethod
    def plus(value, imm):
        if value is None:
            return None
        if value[0] == "c":
            return ("c", (value[1] + imm) & 0xFFFFFFFF)
        if value[0] in ("a", "d"):
            return (value[0], value[1], value[2] + imm)
        return None

    def argument(self, value):
        if value is None:
            return None
        if value[0] == "c" and not (self.linked and self.world.is_address(value[1])):
            return value[1] - (1 << 32) if value[1] & 0x80000000 else value[1]
        return self.key_of(value)

    def step(self, d, state, events=None, i=None):
        op, rd, rs1 = d["op"], d.get("rd"), d.get("rs1")
        get = lambda r: ("c", 0) if r == "zero" else state.get(r)
        rel = d.get("rel")
        result = None
        if op in ("call", "tail"):
            if events is not None:
                events.append((i, op, d["callee"], tuple(self.argument(state.get(r)) for r in ARGS)))
            for r in CALLER_SAVED:
                state.pop(r, None)
            return
        if op == "lui":
            result = ("hi", rel[1], rel[2]) if rel else ("c", (d["imm"] << 12) & 0xFFFFFFFF)
        elif op == "auipc":
            if rel:
                result = ("hi", rel[1], rel[2])
            elif self.linked:
                result = ("c", (d["offset"] + (d["imm"] << 12)) & 0xFFFFFFFF)
        elif op == "addi":
            base = get(rs1)
            if rel and rel[0] == "lo":
                result = ("a", rel[1], rel[2])
            elif rel and rel[0] == "pclo" and base and base[0] == "hi":
                result = ("a", base[1], base[2])
            elif base and base[0] in ("c", "a", "d"):
                result = self.plus(base, d["imm"])
            elif base and d["imm"] == 0:
                result = base
            if events is not None and result and rs1 != "zero" and result[0] in ("a", "c") and (
                    rel or (base and base[0] == "c" and d["imm"])):
                key = self.key_of(result)
                if key:
                    events.append((i, "addr", 0, key, self.base_of(result)))
                    d["key"] = key
        elif op in WIDTH:
            base = get(rs1)
            address = None
            if rel and rel[0] == "lo":
                address = ("a", rel[1], rel[2])
            elif rel and rel[0] == "pclo" and base and base[0] == "hi":
                address = ("a", base[1], base[2])
            elif base and base[0] in ("c", "a", "d"):
                address = self.plus(base, d["imm"])
            kind = "load" if op[0] == "l" else "store"
            key = self.key_of(address) if address else None
            if key is None and base and base[0] == "ix":
                inner = self.key_of(base)
                key = f"{inner}+{d['imm']}" if inner and d["imm"] else inner
            if events is not None:
                if key:
                    events.append((i, kind, WIDTH[op], key, self.base_of(address if address else base)))
                    d["key"] = key
                elif rs1 not in ("sp", "zero"):
                    events.append((i, kind + "@", WIDTH[op], d["imm"]))
            if kind == "load" and address and key and op == "lw" and depth(address) < 3:
                result = ("d", address, 0)
        elif op == "jalr":
            target = get(rs1)
            if events is not None and not (rs1 == "ra" and rd == "zero"):
                args = tuple(self.argument(state.get(r)) for r in ARGS)
                if target and target[0] == "c" and self.linked:
                    key = self.world.label((target[1] + d["imm"]) & 0xFFFFFFFF)
                    events.append((i, "call" if rd != "zero" else "tail", key, args))
                else:
                    key = self.key_of(target) if target else None
                    events.append((i, "icall" if rd != "zero" else "ijump", key or "?", args))
                d["key"] = key
            if rd != "zero":
                for r in CALLER_SAVED:
                    state.pop(r, None)
            return
        elif op == "add":
            a, b = get(rs1), get(d.get("rs2"))
            # A table offset above 2047 is commonly materialised with LUI, added to the loaded
            # table pointer, then adjusted by the load's negative 12-bit immediate.  Preserve that
            # known offset; treating every pointer add as an unknown index collapses distinct high
            # slots to the same `?` callee.
            for pointer, constant in ((a, b), (b, a)):
                if (pointer and pointer[0] in ("a", "d") and constant and constant[0] == "c"
                        and not self.key_of(constant)):
                    result = self.plus(pointer, constant[1])
                    break
            if result is None:
                for x in (a, b):
                    if x and (x[0] in ("a", "d") or (x[0] == "c" and self.key_of(x))):
                        result = ("ix", x)
                        break
                    if x and x[0] == "ix":
                        result = x
                        break
        if rd and rd != "zero":
            if result is None:
                state.pop(rd, None)
            else:
                state[rd] = result

    def analyse(self):
        n = len(self.ins)
        leaders = {0}
        for i, d in enumerate(self.ins):
            if d.get("goto", -1) >= 0:
                leaders.add(d["goto"])
            if d["op"] in BRANCHES or d["op"] in ("jump", "tail") or (d["op"] == "jalr" and d["rd"] == "zero"):
                if i + 1 < n:
                    leaders.add(i + 1)
        order = sorted(leaders)
        block_end = {b: (order[k + 1] if k + 1 < len(order) else n) for k, b in enumerate(order)}
        entry = {0: {}} if n else {}
        work = [0] if n else []
        dispatch = None   # what is known where a jump table is entered
        while True:
            while work:
                b = work.pop()
                state = dict(entry[b])
                last = None
                for i in range(b, block_end[b]):
                    last = self.ins[i]
                    self.step(last, state)
                if last["op"] in BRANCHES:
                    succ = [last["goto"], block_end[b]]
                elif last["op"] == "jump":
                    succ = [last["goto"]]
                elif last["op"] == "tail" or (last["op"] == "jalr" and last["rd"] == "zero"):
                    succ = []
                    if last["op"] == "jalr" and last["rs1"] != "ra":
                        dispatch = dict(state) if dispatch is None else {
                            r: v for r, v in dispatch.items() if state.get(r) == v}
                else:
                    succ = [block_end[b]]
                for s in succ:
                    if s < 0 or s >= n:
                        continue
                    if s not in entry:
                        entry[s] = dict(state)
                        work.append(s)
                    else:
                        merged = {r: v for r, v in entry[s].items() if state.get(r) == v}
                        if merged != entry[s]:
                            entry[s] = merged
                            work.append(s)
            missing = [b for b in order if b not in entry]
            if not missing:
                break
            for b in missing:  # blocks only a jump table reaches: what every dispatch site knows
                entry[b] = dict(dispatch or {})
                work.append(b)
        events = []
        for b in order:
            state = dict(entry.get(b, {}))
            for i in range(b, block_end[b]):
                self.step(self.ins[i], state, events, i)
        self.events = events
        self.features()

    def features(self):
        calls, refs, mem, consts, ops, asserts = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
        lines = Counter()
        for event in self.events:
            kind = event[1]
            if kind in ("call", "tail", "icall", "ijump"):
                calls[(kind, event[2])] += 1
                source = next((a for a in event[3] if isinstance(a, str) and SOURCE_FILE.match(a)), None)
                if source:
                    asserts[(event[2], source)] += 1
                    for a in event[3]:
                        if isinstance(a, int):
                            lines[a & 0xFFFFFFFF] += 1
            elif kind in ("addr", "load", "store"):
                refs[(kind, event[2], event[3])] += 1
            else:
                mem[(kind[:-1], event[2], event[3])] += 1
        frame, consumed = 0, set()
        for i, d in enumerate(self.ins):
            op = d["op"]
            if op == "addi" and d["rd"] == "sp" and d["rs1"] == "sp":
                frame = min(frame, d["imm"])
            elif op == "addi" and d["rs1"] == "zero" and d["rd"] != "zero":
                consts[d["imm"] & 0xFFFFFFFF] += 1
            elif op == "lui" and not d.get("rel"):
                value = (d["imm"] << 12) & 0xFFFFFFFF
                nxt = self.ins[i + 1] if i + 1 < len(self.ins) else None
                if not (self.linked and address_hi(value, self.world.is_image)):
                    if nxt and nxt["op"] == "addi" and nxt["rs1"] == d["rd"] and not nxt.get("rel"):
                        value = (value + nxt["imm"]) & 0xFFFFFFFF
                        consumed.add(i + 1)
                    consts[value] += 1
            elif op in ("andi", "ori", "xori", "slti", "sltiu", "slli", "srli", "srai") or (
                    op == "addi" and i not in consumed and "key" not in d and not d.get("rel")
                    and d["rs1"] not in ("sp", "zero") and d["imm"]):
                ops[f"{op} {d['imm']}"] += 1
            elif op in ("mul", "mulh", "mulhu", "mulhsu", "div", "divu", "rem", "remu", "ecall", "ebreak", "mret",
                        "wfi") or op.startswith("csr"):
                ops[op] += 1
            if "raw" in d and op != "unimp":
                self.unknown_ops[op] += 1
        consts.pop(0, None)
        self.assert_lines = lines
        self.feat = dict(calls=calls, refs=refs, mem=mem, consts=consts - lines, ops=ops, asserts=asserts,
                         frame=-frame)

    # ---- comparison forms

    def stream(self):
        """[(text, key)]: each instruction with its symbolic operand lifted out."""
        out = []
        for d in self.ins:
            op = d["op"]
            if op in ("call", "tail"):
                out.append((op, d["callee"]))
            elif op == "jump":
                out.append((f"jump @{d['goto']}", None))
            elif op in BRANCHES:
                out.append((f"{op} {d['rs1']},{d['rs2']},@{d['goto']}", None))
            elif op == "lui":
                value = (d["imm"] << 12) & 0xFFFFFFFF
                address = d.get("rel") or (self.linked and address_hi(value, self.world.is_image))
                out.append((f"lui {d['rd']},%hi" if address else f"lui {d['rd']},{value:#x}", None))
            elif "key" in d and op != "jalr":
                regs = ",".join(str(d[r]) for r in ("rd", "rs2", "rs1") if d.get(r))
                out.append((f"{op} {regs},%lo", d["key"]))
            elif "raw" in d:
                out.append((f"{op} {d['raw']}", None))
            else:
                regs = ",".join(str(d[r]) for r in ("rd", "rs2", "rs1") if d.get(r))
                out.append((f"{op} {regs}" + (f",{d['imm']}" if d.get("imm") is not None else ""), d.get("key")))
        return out

    def listing(self):
        return [f"{d['offset'] - self.start:4x}: {text}" + (f"   <{key}>" if key else "")
                for d, (text, key) in zip(self.ins, self.stream())]


def depth(value):
    return 1 + depth(value[1]) if value and value[0] == "d" else 0


# ---------------------------------------------------------------- normalising keys

class Folds:
    """The designed indirections: ROM pointer slots and RAM function-table slots."""

    def __init__(self, pointers=None, slots=None):
        self.pointers = pointers or {}   # "g_pm_ptr" -> "g_pm"
        self.slots = slots or {}         # ("pp_wdev_funcs", 8) -> "rcUpdateTxDone"

    @classmethod
    def load(cls):
        pointers = {}
        for relative in POINTER_INITS:
            path = ROOT / relative
            if path.exists():
                for m in re.finditer(r"^\s*(\w+)\s*=\s*&?(\w+)\s*;", path.read_text(), re.M):
                    if not m[2].isdigit() and m[1] != m[2]:
                        pointers[m[1]] = m[2]
        pointers.pop("pTxRx", None)       # both copies go through pTxRx
        pointers.pop("s_net80211_data_init", None)
        slots = {}
        if TABLES.exists():
            for table in json.loads(TABLES.read_text())["tables"]:
                symbol = table["pointer_symbol"]
                for slot in table.get("slots") or ():
                    if slot.get("retail_target"):
                        slots[(ALIASES.get(symbol, symbol), int(slot["offset"], 16))] = slot["retail_target"]
        return cls(pointers, slots)

    def key(self, key):
        """A data key with `?` marks dropped, aliases applied and pointer slots folded."""
        key = re.sub(r"\?(?=$|[\]\[+])", "", key)
        for old, new in ALIASES.items():
            key = re.sub(rf"\b{old}\b", new, key)
        previous = None
        while previous != key:
            previous = key
            key = re.sub(r"\[(\w+)\]", lambda m: self.pointers.get(m[1], m[0]), key)
            key = re.sub(r"\+(\d+)\+(\d+)", lambda m: f"+{int(m[1]) + int(m[2])}", key)
        return re.sub(r"\+0(?=$|\])", "", key)

    def callee(self, kind, key):
        """(name, slot): a table-slot call becomes a call of the function retail stores there."""
        if key == "?":
            return "?", None
        key = self.key(key)
        m = re.fullmatch(r"\[\[(\w+)\](?:\+(\d+))?\]", key)
        if kind in ("icall", "ijump") and m:
            name = self.slots.get((m[1], int(m[2] or 0)))
            if name:
                return name, f"{m[1]}+{int(m[2] or 0)}"
            return key, None
        return re.sub(r"^__call_", "", key), None

    def is_table(self, key):
        m = re.match(r"\[*(\w+)", key)
        return bool(m) and any(table == m[1] for table, _ in self.slots)


def normalise(fn, folds):
    """The comparable features of a Function: counters of plain strings."""
    calls, via = Counter(), {}
    for (kind, key), n in fn.feat["calls"].items():
        name, slot = folds.callee(kind, key)
        if slot:
            via[name] = slot
        calls[name] += n
    refs = Counter()
    for (kind, width, key), n in fn.feat["refs"].items():
        key = folds.key(key)
        if folds.is_table(key):
            continue   # table and slot loads: the calls carry them
        if kind == "load" and width == 4 and key in fn_pointers(fn, folds):
            continue   # loading a folded pointer slot is the archive's `addr OBJECT`
        refs[f"addr {key}" if kind == "addr" else f"{kind}{width} {key}"] += n
    asserts = Counter()
    for (callee, source), n in fn.feat["asserts"].items():
        asserts[f"{folds.callee('icall', callee)[0]} {source[4:]}"] += n
    mem = Counter({f"{kind}{width} {offset}": n for (kind, width, offset), n in fn.feat["mem"].items()})
    return dict(calls=calls, refs=refs, mem=mem, consts=Counter(fn.feat["consts"]), ops=Counter(fn.feat["ops"]),
                asserts=asserts, via=via, lines=fn.assert_lines)


def fn_pointers(fn, folds):
    return set(folds.pointers) if fn.linked else set()


def objects(counter):
    """The data objects a refs counter names: keys without access kind, index or offset."""
    out = set()
    for item in counter:
        key = item.split(" ", 1)[1]
        if key.startswith("str:"):
            out.add(key)
            continue
        key = re.sub(r"^static:", "", key)
        key = re.sub(r"\[\?\]", "", key)
        out.add(re.sub(r"\+\d+(?=$|\])", "", key))
    return out


def render(counter):
    return [f"{n} x {k}" if n > 1 else str(k) for k, n in sorted(counter.items(), key=lambda kv: str(kv[0]))]


def compare(rom, archive, folds):
    """The class of a pair and what differs. rom, archive: Function."""
    out = dict(rom_size=rom.size, archive_size=archive.size, rom_insns=len(rom.ins), archive_insns=len(archive.ins))
    r, a = normalise(rom, folds), normalise(archive, folds)
    if r["via"] or a["via"]:
        out["via_slot"] = {"rom": r["via"], "archive": a["via"]}
    rs, as_ = rom.stream(), archive.stream()
    if len(rs) == len(as_) and all(x[0] == y[0] for x, y in zip(rs, as_)):
        pairs = {(y[1], x[1]) for x, y in zip(rs, as_) if x[1] or y[1]}
        if all(x and y and folds.key(x) == folds.key(y) for x, y in pairs):
            out["class"] = "identical"
            return out
    diff, strong = {}, []
    for name in ("calls", "asserts", "refs", "mem", "consts", "ops"):
        only_a, only_r = a[name] - r[name], r[name] - a[name]
        if only_a or only_r:
            diff[name] = {"archive_only": render(only_a), "rom_only": render(only_r)}
    sets = {
        "calls": (set(a["calls"]), set(r["calls"])),
        "asserts": (set(a["asserts"]), set(r["asserts"])),
        "data": (objects(a["refs"]), objects(r["refs"])),
        "offsets": ({k.split(" ")[1] for k in a["mem"]}, {k.split(" ")[1] for k in r["mem"]}),
    }
    for name, (sa, sr) in sets.items():
        if sa != sr:
            strong.append(name)
            out.setdefault("sets", {})[name] = {"archive_only": sorted(sa - sr), "rom_only": sorted(sr - sa)}
    if (rom.size <= STUB_BYTES) != (archive.size <= STUB_BYTES):
        out["class"] = "placeholder"
    elif strong:
        out["class"] = "differs"
    elif diff:
        out["class"] = "similar"
    else:
        out["class"] = "equivalent"
    if r["lines"] != a["lines"] and sum(r["lines"].values()) == sum(a["lines"].values()):
        out["assert_lines"] = {"rom": sorted(r["lines"].elements()), "archive": sorted(a["lines"].elements())}
    if rom.feat["frame"] != archive.feat["frame"]:
        out["frame"] = {"rom": rom.feat["frame"], "archive": archive.feat["frame"]}
    if diff:
        out["diff"] = diff
    return out


# ---------------------------------------------------------------- data: whose instance

def private_rom_data(fn, rom, folds):
    """{object: {section, kinds}}: ROM-private data a linked body touches (not `.interface` slots)."""
    found = {}
    for event in fn.events:
        if event[1] not in ("addr", "load", "store") or event[4] is None:
            continue
        key, address = event[3], event[4]
        if key.startswith("str:") or not (ROM_DRAM[0] <= address < ROM_DRAM[1]
                                          or ROM_RODATA[0] <= address < ROM_RODATA[1]):
            continue
        section = rom.section_of(address) or "?"
        if ".interface" in section:
            continue
        name = re.sub(r"\+\d+$", "", rom.label(address))
        entry = found.setdefault(name, dict(section=section, kinds=set()))
        entry["kinds"].add(event[1] if not key.startswith("[") else "through")
    return found


def archive_data(fn, scripts):
    """The data objects the archive copy names and where a link puts each."""
    out = {}
    for d in fn.ins:
        rel = d.get("rel")
        if not rel or rel[0] not in ("hi", "lo"):
            continue
        key, info = fn.world.describe(rel[1], rel[2])
        if info["defined"] == "string":
            continue
        name = info["name"]
        row = dict(defined=info["defined"])
        if info["defined"] != "static" and name in scripts:
            row.update(resolves="rom_script", address=f"0x{scripts[name]:08x}")
        else:
            row.update(resolves="image")
        for field in ("section", "writable"):
            if field in info:
                row[field] = info[field]
        out.setdefault(name, row)
    return out


# ---------------------------------------------------------------- reach: who runs which copy

def call_map(world, folds):
    """{callee: {caller: {"direct", "slot"}}} over a linked world's own functions. A slot call is
    named after the function retail stores in the slot."""
    out = defaultdict(lambda: defaultdict(set))
    for address, (name, size) in sorted(world.functions.items()):
        if world.rom is not None and world.in_rom(address):
            continue
        fn = Function(name, world.body(address, size), address, size, world)
        for event in fn.events:
            if event[1] in ("call", "tail", "icall", "ijump"):
                callee, slot = folds.callee(event[1], event[2])
                out[callee][name].add("slot" if slot else "direct")
    return out


def word_map(world):
    """{word: [where]} for the code addresses stored in a linked world's data sections."""
    out = defaultdict(list)
    for section in world.elf.sections:
        if section["type"] != 1 or not section["addr"] or section["flags"] & 4 or section["size"] < 4:
            continue
        if world.rom is not None and world.in_rom(section["addr"]):
            continue
        data = world.elf.bytes_of(section)
        for offset in range(0, len(data) - 3, 4):
            word, = struct.unpack_from("<I", data, offset)
            if ROM_TEXT[0] <= word < ROM_TEXT[1] or any(lo <= word < hi for lo, hi in IMAGE_RANGES[1:]):
                out[word].append(world.label(section["addr"] + offset))
    return out


def reach_of(name, rom_address, rom_body, c_addresses, maps):
    """Who calls a body, and which tables hold its address, in ROM and in each image."""
    out = {}
    callers = maps["rom_calls"].get(name, {})
    for kind in ("direct", "slot"):
        found = sorted(c for c, kinds in callers.items() if kind in kinds and c != name)
        if found:
            out[f"rom_{kind}"] = found
    tables = sorted(set(maps["rom_words"].get(rom_body, [])) | set(maps["rom_words"].get(rom_address, [])))
    if tables:
        out["rom_tables"] = tables
    for label, calls, words in maps["images"]:
        entry = {}
        callers = calls.get(name, {})
        for kind in ("direct", "slot"):
            found = sorted(c for c, kinds in callers.items() if kind in kinds and c != name)
            if found:
                entry[kind] = found
        if label in c_addresses and words.get(c_addresses[label]):
            entry["tables"] = sorted(set(words[c_addresses[label]]))
        if words.get(rom_address):
            entry["tables_still_rom"] = sorted(set(words[rom_address]))
        if entry:
            out[label] = entry
    return out


# ---------------------------------------------------------------- the audit

def find_rom_elf():
    found = sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/esp32c3_rev3_rom.elf"))
    if not found:
        raise SystemExit("no esp32c3_rev3_rom.elf under ~/.espressif/tools/esp-rom-elfs")
    return found[-1]


def ld_dir():
    return Path(os.environ["IDF_PATH"]) / "components/esp_rom/esp32c3/ld"


def pinned_archives():
    """{archive name: (path, sha256)} for the pinned archives (the first of each name)."""
    out = {}
    for line in PINS.read_text().splitlines():
        digest, relative = line.split()
        out.setdefault(Path(relative).name, (Path(os.environ["IDF_PATH"]) / relative, digest))
    return out


class Archives:
    def __init__(self, workdir):
        self.workdir, self.pins, self.raw, self.members = workdir, pinned_archives(), {}, {}

    def member(self, archive, name):
        if (archive, name) not in self.members:
            if archive not in self.raw:
                self.raw[archive] = read_ar(self.pins[archive][0])
            self.members[(archive, name)] = Member(archive, name, self.raw[archive][name], self.workdir)
        return self.members[(archive, name)]


def load_rows():
    ledger = json.loads(LEDGER.read_text())["entries"]
    stub_keys = {row["key"] for row in json.loads(STUBS.read_text())["bodies"]}
    rows = []
    for path in (BODIES, BT_BODIES):
        for row in json.loads(path.read_text())["bodies"]:
            entry = ledger[row["symbol"]]
            rows.append(dict(row, offset=entry.get("offset", 0),
                             bound="stub" if row["symbol"] in stub_keys else "rom",
                             board_reached=bool(entry.get("board_reached"))))
    return rows


def rom_function(rom, name, address):
    body = rom.follow(address)
    if body is None or body not in rom.functions:
        return None
    return Function(name, rom.body(body, rom.functions[body][1]), body, rom.functions[body][1], rom)


def archive_function(archives, row):
    member = archives.member(row["archive"], row["member"])
    name, size = member.function_at(row["section"], row["offset"])
    if name is None:
        return None
    return Function(row["symbol"], member.body(row["section"], row["offset"], size), row["offset"], size,
                    member, member.relocs.get(row["section"], {}))


def image_function(image, name):
    address = image.by_name.get(name)
    if address is None or image.in_rom(address) or address not in image.functions:
        return None
    size = image.functions[address][1]
    return Function(name, image.body(address, size), address, size, image)


def setup(args):
    scripts = script_bindings(args.ld_dir or ld_dir())
    rom = Linked(args.rom_elf or find_rom_elf(), scripts)
    images = [(Path(p).name, Linked(p, rom=rom)) for p in (getattr(args, "image", None) or ())]
    return scripts, rom, images, Folds.load()


def audit(args):
    scripts, rom, images, folds = setup(args)
    rows = load_rows()
    if args.only:
        rows = [r for r in rows if r["symbol"] in args.only]
    maps = dict(rom_calls=call_map(rom, folds), rom_words=word_map(rom),
                images=[(label, call_map(image, folds), word_map(image)) for label, image in images])
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        archives = Archives(tmp)
        for row in rows:
            result = {k: row[k] for k in ("symbol", "archive", "member", "section", "rom_script", "rom_address",
                                          "table_init", "bound", "board_reached")}
            rom_fn = rom_function(rom, row["symbol"], int(row["rom_address"], 16))
            archive_fn = archive_function(archives, row)
            if archive_fn is None:
                result.update({"class": "uncompared", "why": "no archive symbol at the ledger's section and offset"})
            elif rom_fn is None:
                result.update({"class": "no_rom_code", "archive_size": archive_fn.size,
                               "why": "the bound address is not a ROM function or trampoline"})
            else:
                result["rom_body"] = f"0x{rom_fn.start:08x}"
                result.update(compare(rom_fn, archive_fn, folds))
                private = private_rom_data(rom_fn, rom, folds)
                if private:
                    result["rom_private"] = {k: dict(v, kinds=sorted(v["kinds"])) for k, v in sorted(private.items())}
                data = archive_data(archive_fn, scripts)
                if data:
                    result["archive_data"] = data
                c_addresses = {}
                for label, image in images:
                    c_fn = image_function(image, row["symbol"])
                    if c_fn is None:
                        continue
                    c_addresses[label] = c_fn.start
                    mine = private_rom_data(c_fn, rom, folds)
                    entry = dict(address=f"0x{c_fn.start:08x}", size=c_fn.size,
                                 kept=sorted(set(private) & set(mine)), left=sorted(set(private) - set(mine)),
                                 added=sorted(set(mine) - set(private)))
                    result.setdefault("c_copy", {})[label] = entry
                reach = reach_of(row["symbol"], int(row["rom_address"], 16), rom_fn.start, c_addresses, maps)
                if reach:
                    result["reach"] = reach
                unknown = rom_fn.unknown_ops + archive_fn.unknown_ops
                if unknown:
                    result["undecoded"] = dict(unknown)
            results.append(result)
    counts = Counter((r["archive"], r["class"]) for r in results)
    summary = {archive: {cls: counts[(archive, cls)] for a, cls in sorted(counts) if a == archive}
               for archive in sorted({a for a, _ in counts})}
    summary["all"] = dict(sorted(Counter(r["class"] for r in results).items()))
    document = {"generated_by": "tools/rom-override/rom_equiv.py audit", "rom_elf": Path(rom.path).name,
                "images": [label for label, _ in images], "count": len(results), "summary": summary,
                "pairs": results}
    if args.out:
        Path(args.out).write_text(json.dumps(document, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


def show(args):
    scripts, rom, images, folds = setup(args)
    rows = {r["symbol"]: r for r in load_rows()}
    with tempfile.TemporaryDirectory() as tmp:
        archives = Archives(tmp)
        for name in args.names:
            row = rows[name]
            rom_fn = rom_function(rom, name, int(row["rom_address"], 16))
            archive_fn = archive_function(archives, row)
            print(f"== {name}: ROM {rom_fn.size if rom_fn else '-'} B, "
                  f"{row['archive']}({row['member']}) {archive_fn.size if archive_fn else '-'} B")
            copies = [("ROM", rom_fn), ("archive", archive_fn)]
            copies += [(f"C in {label}", image_function(image, name)) for label, image in images]
            for title, fn in copies:
                print(f"-- {title}")
                if fn:
                    print("\n".join(fn.listing()))
            if rom_fn and archive_fn:
                print(json.dumps(compare(rom_fn, archive_fn, folds), indent=1))
    return 0


def rom_users(rom):
    """{key: {function: kinds}} over every ROM function: who touches which data, who calls whom."""
    table = defaultdict(lambda: defaultdict(set))
    for address, (name, size) in sorted(rom.functions.items()):
        fn = Function(name, rom.body(address, size), address, size, rom)
        for event in fn.events:
            if event[1] in ("addr", "load", "store"):
                table[event[3]][name].add(event[1])
            elif event[1] in ("call", "tail"):
                table["call:" + event[2]][name].add(event[1])
    return table


def users(args):
    _scripts, rom, _images, _folds = setup(args)
    table = rom_users(rom)
    for wanted in args.names:
        if wanted.startswith("0x"):
            wanted = rom.label(int(wanted, 16))
        base = re.escape(wanted)
        for key in sorted(table):
            if re.search(rf"(^|[\[:]){base}($|[+\]\[?])", key):
                print(key, {n: "".join(sorted(k[0] for k in kinds)) for n, kinds in sorted(table[key].items())})
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rom-elf", type=Path)
    parser.add_argument("--ld-dir", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("audit")
    a.add_argument("--out", type=Path)
    a.add_argument("--image", type=Path, action="append", help="an override image (repeatable): the C copies")
    a.add_argument("--only", nargs="*")
    s = sub.add_parser("show")
    s.add_argument("names", nargs="+")
    s.add_argument("--image", type=Path, action="append")
    u = sub.add_parser("users")
    u.add_argument("names", nargs="+")
    args = parser.parse_args(argv)
    return {"audit": audit, "show": show, "users": users}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
