#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33"]
# ///
"""Per-body string-literal audit of the reconstructed C against the pinned retail objects.

The RV32 oracles compare strings only where a case reaches the logging call, so a
format on a path no case drives (an error branch, an expired timer) can differ from
retail without failing any grade. The mesh_schedule.o sequence smoke found two such
bugs: a context prefix ending in a space ("%s,%d [XON]" where retail has
"%s,%d[XON]") and an empty format where retail logs "I (%d) %s: %s %u null args\\n".

For every ledger body of the selected archives this compiles the C source with the
verifier's flags (verify.py / verify_ble_mesh.py / verify_btdm_flash.py and the Wi-Fi
fixture verifiers, as regress.py assigns them), collects the strings the compiled
body references through relocations, collects the strings the retail member's body
(section and start offset from the ledger) references the same way, and reports the
difference in both directions.

What counts as a referenced string, on both sides alike:
  * a relocation from the body into a SHF_STRINGS section (.rodata.str1.*): the
    NUL-terminated bytes at symbol + addend, of any length (an empty "" counts);
  * a relocation into another data section whose object (the covering STT_OBJECT
    symbol, else the section) is exactly one printable NUL-terminated string, such as
    a C `static const char fmt[]` or a `__func__` array;
  * one level of indirection: a referenced object that is not a string (a table of
    pointers) contributes the strings its own relocations point at.

Comparison is by content only. That is the one normalisation that is provably
identical: the bytes the code passes are the same whatever section or symbol holds
them. A string present on one side only is a mismatch. When it is found instead in
a same-object function the other side's body calls directly (retail calls a local
helper that the C inlined, or the reverse) it is listed as "moved" for triage, not
dropped: whether the move is behaviour-preserving is for the triage to argue.

    python3 -B tools/string_audit.py --archive libmesh.a --output local/string-audit/libmesh.json
    python3 -B tools/string_audit.py --lane-d --output local/string-audit/lane-d.json -j 8
    python3 -B tools/string_audit.py --archive libmesh.a --key mesh_xon_process_expired --show
    python3 -B tools/string_audit.py --claude --output local/string-audit/claude.json -j 8

Exit status 1 when any body mismatches (or cannot be compiled or located).
"""
import argparse
import concurrent.futures
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from elftools.elf.constants import SH_FLAGS
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS = ROOT / "tools"
LEDGER = ANALYSIS / "replacements.json"
SHA_LIST = ANALYSIS / "c3-radio-archives.sha256"
LANE_D = ("libmesh.a", "libespnow.a", "libwapi.a", "libsmartconfig.a", "libopenthread_br.a",
          "libble_mesh.a", "log_compressed/libble_mesh.a")
BLE_MESH = ("libble_mesh.a", "log_compressed/libble_mesh.a")
# Claude's lanes (integration/TX, B, C). Ledger spellings vary: libnet80211.a bodies carry no
# "archive" (the ledger's top-level archive), libbttestmode/librftest and part of libbtdm_app
# use the IDF-relative path. entry_archive() maps every spelling to these names.
CLAUDE = ("libnet80211.a", "libpp.a", "libphy.a", "libcoexist.a", "libcore.a", "libbtbb.a",
          "librftest.a", "libbttestmode.a", "libbtdm_app.a", "libbtdm_app_flash.a")
ARCHIVES = LANE_D + CLAUDE
DEFAULT_ARCHIVE = "libnet80211.a"
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")
# The verifiers' compile flags (verify.py build(), verify_ble_mesh.py CC). -g is left out:
# it never changes code or data, only adds debug sections.
CFLAGS = ["-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding",
          "-fno-common", "-ffunction-sections", "-fdata-sections"]
# RISC-V relocation numbers (psABI; pyelftools 0.33 has no RISC-V table).
RELOC_NAMES = {1: "R_RISCV_32", 16: "R_RISCV_BRANCH", 17: "R_RISCV_JAL", 18: "R_RISCV_CALL",
               19: "R_RISCV_CALL_PLT", 23: "R_RISCV_PCREL_HI20", 24: "R_RISCV_PCREL_LO12_I",
               25: "R_RISCV_PCREL_LO12_S", 26: "R_RISCV_HI20", 27: "R_RISCV_LO12_I",
               28: "R_RISCV_LO12_S", 43: "R_RISCV_ALIGN", 44: "R_RISCV_RVC_BRANCH",
               45: "R_RISCV_RVC_JUMP", 51: "R_RISCV_RELAX"}
CALL_RELOCS = {"R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL"}
# Relocations that do not name the referenced object: the low half of a PC-relative pair
# points at its auipc label, RELAX/ALIGN are linker hints, branches target code.
SKIP_RELOCS = {"R_RISCV_PCREL_LO12_I", "R_RISCV_PCREL_LO12_S", "R_RISCV_RELAX", "R_RISCV_ALIGN",
               "R_RISCV_BRANCH", "R_RISCV_RVC_BRANCH", "R_RISCV_RVC_JUMP"}
NORMALISED = ("moved", "pooled")  # statuses that need triage reading, not a fix
UNAUDITED = ("board-only",)  # no verifier compiles the body: listed, not counted
PRINTABLE = set(range(32, 127)) | {9, 10, 13, 27}


def tool(name):
    return f"riscv32-esp-elf-{name}"


# ----------------------------------------------------------------------------------------
# ELF scanning


class Obj:
    """One relocatable object: symbols, relocations per target section, section data."""

    def __init__(self, data):
        self.elf = ELFFile(io.BytesIO(data))
        self.symtab = self.elf.get_section_by_name(".symtab")
        self.symbols = list(self.symtab.iter_symbols()) if self.symtab else []
        # Everything is read up front: the object is then shared read-only between threads.
        self.sections = list(self.elf.iter_sections())
        self.relocs = {}
        for section in self.sections:
            if isinstance(section, RelocationSection) and section["sh_info"]:
                self.relocs.setdefault(section["sh_info"], []).extend(section.iter_relocations())
        self._data = [b"" if sec["sh_type"] in ("SHT_NOBITS", "SHT_NULL") else sec.data() for sec in self.sections]

    def section(self, index):
        return self.sections[index]

    def data(self, index):
        return self._data[index]

    def functions(self):
        """Defined function symbols: (name, section index, value, size)."""
        out = []
        for sym in self.symbols:
            if sym["st_info"]["type"] == "STT_FUNC" and isinstance(sym["st_shndx"], int):
                out.append((sym.name, sym["st_shndx"], sym["st_value"], sym["st_size"],
                            sym["st_info"]["bind"] == "STB_LOCAL"))
        return out

    def function_extent(self, index, value, size):
        end = value + size if size else len(self.data(index))
        return index, value, end

    def object_extent(self, index, offset):
        """[start, end) of the STT_OBJECT covering offset in a section, else the section."""
        for sym in self.symbols:
            if (sym["st_shndx"] == index and sym["st_info"]["type"] == "STT_OBJECT"
                    and sym["st_value"] <= offset < sym["st_value"] + max(sym["st_size"], 1)):
                return sym["st_value"], sym["st_value"] + sym["st_size"], sym.name
        return 0, len(self.data(index)), None


def c_string_at(blob, offset):
    end = blob.find(b"\0", offset)
    return None if end < 0 else blob[offset:end]


def printable(text):
    return all(b in PRINTABLE for b in text)


def decode(text):
    return text.decode("latin-1")


def _target(obj, reloc):
    """(section index, offset, symbol) a data relocation points at, or None."""
    sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
    if sym is None or not isinstance(sym["st_shndx"], int) or sym["st_shndx"] == 0:
        return None
    index = sym["st_shndx"]
    sec = obj.section(index)
    if not sec["sh_flags"] & SH_FLAGS.SHF_ALLOC or sec["sh_flags"] & SH_FLAGS.SHF_EXECINSTR:
        return None
    if sec["sh_type"] == "SHT_NOBITS":
        return None
    return index, sym["st_value"] + reloc["r_addend"], sym


def data_key(raw):
    """Key for referenced bytes that are not printable text (a MAC constant, a byte table)."""
    return f"<data {raw.hex()}>"


def classify(obj, index, offset):
    """What one referenced address holds.

    ('string', text)  printable NUL-terminated bytes in a read-only section;
    ('sdata', key)    non-text bytes in a string section (retail keeps the broadcast MAC
                      "\xff\xff\xff\xff\xff\xff" as a merged string), keyed by data_key();
    ('data', key)     a read-only object that is neither text nor a table, keyed by its bytes;
    ('table', extent) an object holding relocations (a table of string pointers);
    None              writable data (a variable, not a literal) or nothing readable."""
    sec = obj.section(index)
    blob = obj.data(index)
    if offset >= len(blob):
        return None
    if sec["sh_flags"] & SH_FLAGS.SHF_WRITE:
        text = dram_string(obj, index)
        return ("string", text) if text is not None and offset == 0 else None
    if sec["sh_flags"] & SH_FLAGS.SHF_STRINGS:
        text = c_string_at(blob, offset)
        if text is None:
            return None
        return ("string", decode(text)) if printable(text) else ("sdata", data_key(text + b"\0"))
    if sec["sh_flags"] & SH_FLAGS.SHF_MERGE:
        # .rodata.cst4/.cst8/.cst16: merged numeric constants (a float such as 0.9f is
        # "fff?"), never text.
        size = sec["sh_entsize"] or 4
        return "data", data_key(blob[offset:offset + size])
    start, end, name = obj.object_extent(index, offset)
    if any(start <= r["r_offset"] < end for r in obj.relocs.get(index, ())):
        # Pointer or jump table: its unlinked words are zero, so test it before text.
        return "table", (start, end, name)
    text = c_string_at(blob[:end], offset)
    if any(b and b not in PRINTABLE for b in blob[start:end]):
        # A byte table (phy register rows, a gain table): bytes that happen to read as
        # "c" or " " up to a zero at the referenced offset are not a string.
        text = None
    if text is not None and printable(text) and (text or not any(blob[offset:end])):
        # Printable bytes up to a NUL: the string a log call or strcmp reads.
        pool = blob[start:end].rstrip(b"\0").split(b"\0")
        if len(pool) > 1 and all(printable(p) for p in pool):
            # A packed string pool (C that keeps retail's string addresses passes
            # pool + offset computed at run time): every string in it is reachable.
            return "pool", (decode(text), sorted({decode(p) for p in pool}))
        return "string", decode(text)
    return "data", data_key(blob[offset:end])


DRAM_STR = re.compile(r"\.dram1\.\d+$")


def dram_string(obj, index):
    """The text of an ESP-IDF DRAM_STR() literal section, else None.

    DRAM_STR(s) is `static const DRAM_ATTR char __c[] = s`: a local const array in its
    own `.dram1.<n>` section, which the section name makes writable (WA) although the
    object is const. libcoexist passes its coexist_printf formats this way. The bytes a
    call reads are the initial bytes when nothing can store to the array: the section
    holds exactly one printable NUL-terminated string (alignment NULs aside) and no
    relocations, no global symbol names it (no other member can reach it), and no
    relocation of this member stores through it (no R_RISCV_LO12_S, and no PC-relative
    reference whose low half could be a store)."""
    sec = obj.section(index)
    if not DRAM_STR.match(sec.name) or index in obj.relocs:
        return None
    blob = obj.data(index)
    body = blob.rstrip(b"\0")
    if not body or b"\0" in body or len(blob) == len(body) or not printable(body):
        return None
    for sym in obj.symbols:
        if sym["st_shndx"] == index and sym["st_info"]["bind"] != "STB_LOCAL":
            return None
    for relocs in obj.relocs.values():
        for reloc in relocs:
            sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
            if sym is not None and sym["st_shndx"] == index and _rtype(obj, reloc) in (
                    "R_RISCV_LO12_S", "R_RISCV_PCREL_HI20"):
                return None
    return decode(body)


def body_strings(obj, index, start, end):
    """Strings one body references and the same-object functions it calls directly.

    Returns ({key: sorted [how]}, [(section index, value)] callees, {data keys}). String
    keys are the text, or data_key() bytes for a non-text string-section entry; the data
    keys are other read-only objects, used only to match those string-section bytes."""
    found, data, pools = {}, set(), set()
    callees = []
    seen = set()

    def add(kind, key, how):
        if kind == "string" or kind == "sdata":
            found.setdefault(key, set()).add(how)
        elif kind == "data":
            data.add(key)
        elif kind == "pool":
            # The referenced string counts as referenced; the rest of the pool only
            # satisfies the other side's strings (see compare), never adds mismatches.
            text, members = key
            found.setdefault(text, set()).add(how)
            for member in members:
                pools.add(member)

    for reloc in obj.relocs.get(index, ()):
        if not start <= reloc["r_offset"] < end:
            continue
        rtype = _rtype(obj, reloc)
        sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
        if rtype in CALL_RELOCS:
            if sym is not None and isinstance(sym["st_shndx"], int) and sym["st_shndx"]:
                callees.append((sym["st_shndx"], sym["st_value"] + reloc["r_addend"]))
            continue
        if rtype in SKIP_RELOCS:
            continue
        target = _target(obj, reloc)
        if target is None:
            continue
        tindex, offset, _ = target
        if (tindex, offset) in seen:
            continue
        seen.add((tindex, offset))
        kind = classify(obj, tindex, offset)
        if kind is None:
            continue
        if kind[0] != "table":
            add(*kind, "direct")
            continue
        tstart, tend, tname = kind[1]
        for inner in obj.relocs.get(tindex, ()):
            if not tstart <= inner["r_offset"] < tend:
                continue
            ttarget = _target(obj, inner)
            if ttarget is None:
                continue
            ikind = classify(obj, ttarget[0], ttarget[1])
            if ikind and ikind[0] != "table":
                add(*ikind, f"table:{tname or obj.section(tindex).name}")
    return {k: sorted(v) for k, v in found.items()}, callees, data, pools


def named_objects(obj, index, start, end):
    """(extern names, {text: global object name}) one body references as data.

    The first set holds undefined data symbols (a C `extern const char SC_VERSION[]`);
    the map names each referenced string that lies in a global object of this member
    (retail reaches SC_VERSION through a section anchor). The same global object
    referenced by name on the other side holds the same bytes once linked."""
    externs, globals_ = set(), {}
    for reloc in obj.relocs.get(index, ()):
        if not start <= reloc["r_offset"] < end or _rtype(obj, reloc) in CALL_RELOCS | SKIP_RELOCS:
            continue
        sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
        if sym is None:
            continue
        if sym["st_shndx"] == "SHN_UNDEF" and sym.name:
            externs.add(sym.name)
            continue
        target = _target(obj, reloc)
        if target is None:
            continue
        kind = classify(obj, target[0], target[1])
        if not kind or kind[0] not in ("string", "sdata"):
            continue
        for gsym in obj.symbols:
            if (gsym["st_shndx"] == target[0] and gsym["st_info"]["type"] == "STT_OBJECT"
                    and gsym["st_info"]["bind"] != "STB_LOCAL"
                    and gsym["st_value"] <= target[1] < gsym["st_value"] + max(gsym["st_size"], 1)):
                globals_[kind[1]] = gsym.name
    return externs, globals_


def string_consumers(obj, index, start, end):
    """{text: {callee}}: the first direct call after each string reference in the body.

    A triage aid only (an argument is usually loaded just before its call): it tells a
    log format from an assert file name or a workflow name without reading the listing."""
    relocs = sorted((r for r in obj.relocs.get(index, ()) if start <= r["r_offset"] < end),
                    key=lambda r: r["r_offset"])
    calls = [(r["r_offset"], obj.symbols[r["r_info_sym"]].name) for r in relocs
             if _rtype(obj, r) in CALL_RELOCS]
    out = {}
    for reloc in relocs:
        if _rtype(obj, reloc) in CALL_RELOCS | SKIP_RELOCS:
            continue
        target = _target(obj, reloc)
        if target is None:
            continue
        kind = classify(obj, target[0], target[1])
        if not kind or kind[0] not in ("string", "sdata", "pool"):
            continue
        text = kind[1][0] if kind[0] == "pool" else kind[1]
        callee = next((name for offset, name in calls if offset > reloc["r_offset"]), "(none)")
        out.setdefault(text, set()).add(callee)
    return out


MEM_CALLS = {"memcpy", "memcmp", "memmove", "bcmp"}


def _a2_may_write(insn, size):
    """Whether one instruction may write a2 (x12); None for control flow (RV32IMC)."""
    if size == 4:
        opcode = insn & 0x7f
        if opcode in (0x63, 0x6f, 0x67, 0x73):  # branch, jal, jalr, system
            return None
        return opcode not in (0x23, 0x27, 0x0f) and (insn >> 7) & 0x1f == 12
    quadrant, funct3 = insn & 3, insn >> 13
    rd, rd_low, rd_mid = (insn >> 7) & 0x1f, ((insn >> 2) & 7) + 8, ((insn >> 7) & 7) + 8
    if quadrant == 0:  # c.addi4spn, c.lw (rd' in bits 4:2); the rest are stores
        return funct3 <= 3 and rd_low == 12
    if quadrant == 1:
        if funct3 in (1, 5, 6, 7):  # c.jal, c.j, c.beqz, c.bnez
            return None
        return rd_mid == 12 if funct3 == 4 else rd == 12
    if funct3 == 4:
        if (insn >> 2) & 0x1f == 0:  # c.jr, c.jalr, c.ebreak
            return None
        return rd == 12  # c.mv, c.add
    return funct3 <= 3 and rd == 12  # c.slli, c.lwsp (and float loads); the rest are stores


def _li_a2(insn, size):
    """The immediate of `li a2, imm` (c.li or addi a2, zero, imm), else None."""
    if size == 2 and insn & 3 == 1 and insn >> 13 == 2 and (insn >> 7) & 0x1f == 12:
        imm = ((insn >> 7) & 0x20) | ((insn >> 2) & 0x1f)
        return imm - 64 if imm & 0x20 else imm
    if size == 4 and insn & 0x7f == 0x13 and (insn >> 12) & 7 == 0 and (insn >> 7) & 0x1f == 12 \
            and (insn >> 15) & 0x1f == 0:
        imm = insn >> 20
        return imm - 4096 if imm & 0x800 else imm
    return None


def mem_lengths(obj, index, start, end, key):
    """Constant byte counts of the mem* calls that read the bytes classified as key.

    For each reference to key in the body: the first direct call after it must be
    memcpy/memcmp/memmove/bcmp, and a2 must be set by `li a2, n` in the straight-line
    code just before that call (no branch target, control flow or other possible write
    of a2 in between). Returns the set of n, or None when any reference does not fit."""
    blob = obj.data(index)
    relocs = sorted((r for r in obj.relocs.get(index, ()) if start <= r["r_offset"] < end),
                    key=lambda r: r["r_offset"])
    calls = [(r["r_offset"], obj.symbols[r["r_info_sym"]].name) for r in relocs if _rtype(obj, r) in CALL_RELOCS]
    targets = {obj.symbols[r["r_info_sym"]]["st_value"] + r["r_addend"] for r in relocs
               if _rtype(obj, r) in ("R_RISCV_BRANCH", "R_RISCV_RVC_BRANCH", "R_RISCV_RVC_JUMP", "R_RISCV_JAL")}
    insns, pos = [], start
    while pos < end:
        half = int.from_bytes(blob[pos:pos + 2], "little")
        size = 4 if half & 3 == 3 else 2
        insns.append((pos, int.from_bytes(blob[pos:pos + size], "little"), size))
        pos += size
    lengths, refs = set(), 0
    for reloc in relocs:
        if _rtype(obj, reloc) in CALL_RELOCS | SKIP_RELOCS:
            continue
        target = _target(obj, reloc)
        kind = classify(obj, *target[:2]) if target else None
        if not kind or kind[0] not in ("sdata", "data") or kind[1] != key:
            continue
        refs += 1
        call = next(((off, name) for off, name in calls if off > reloc["r_offset"]), None)
        if call is None or call[1] not in MEM_CALLS:
            return None
        n = None
        for off, insn, size in reversed([i for i in insns if i[0] < call[0]]):
            if off + size in targets:  # control can reach the call without this instruction
                break
            n = _li_a2(insn, size)
            if n is not None or _a2_may_write(insn, size) is not False:
                break
        if n is None:
            return None
        lengths.add(n)
    return lengths if refs else None


def _rtype(obj, reloc):
    return RELOC_NAMES.get(reloc["r_info_type"], str(reloc["r_info_type"]))


def callee_strings(obj, callees, depth=3, local_only=False, exclude=()):
    """Strings of same-object functions reached by direct calls, up to depth levels.

    local_only follows static (STB_LOCAL) functions only; exclude names sections whose
    function is a ledger body of its own (graded and audited separately)."""
    funcs = [f for f in obj.functions() if (f[4] or not local_only)
             and obj.section(f[1]).name not in exclude]
    out, seen, frontier = {}, set(), list(callees)
    for _ in range(depth):
        nxt = []
        for index, value in frontier:
            if (index, value) in seen:
                continue
            seen.add((index, value))
            match = next((f for f in funcs if f[1] == index and f[2] == value), None)
            if match is None:
                continue
            strings, more, _, _ = body_strings(obj, *obj.function_extent(index, value, match[3]))
            for text in strings:
                out.setdefault(text, set()).add(match[0])
            nxt.extend(more)
        frontier = nxt
    return out


def reachable_functions(obj, callees, depth=3):
    """Same-object functions reached by direct calls, up to depth levels (as callee_strings)."""
    funcs, seen, out, frontier = obj.functions(), set(), [], list(callees)
    for _ in range(depth):
        nxt = []
        for index, value in frontier:
            if (index, value) in seen:
                continue
            seen.add((index, value))
            match = next((f for f in funcs if f[1] == index and f[2] == value), None)
            if match is None:
                continue
            out.append(match)
            nxt.extend(body_strings(obj, *obj.function_extent(index, value, match[3]))[1])
        frontier = nxt
    return out


def retail_body(obj, section, offset):
    """(index, start, end, name) of the retail body at section+offset."""
    indices = [i for i, sec in enumerate(obj.sections) if sec.name == section]
    if not indices:
        return None
    for index in indices:
        for name, sindex, value, size, _ in obj.functions():
            if sindex == index and value == offset:
                return (*obj.function_extent(index, value, size), name)
    index = indices[0]
    return index, offset, len(obj.data(index)), None


def c_body(obj, names):
    funcs = obj.functions()
    for name in names:
        for fname, index, value, size, _ in funcs:
            if fname == name:
                return (*obj.function_extent(index, value, size), fname)
    return None


# ----------------------------------------------------------------------------------------
# Ledger, archives, compilation


def archive_paths():
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
    out = {}
    for line in SHA_LIST.read_text().splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        rel = parts[1]
        name = "log_compressed/libble_mesh.a" if "log_compressed/libble_mesh.a" in rel else Path(rel).name
        out[name] = (idf / rel, parts[0])
    return out


def archive_name(spelling):
    """Canonical archive name of a ledger or pin-list spelling (basename; log_compressed kept)."""
    return "log_compressed/libble_mesh.a" if "log_compressed/libble_mesh.a" in spelling else Path(spelling).name


def entry_archive(entry, sha_names=None):
    """The archive a ledger entry belongs to, by canonical name.

    As regress.py reads it: the entry's "archive", else the archive its archive_sha256
    pins, else the ledger's top-level archive (libnet80211.a)."""
    if entry.get("archive"):
        return archive_name(entry["archive"])
    sha = entry.get("archive_sha256")
    if sha and sha_names is None:
        sha_names = {pin: name for name, (_, pin) in archive_paths().items()}
    return (sha_names or {}).get(sha, DEFAULT_ARCHIVE) if sha else DEFAULT_ARCHIVE


# How each verifier compiles the candidate (regress.py plan() labels). verify.py
# (rv32-capacity, and board-only bodies, graded by no verifier) compiles the source in
# place; the others copy it to candidate.c and add -I its directory, which changes
# __FILE__ to "candidate.c". verify_btdm_flash.py also selects the flash body variant.
COPY_VERIFIERS = {"leaf-campaign", "parallel-rate", "parallel-channel", "channel-policy",
                  "parallel-queue", "parallel-queue-api", "rate-negotiation"}
FLASH_DEFINES = ["-DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1"]


def verifier_labels(entries):
    """{key: regress.py verifier label} for (key, entry) pairs, "board-only" when none grades it."""
    sys.path.insert(0, str(ANALYSIS))
    import regress  # noqa: E402
    ledger = json.loads(LEDGER.read_text())
    jobs, board_only = regress.plan(dict(entries), default_sha=ledger["archive"]["sha256"])
    labels = {job["key"]: job["verifier"] for job in jobs}
    labels.update({row["key"]: "board-only" for row in board_only})
    return labels


def source_for(key, entry):
    sys.path.insert(0, str(ANALYSIS))
    import regress  # noqa: E402  (shared resolution with the grader)
    return regress.resolve_source(key, entry)


def c_names(key, entry, source):
    """C function names to look for, most specific first."""
    base = key.split("::", 1)[-1].split("@")[0]
    section = entry.get("section", "")
    sec_sym = next((section[len(p):] for p in (".text.", ".iram1.") if section.startswith(p)), base)
    names = []
    for name in (source.stem, sec_sym, base, SUFFIX.sub("", sec_sym), SUFFIX.sub("", base)):
        if name not in names:
            names.append(name)
    return names


def compile_source(source, archive, work, verifier=None):
    work.mkdir(parents=True, exist_ok=True)
    flags = list(CFLAGS)
    src = (ROOT / source).resolve()
    if verifier == "btdm-flash":
        # verify_btdm_flash.py build(): candidate.c, the flash variant, -I the source
        # directory and -I rate_helpers (shared sources' btdm/variant.h).
        shutil.copyfile(src, work / "candidate.c")
        flags += [*FLASH_DEFINES, f"-I{src.parent}", f"-I{ROOT / 'targets/esp32c3/baseline/main/rate_helpers'}"]
        src = work / "candidate.c"
    elif verifier in COPY_VERIFIERS:
        shutil.copyfile(src, work / "candidate.c")
        flags += [f"-I{src.parent}"]
        src = work / "candidate.c"
    elif archive in BLE_MESH:
        # verify_ble_mesh.py compiles a copy named candidate.c with -I the source directory.
        shutil.copyfile(src, work / "candidate.c")
        if archive == "log_compressed/libble_mesh.a":
            flags.append("-DBLE_MESH_LOG_COMPRESSED=1")
        flags += [f"-I{src.parent}"]
        src = work / "candidate.c"
    out = work / "candidate.o"
    if verifier == "btdm-flash" or verifier in COPY_VERIFIERS:
        src = Path("candidate.c")  # compiled by its relative name in the work directory: __FILE__
    proc = subprocess.run([tool("gcc"), *flags, "-c", str(src), "-o", str(out)], cwd=work,
                          capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip()[-400:])
    return out.read_bytes()


class Retail:
    """Members of one retail archive, extracted once."""

    def __init__(self, path, work):
        self.path = Path(path)
        self.dir = Path(work)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cache = {}

    def member(self, name):
        if name not in self.cache:
            data = subprocess.run(["ar", "p", str(self.path), name], capture_output=True, check=True).stdout
            self.cache[name] = Obj(data)
        return self.cache[name]


DATA_DIR = ROOT / "targets/esp32c3/gen/data"
LITERAL_ALIAS = re.compile(r"_LC\d+$|___c_\d+$")
_EXTERN_DATA = {}


def extern_data():
    """{symbol: bytes} of every object the firmware's data sources define (targets/esp32c3/gen/data).

    The flash controller copies reach retail literals through renamed anchors
    (`extern const char lc0[] __asm__("w59_rf_txpwr_LC0")`); the firmware links them to
    btdm_flash_data_<member>.c, which holds the bytes. Compiling those files here reads
    the bytes the C actually passes, so no retail label is trusted."""
    if not _EXTERN_DATA:
        with tempfile.TemporaryDirectory() as tmp:
            for i, src in enumerate(sorted(DATA_DIR.rglob("*.c"))):
                out = Path(tmp) / f"{i}.o"
                proc = subprocess.run([tool("gcc"), *CFLAGS, f"-I{src.parent}", "-c", str(src), "-o", str(out)],
                                      capture_output=True)
                if proc.returncode:
                    continue
                obj = Obj(out.read_bytes())
                for sym in obj.symbols:
                    if (sym["st_info"]["type"] == "STT_OBJECT" and sym["st_info"]["bind"] != "STB_LOCAL"
                            and isinstance(sym["st_shndx"], int) and sym["st_shndx"]):
                        blob = obj.data(sym["st_shndx"])
                        writable = bool(obj.section(sym["st_shndx"])["sh_flags"] & SH_FLAGS.SHF_WRITE)
                        _EXTERN_DATA.setdefault(sym.name, (blob[sym["st_value"]:sym["st_value"] + sym["st_size"]],
                                                           writable))
        _EXTERN_DATA.setdefault("", (b"", False))
    return _EXTERN_DATA


REMOVAL = ANALYSIS / "remove-getter-bodies.py"
_ALIASES = {}


def retail_aliases():
    """{C symbol: (member, retail label)} for libbtdm_app_flash.a.

    The original-body removal build (remove-getter-bodies.py, w59_anchors/w59_glob)
    renames each retained retail member's local labels to globals (.LC0 of rf_txpwr.o
    becomes w59_rf_txpwr_LC0), and the flash C copies reach retail's literals through
    those names: the bytes they pass are the retail member's own."""
    if not _ALIASES:
        import ast
        for line in REMOVAL.read_text().splitlines():
            line = line.strip()
            for name in ("w59_anchors", "w59_glob"):
                if line.startswith(name + " = {"):
                    for member, pairs in ast.literal_eval(line.split("=", 1)[1].strip()).items():
                        for label, alias in pairs:
                            _ALIASES.setdefault(alias, (member, label))
        _ALIASES.setdefault("", ("", ""))
    return _ALIASES


def alias_strings(obj, index, start, end, retail):
    """({text: how}, {pool texts}) for references to renamed retail labels (flash build).

    A literal label (.LC<n>, a DRAM_STR __c.<n>) is the string at the referenced offset;
    text read from a section anchor (.LANCHOR<n>) only satisfies the same retail text."""
    aliases, out, pool = retail_aliases(), {}, set()
    for reloc in obj.relocs.get(index, ()):
        if not start <= reloc["r_offset"] < end or _rtype(obj, reloc) in CALL_RELOCS | SKIP_RELOCS:
            continue
        sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
        if sym is None or sym["st_shndx"] != "SHN_UNDEF" or sym.name not in aliases or not sym.name:
            continue
        member, label = aliases[sym.name]
        try:
            robj = retail.member(member)
        except subprocess.CalledProcessError:
            continue
        rsym = next((r for r in robj.symbols if r.name == label and isinstance(r["st_shndx"], int)
                     and r["st_shndx"]), None)
        if rsym is None:
            continue
        kind = classify(robj, rsym["st_shndx"], rsym["st_value"] + reloc["r_addend"])
        if not kind or kind[0] not in ("string", "pool"):
            continue
        text = kind[1][0] if kind[0] == "pool" else kind[1]
        if label.startswith(".LC") or label.startswith("__c."):
            out[text] = f"retail-alias:{sym.name}"
        else:
            pool.add(text)
    return out, pool


def extern_data_strings(obj, index, start, end):
    """({text: how}, {pool texts}) for a body's references to externs a data source defines.

    A renamed retail literal (`w59_<member>_LC<n>`, a DRAM_STR `___c_<n>`) or a read-only
    object with no binary byte counts as the string at the referenced offset. A string read from
    a section anchor (`_LANCHOR<n>`) or another binary object only satisfies the same
    text on the retail side, as a pool does: it never adds a mismatch, because the
    anchor's bytes at that offset may be a table rather than a literal."""
    data, out, pool = extern_data(), {}, set()
    for reloc in obj.relocs.get(index, ()):
        if not start <= reloc["r_offset"] < end or _rtype(obj, reloc) in CALL_RELOCS | SKIP_RELOCS:
            continue
        sym = obj.symbols[reloc["r_info_sym"]] if reloc["r_info_sym"] < len(obj.symbols) else None
        if sym is None or sym["st_shndx"] != "SHN_UNDEF" or sym.name not in data:
            continue
        blob, writable = data[sym.name]
        text = c_string_at(blob, reloc["r_addend"]) if reloc["r_addend"] < len(blob) else None
        if not text or not printable(text):
            continue
        # A variable (writable: a scan duration of 120 reads as "x") is no literal.
        if LITERAL_ALIAS.search(sym.name) or not writable and not any(b and b not in PRINTABLE for b in blob):
            out[decode(text)] = f"extern-data:{sym.name}"
        else:
            pool.add(decode(text))
    return out, pool


def compare(c_strings, r_strings, c_callees, r_callees, c_data=(), r_data=(), c_pool=(), r_pool=()):
    """(C-only, retail-only, moved, pooled) for one body.

    Exact content matches need nothing. Two content-preserving cases are also accepted:
    non-text string-section bytes on one side equal to a plain read-only object's bytes
    on the other, and a string found in a packed pool the other side references (pool
    strings only satisfy the other side; they never add mismatches of their own). A
    string found instead in a same-object direct callee of the other side is "moved"."""
    c_only = sorted(k for k in set(c_strings) - set(r_strings) if k not in r_data)
    r_only = sorted(k for k in set(r_strings) - set(c_strings) if k not in c_data)
    moved, pooled = [], []
    for text in list(c_only):
        if text in r_pool:
            pooled.append(dict(string=text, side="c"))
            c_only.remove(text)
        elif text in r_callees:
            moved.append(dict(string=text, side="c", retail_callee=sorted(r_callees[text])))
            c_only.remove(text)
    for text in list(r_only):
        if text in c_pool:
            pooled.append(dict(string=text, side="retail"))
            r_only.remove(text)
        elif text in c_callees:
            moved.append(dict(string=text, side="retail", c_callee=sorted(c_callees[text])))
            r_only.remove(text)
    return c_only, r_only, moved, pooled


def audit_entry(key, entry, retail, work, ledger_sections=(), standard=None, verifier=None):
    source = source_for(key, entry)
    row = dict(key=key, member=entry["member"], section=entry["section"], offset=entry.get("offset", 0),
               source=str(source))
    if verifier is not None:
        row["verifier"] = verifier
    if source is None:
        row["status"] = "no-source"
        return row
    robj = retail.member(entry["member"])
    rbody = retail_body(robj, entry["section"], entry.get("offset", 0))
    if rbody is None:
        row["status"] = "no-retail-section"
        return row
    try:
        cdata = compile_source(source, entry_archive(entry), work, verifier)
    except RuntimeError as err:
        # A board-only body (the early scan pilots) has no verifier, so no verifier
        # flags to mirror: the firmware build compiles it with ESP-IDF's include paths.
        row.update(status="board-only" if verifier == "board-only" else "compile-failure",
                   diagnostic=str(err))
        return row
    cobj = Obj(cdata)
    cbody = c_body(cobj, c_names(key, entry, source))
    if cbody is None:
        row["status"] = "no-c-function"
        return row
    r_strings, r_calls, r_data, r_pool = body_strings(robj, *rbody[:3])
    c_strings, c_calls, c_data, c_pool = body_strings(cobj, *cbody[:3])
    if entry_archive(entry) in CLAUDE:
        ext, ext_pool = extern_data_strings(cobj, *cbody[:3])
        for text, how in ext.items():
            c_strings.setdefault(text, []).append(how)
        c_pool = set(c_pool) | ext_pool
    if entry_archive(entry) == "libbtdm_app_flash.a":
        ext, ext_pool = alias_strings(cobj, *cbody[:3], retail)
        for text, how in ext.items():
            c_strings.setdefault(text, []).append(how)
        c_pool = set(c_pool) | ext_pool
    c_callees, r_callees = callee_strings(cobj, c_calls), callee_strings(robj, r_calls)
    if entry_archive(entry) in CLAUDE:
        # Static helpers of the C reach renamed retail labels and data-source literals too.
        for fname, findex, fvalue, fsize, _ in reachable_functions(cobj, c_calls):
            extent = cobj.function_extent(findex, fvalue, fsize)
            found = dict(extern_data_strings(cobj, *extent)[0])
            if entry_archive(entry) == "libbtdm_app_flash.a":
                found.update(alias_strings(cobj, *extent, retail)[0])
            for text in found:
                c_callees.setdefault(text, set()).add(fname)
    c_local = callee_strings(cobj, c_calls, local_only=True)
    r_local = callee_strings(robj, r_calls, local_only=True, exclude=ledger_sections)
    c_only, r_only, moved, pooled = compare(c_strings, r_strings, c_callees, r_callees,
                                            c_data, r_data, c_pool, r_pool)
    # A string only in a C static helper the body calls (none of it in the retail body or
    # its local callees) is also C-only: "moved" must not hide an extra or changed log.
    for text, helpers in sorted(c_local.items()):
        if (text not in r_strings and text not in r_callees and text not in r_data
                and text not in r_pool and text not in c_only):
            c_only.append(text)
            moved.append(dict(string=text, side="c-helper-only", c_callee=sorted(helpers)))
    for text, helpers in sorted(r_local.items()):
        if (text not in c_strings and text not in c_callees and text not in c_data
                and text not in c_pool and text not in r_only):
            r_only.append(text)
            moved.append(dict(string=text, side="retail-helper-only", retail_callee=sorted(helpers)))
    # Non-text string-section bytes ("\xff"*6, the 18:fe:34 OUI) on one side, the same bytes
    # without the terminating NUL as a plain object on the other: identical when every
    # reference on both sides feeds a mem* call of the same constant length n <= the
    # object's size, so neither side reads the NUL.
    for side, only, own, other in (("retail", r_only, (robj, rbody), (cobj, cbody)),
                                   ("c", c_only, (cobj, cbody), (robj, rbody))):
        for text in [t for t in only if t.startswith("<data ") and t.endswith("00>")]:
            short = text[:-3] + ">"
            if short not in (c_data if side == "retail" else r_data):
                continue
            mine = mem_lengths(own[0], *own[1][:3], text)
            theirs = mem_lengths(other[0], *other[1][:3], short)
            size = (len(text) - len("<data >")) // 2 - 1
            if mine and mine == theirs and max(mine) <= size:
                only.remove(text)
                moved.append(dict(string=text, side=f"{side}-bytes", other=short, lengths=sorted(mine)))
    # The same global object: retail references it through an anchor, the C by name.
    r_ext, r_glob = named_objects(robj, *rbody[:3])
    c_ext, c_glob = named_objects(cobj, *cbody[:3])
    for text in [t for t in r_only if r_glob.get(t) in c_ext]:
        r_only.remove(text)
        moved.append(dict(string=text, side="retail-global", object=r_glob[text]))
    for text in [t for t in c_only if c_glob.get(t) in r_ext]:
        c_only.remove(text)
        moved.append(dict(string=text, side="c-global", object=c_glob[text]))
    if standard is not None:
        # log_compressed build: retail replaced each format with an index passed to
        # ble_mesh_lib_compressed_out, while the shared C keeps the text
        # (verify_ble_mesh.py compares level and arguments instead). A C-only string that
        # the standard build's retail body of the same section references is that
        # format; the standard archive's own audit compares its text.
        sobj = standard.member(entry["member"])
        sbody = retail_body(sobj, entry["section"], entry.get("offset", 0))
        if sbody is not None:
            s_strings, s_calls, _, s_pool = body_strings(sobj, *sbody[:3])
            s_all = set(s_strings) | set(callee_strings(sobj, s_calls)) | s_pool
            for text in [t for t in c_only if t in s_all]:
                c_only.remove(text)
                moved.append(dict(string=text, side="c-compressed-format"))
    c_only.sort()
    r_only.sort()
    row.update(c_function=cbody[3], retail_function=rbody[3], strings=len(set(c_strings) | set(r_strings)))
    row["status"] = ("mismatch" if (c_only or r_only) else "moved" if moved
                     else "pooled" if pooled else "match")
    if c_only or r_only:
        c_use, r_use = string_consumers(cobj, *cbody[:3]), string_consumers(robj, *rbody[:3])
        row["consumers"] = {**{f"C:{t}": sorted(c_use.get(t, ())) for t in c_only},
                            **{f"R:{t}": sorted(r_use.get(t, ())) for t in r_only}}
    if c_only:
        row["c_only"] = c_only
    if r_only:
        row["retail_only"] = r_only
    if moved:
        row["moved"] = moved
    if pooled:
        row["pooled"] = pooled
    return row


def selected_entries(ledger, archives, keys=None, sha_names=None):
    out = []
    for key, entry in ledger["entries"].items():
        if entry_archive(entry, sha_names) in archives and (not keys or key in keys
                                                            or key.split("::", 1)[-1] in keys):
            out.append((key, entry))
    return out


def run(archives, keys=None, jobs=8, work=None):
    ledger = json.loads(LEDGER.read_text())
    paths = archive_paths()
    sha_names = {pin: name for name, (_, pin) in paths.items()}
    arch_of = {key: entry_archive(entry, sha_names) for key, entry in ledger["entries"].items()}
    entries = selected_entries(ledger, archives, keys, sha_names)
    # Claude's archives compile as their own verifier does; lane D's keep the flags above.
    labels = verifier_labels([(k, e) for k, e in entries if arch_of[k] in CLAUDE]) if any(
        arch_of[k] in CLAUDE for k, _ in entries) else {}
    tmp = Path(work or tempfile.mkdtemp(prefix="string-audit-"))
    retails = {a: Retail(paths[a][0], tmp / "retail" / a.replace("/", "_")) for a in archives}
    for arch in archives:
        sha = __import__("hashlib").sha256(paths[arch][0].read_bytes()).hexdigest()
        if sha != paths[arch][1]:
            raise SystemExit(f"{paths[arch][0]}: sha256 {sha} is not the pinned {paths[arch][1]}")
    standard = None
    if "log_compressed/libble_mesh.a" in archives:
        standard = retails.get("libble_mesh.a") or Retail(paths["libble_mesh.a"][0], tmp / "retail" / "std")
    # Warm the member caches serially (ar is cheap; ELF parsing is not thread-hostile but
    # the dict fill is simpler this way).
    for key, entry in entries:
        retails[arch_of[key]].member(entry["member"])
        if standard is not None and arch_of[key] == "log_compressed/libble_mesh.a":
            standard.member(entry["member"])

    bodies = {}
    for key, entry in ledger["entries"].items():
        if arch_of[key] in archives:
            bodies.setdefault((arch_of[key], entry["member"]), set()).add(entry["section"])
    for key, entry in entries:
        bodies.setdefault((arch_of[key], entry["member"]), set())

    def one(item):
        i, (key, entry) = item
        arch = arch_of[key]
        return audit_entry(key, entry, retails[arch], tmp / "c" / str(i),
                           bodies[(arch, entry["member"])],
                           standard if arch == "log_compressed/libble_mesh.a" else None,
                           labels.get(key))

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(one, enumerate(entries)))
    if work is None:
        shutil.rmtree(tmp, ignore_errors=True)
    report = dict(archives={})
    for arch in archives:
        arch_rows = [r for r, (k, _) in zip(rows, entries) if arch_of[k] == arch]
        counts = {}
        for r in arch_rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        report["archives"][arch] = dict(sha256=paths[arch][1], bodies=len(arch_rows), counts=counts,
                                        rows=[r for r in arch_rows if r["status"] != "match"])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--archive", action="append", type=archive_name, choices=ARCHIVES,
                        help="archive name, or a ledger spelling of it (repeatable)")
    parser.add_argument("--lane-d", action="store_true", help="all lane D archives")
    parser.add_argument("--claude", action="store_true", help="all of Claude's lanes' archives")
    parser.add_argument("--key", action="append", help="only these ledger keys (repeatable)")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--work", type=Path, help="keep compiled objects here")
    parser.add_argument("-j", "--jobs", type=int, default=8)
    parser.add_argument("--show", action="store_true", help="print every non-matching row")
    args = parser.parse_args(argv)
    archives = [*(LANE_D if args.lane_d else ()), *(CLAUDE if args.claude else ()),
                *(a for a in args.archive or () if not (args.lane_d and a in LANE_D or args.claude and a in CLAUDE))]
    if not archives:
        parser.error("give --archive, --lane-d or --claude")
    report = run(archives, set(args.key or ()), args.jobs, args.work)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=1) + "\n")
    bad = 0
    for arch, data in report["archives"].items():
        print(f"{arch}: {data['bodies']} bodies {data['counts']}")
        for row in data["rows"]:
            if row["status"] not in NORMALISED + UNAUDITED:
                bad += 1
            if args.show or row["status"] not in NORMALISED + UNAUDITED:
                print(f"  {row['status']:16} {row['key']} ({row['member']})")
                for text in row.get("c_only", ()):
                    print(f"      C only:      {text!r}")
                for text in row.get("retail_only", ()):
                    print(f"      retail only: {text!r}")
                if args.show:
                    for m in row.get("moved", ()):
                        print(f"      moved:       {m}")
                    for m in row.get("pooled", ()):
                        print(f"      pooled:      {m}")
                if row.get("diagnostic"):
                    print(f"      {row['diagnostic'][:300]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
