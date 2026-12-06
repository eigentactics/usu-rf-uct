#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33"]
# ///
"""Content audit of the data objects the reconstructed C defines and reaches by address.

Bug #57 (libbtdm_app r_llc_hci_cmd_handler_tab_p_get): the C body returned the address of a
private copy of llc_hci.o's handler table whose 19 handler slots were all NULL, because the
copy had the section's bytes but none of its R_RISCV_32 relocations. The RV32 oracle graded
only the returned address and passed; the controller hung on hardware. Any per-body oracle
that compares a returned or stored pointer, rather than what it points at, has the same
blind spot. This audit looks at the pointed-to objects directly.

For every ledger body of the selected archives it compiles the C source with the verifier's
flags (string_audit.compile_source: verify.py / verify_ble_mesh.py), and collects the data
objects the compiled object itself defines (a static table, a const array, an ops or callback
table, a default config struct, in .rodata/.data/.bss) that the body reaches through a
relocation: directly, through a static helper of the same file it calls (up to three levels),
or through a pointer slot of another such object. Each object is paired with its retail
counterpart and compared:

  pairing    by name in the retail member (STT_OBJECT symbol, base name without GCC's `.N`
             suffix, else an input section `.rodata.NAME`/`.data.NAME`/...), then as a global
             anywhere in the retail archive, then by position: the one unpaired object of the
             same size that the retail body (or its static helpers) references. A nested
             object is paired through the slot that points at it on both sides.
  kind       rodata / data / bss of the input sections; a difference is reported.
  bytes      every byte outside a relocation slot equal (NOBITS counts as zeros); sizes equal.
  relocs     slot by slot: a slot relocated on one side only is a mismatch (bug #57: the C
             slot holds 0 where retail's is relocated to a handler). Targets compare by name:
             a function or extern by symbol name (GCC clone suffixes stripped) plus offset, a
             string by its bytes, a nested data object by recursion into its contents.

Per body it also records how the address is used (part (a) of the audit): `addr` when the
compiled code materialises the object's address (an `addi` on the low part, so the pointer
is returned, passed or stored), `addr_a0` when that `addi` writes a0 (a getter's return or a
first argument), `load` / `store` for direct accesses. A body whose object escapes as a
pointer is exactly the one whose per-body oracle may grade only the address.

It also audits, symbol by symbol, the ledger's data members (`data_entries` rows of the
selected archives: their C sources) and the seqdiff members' `extra_sources` (non-ledger data
C linked into the production replacement), against the retail objects of the same names.

Strings are string_audit.py's domain: an object that is one NUL-terminated printable string
(or a packed string pool), and any SHF_STRINGS section, is skipped here.

    python3 -B tools/ptr_content_audit.py --archive libmesh.a --output local/ptr-audit/libmesh.json
    python3 -B tools/ptr_content_audit.py --lane-d -j 8 --output local/ptr-audit/lane-d.json
    python3 -B tools/ptr_content_audit.py --archive libbtdm_app.a --key r_llc_hci_cmd_handler_tab_p_get --show

--archive takes any archive name of sdk/c3-radio-archives.sha256 (basename, or
log_compressed/libble_mesh.a); ledger rows without an "archive" field belong to the ledger's
default archive (libnet80211.a). Exit status 1 when any object mismatches, cannot be paired,
or a body cannot be compiled or located.
"""
import argparse
import ast
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import string_audit as sa  # noqa: E402  (shared ELF scanning, compile flags, source resolution)
from elftools.elf.constants import SH_FLAGS  # noqa: E402

ROOT = sa.ROOT
ANALYSIS = sa.ANALYSIS
LEDGER = sa.LEDGER
LANE_D = sa.LANE_D
MEMBERS = ANALYSIS / "seqdiff/members.py"
R_RISCV_32 = 1
LO12 = {"R_RISCV_LO12_I", "R_RISCV_LO12_S", "R_RISCV_PCREL_LO12_I", "R_RISCV_PCREL_LO12_S"}
REF_RELOCS = {"R_RISCV_HI20", "R_RISCV_PCREL_HI20", "R_RISCV_32"} | LO12
DATA_PREFIXES = (".rodata.", ".data.", ".bss.", ".sdata.", ".sbss.", ".srodata.", ".dram1.",
                 ".dram0.", ".rodata_wlog_")
LOCAL_SUFFIX = re.compile(r"\.\d+$")
MAX_DEPTH = 4  # nesting of tables of tables


def base_name(name):
    name = sa.SUFFIX.sub("", name or "")
    return LOCAL_SUFFIX.sub("", name)


def kind_of(sec):
    if sec["sh_type"] == "SHT_NOBITS":
        return "bss"
    return "data" if sec["sh_flags"] & SH_FLAGS.SHF_WRITE else "rodata"


def is_data_section(sec):
    flags = sec["sh_flags"]
    return bool(flags & SH_FLAGS.SHF_ALLOC) and not flags & SH_FLAGS.SHF_EXECINSTR


# ----------------------------------------------------------------------------------------
# Objects


class Loc:
    """One data object: [start, end) of section `index` in `obj`, with its name if any."""

    def __init__(self, obj, index, start, end, name):
        self.obj, self.index, self.start, self.end, self.name = obj, index, start, end, name

    @property
    def section(self):
        return self.obj.section(self.index)

    @property
    def size(self):
        return self.end - self.start

    @property
    def kind(self):
        return kind_of(self.section)

    def key(self):
        return (id(self.obj), self.index, self.start)

    def label(self):
        return self.name or f"{self.section.name}+{self.start:#x}"

    def bytes(self):
        if self.section["sh_type"] == "SHT_NOBITS":
            return bytes(self.size)
        return self.obj.data(self.index)[self.start:self.end]

    def slots(self):
        """{offset in object: relocation} for the relocations inside the object."""
        return {r["r_offset"] - self.start: r for r in self.obj.relocs.get(self.index, ())
                if self.start <= r["r_offset"] < self.end}


def section_size(obj, index):
    return obj.section(index)["sh_size"]


def object_at(obj, index, offset):
    """The data object covering section offset: an STT_OBJECT symbol, else the span between
    the neighbouring symbols of the section (the whole section when it has none)."""
    best = None
    starts = set()
    for sym in obj.symbols:
        if sym["st_shndx"] != index or sym["st_info"]["type"] in ("STT_SECTION", "STT_FILE"):
            continue
        value, size = sym["st_value"], sym["st_size"]
        if sym["st_info"]["type"] == "STT_OBJECT" and size and value <= offset < value + size:
            if best is None or size < best[1] - best[0]:
                best = (value, value + size, sym.name)
        if sym.name and not sym.name.startswith((".L", "$")):
            starts.add(value)
    if best:
        return Loc(obj, index, *best)
    size = section_size(obj, index)
    lo = max([s for s in starts if s <= offset] or [0])
    hi = min([s for s in starts if s > offset] or [size])
    sec = obj.section(index).name
    name = None
    for prefix in DATA_PREFIXES:
        if sec.startswith(prefix) and lo == 0:
            name = sec[len(prefix):]
    return Loc(obj, index, lo, hi, name)


def resolve(obj, reloc):
    """What one relocation names: ('extern', name, addend), ('code', index, offset),
    ('data', index, offset), or None (an unallocated or absolute target)."""
    if reloc["r_info_sym"] >= len(obj.symbols):
        return None
    sym = obj.symbols[reloc["r_info_sym"]]
    shndx = sym["st_shndx"]
    if shndx == "SHN_UNDEF" or shndx == 0:
        return ("extern", sym.name, reloc["r_addend"]) if sym.name else None
    if not isinstance(shndx, int):
        return None
    sec = obj.section(shndx)
    if not sec["sh_flags"] & SH_FLAGS.SHF_ALLOC:
        return None
    where = sym["st_value"] + reloc["r_addend"]
    return ("code" if sec["sh_flags"] & SH_FLAGS.SHF_EXECINSTR else "data", shndx, where)


def is_string_object(obj, index, offset):
    sec = obj.section(index)
    if sec["sh_flags"] & (SH_FLAGS.SHF_STRINGS | SH_FLAGS.SHF_MERGE):
        return True
    if sec["sh_type"] == "SHT_NOBITS":
        return False
    kind = sa.classify(obj, index, offset)
    return bool(kind) and kind[0] in ("string", "pool")


def is_jump_table(loc, code_index):
    slots = loc.slots()
    if not slots or len(slots) * 4 != loc.size:
        return False
    for reloc in slots.values():
        target = resolve(loc.obj, reloc)
        if target is None or target[0] != "code" or target[1] != code_index:
            return False
    return True


def function_at(obj, index, offset):
    for name, sindex, value, size, _ in obj.functions():
        if sindex == index and value <= offset < value + max(size, 1):
            return name, offset - value
    return None, offset


def access(obj, reloc):
    """How a low-part relocation uses its address: 'addr_a0', 'addr', 'load' or 'store'."""
    rtype = sa._rtype(obj, reloc)
    if rtype in ("R_RISCV_LO12_S", "R_RISCV_PCREL_LO12_S"):
        return "store"
    sec_data = obj.data(obj._reloc_owner[id(reloc)])
    off = reloc["r_offset"]
    insn = int.from_bytes(sec_data[off:off + 4], "little")
    opcode, funct3, rd = insn & 0x7F, (insn >> 12) & 7, (insn >> 7) & 31
    if opcode == 0x13 and funct3 == 0:
        return "addr_a0" if rd == 10 else "addr"
    if opcode == 0x03 or opcode == 0x07:
        return "load"
    return "addr"


def prepare(obj):
    """Index relocation -> owning section once (Obj keeps them per target section)."""
    if not hasattr(obj, "_reloc_owner"):
        obj._reloc_owner = {id(r): index for index, rels in obj.relocs.items() for r in rels}
    return obj


def body_refs(obj, index, start, end, depth=3, follow=True):
    """Data objects (Locs) a function and its static same-object callees reach.

    Returns ({Loc.key(): (Loc, {access})}, [extern data names], jump tables). Strings and
    the compiler's switch jump tables (every slot relocated into the referencing function's
    own section: control flow, which the oracle and branch coverage grade) are skipped."""
    prepare(obj)
    funcs = obj.functions()
    found, externs, jumps = {}, set(), {}
    frontier, seen = [(index, start, end)], set()
    for level in range(depth + 1):
        nxt = []
        for idx, lo, hi in frontier:
            if (idx, lo) in seen:
                continue
            seen.add((idx, lo))
            labels = {}
            rels = [r for r in obj.relocs.get(idx, ()) if lo <= r["r_offset"] < hi]
            for r in rels:
                if sa._rtype(obj, r) == "R_RISCV_PCREL_HI20":
                    labels[r["r_offset"]] = r
            for r in rels:
                rtype = sa._rtype(obj, r)
                if rtype in sa.CALL_RELOCS:
                    target = resolve(obj, r)
                    if follow and target and target[0] == "code" and level < depth:
                        match = next((f for f in funcs if f[1] == target[1] and f[2] == target[2]), None)
                        if match and match[4]:  # static helper of the same file
                            nxt.append(obj.function_extent(match[1], match[2], match[3]))
                    continue
                if rtype not in REF_RELOCS:
                    continue
                ref = r
                if rtype.startswith("R_RISCV_PCREL_LO12"):
                    label = obj.symbols[r["r_info_sym"]]["st_value"]
                    ref = labels.get(label)
                    if ref is None:
                        continue
                target = resolve(obj, ref)
                if target is None:
                    continue
                if target[0] == "extern":
                    externs.add(target[1])
                    continue
                if target[0] != "data" or is_string_object(obj, target[1], target[2]):
                    continue
                loc = object_at(obj, target[1], target[2])
                if is_jump_table(loc, idx):
                    jumps.setdefault(loc.key(), loc)
                    continue
                entry = found.setdefault(loc.key(), (loc, set()))
                if rtype in LO12:
                    entry[1].add(access(obj, r))
        frontier = nxt
    return found, sorted(externs), list(jumps.values())


# ----------------------------------------------------------------------------------------
# Pairing and comparison


def find_named(obj, name, size=None, prefer=()):
    """Loc of a defined data object called `name` (base names compared) in obj, or None."""
    if not name:
        return None
    want = base_name(name)
    exact, loose = [], []
    for sym in obj.symbols:
        if (sym["st_info"]["type"] == "STT_OBJECT" and isinstance(sym["st_shndx"], int)
                and sym["st_shndx"] and is_data_section(obj.section(sym["st_shndx"]))):
            loc = Loc(obj, sym["st_shndx"], sym["st_value"], sym["st_value"] + sym["st_size"], sym.name)
            if sym.name == name:
                exact.append(loc)
            elif base_name(sym.name) == want:
                loose.append(loc)
    if not exact and not loose:
        for index, sec in enumerate(obj.sections):
            if is_data_section(sec) and any(sec.name == p + want for p in DATA_PREFIXES):
                loose.append(object_at(obj, index, 0))
    for group in (exact, loose):
        if len(group) == 1:
            return group[0]
        if group:
            keys = {p.key() for p in prefer}
            pick = [g for g in group if g.key() in keys] or [g for g in group if g.size == size] or group
            return pick[0]
    return None


class RetailArchive:
    """Members of one retail archive and an index of its global data objects."""

    def __init__(self, path):
        self.path = Path(path)
        self.cache = {}
        self._globals = None

    def member(self, name):
        if name not in self.cache:
            data = subprocess.run(["ar", "p", str(self.path), name], capture_output=True, check=True).stdout
            self.cache[name] = prepare(sa.Obj(data))
        return self.cache[name]

    def members(self):
        out = subprocess.run(["ar", "t", str(self.path)], capture_output=True, text=True, check=True)
        return [m for m in out.stdout.split() if m]

    def global_object(self, name):
        if self._globals is None:
            self._globals = {}
            for member in self.members():
                obj = self.member(member)
                for sym in obj.symbols:
                    if (sym["st_info"]["bind"] != "STB_LOCAL" and sym["st_info"]["type"] == "STT_OBJECT"
                            and isinstance(sym["st_shndx"], int) and sym["st_shndx"]):
                        self._globals.setdefault(sym.name, (member, sym))
        hit = self._globals.get(name)
        if hit is None:
            return None
        obj = self.member(hit[0])
        sym = hit[1]
        return Loc(obj, sym["st_shndx"], sym["st_value"], sym["st_value"] + sym["st_size"], sym.name)


def describe_slot(obj, reloc):
    """Comparable description of one relocated slot, and the data Loc it points into."""
    rtype = sa._rtype(obj, reloc)
    target = resolve(obj, reloc)
    if target is None:
        return (rtype, "none"), None
    if target[0] == "extern":
        return (rtype, "sym", base_name(target[1]), target[2]), None
    if target[0] == "code":
        name, off = function_at(obj, target[1], target[2])
        return ((rtype, "sym", base_name(name), off) if name
                else (rtype, "code", obj.section(target[1]).name, off)), None
    index, offset = target[1], target[2]
    sec = obj.section(index)
    if sec["sh_flags"] & SH_FLAGS.SHF_STRINGS:
        text = sa.c_string_at(obj.data(index), offset)
        return (rtype, "str", (text or b"").hex()), None
    if is_string_object(obj, index, offset):
        text = sa.c_string_at(obj.data(index), offset)
        return (rtype, "str", (text or b"").hex()), None
    # A data object defined in the same object file, global or static: compared by
    # recursion into its contents (a C global may stand for a retail static).
    loc = object_at(obj, index, offset)
    return (rtype, "data", offset - loc.start), loc


def ranges(offsets):
    out = []
    for off in sorted(offsets):
        if out and off == out[-1][1]:
            out[-1][1] = off + 1
        else:
            out.append([off, off + 1])
    return out


def compare_objects(c, r, depth=0, seen=None):
    """Issues for one paired object (and the objects its slots lead to)."""
    seen = set() if seen is None else seen
    if (c.key(), r.key()) in seen:
        return []
    seen.add((c.key(), r.key()))
    where = c.label() if depth == 0 else f"{c.label()} (via slot, retail {r.label()})"
    issues = []
    if c.size != r.size:
        issues.append(dict(object=where, issue="size", c=c.size, retail=r.size))
    if c.kind != r.kind and not (c.kind == "bss" and r.kind == "bss"):
        issues.append(dict(object=where, issue="kind", c=f"{c.kind} {c.section.name}",
                           retail=f"{r.kind} {r.section.name}"))
    cslots, rslots = c.slots(), r.slots()
    masked = set()
    for off, rel in list(cslots.items()) + list(rslots.items()):
        width = 4 if rel["r_info_type"] == R_RISCV_32 else 0
        masked.update(range(off, off + width))
    cb, rb = c.bytes(), r.bytes()
    n = min(len(cb), len(rb))
    diff = [i for i in range(n) if i not in masked and cb[i] != rb[i]]
    if diff:
        spans = ranges(diff)
        issues.append(dict(object=where, issue="bytes", spans=[
            dict(offset=lo, c=cb[lo:hi].hex(), retail=rb[lo:hi].hex()) for lo, hi in spans[:16]],
            differing=len(diff)))
    for off in sorted(set(cslots) | set(rslots)):
        if off >= n:
            continue
        crel, rrel = cslots.get(off), rslots.get(off)
        if crel is None or rrel is None:
            have = crel or rrel
            desc, _ = describe_slot(c.obj if crel else r.obj, have)
            issues.append(dict(object=where, issue="slot-missing", offset=off,
                               side="retail-only" if crel is None else "c-only", target=list(desc),
                               value=(cb if crel is None else rb)[off:off + 4].hex()))
            continue
        cdesc, cloc = describe_slot(c.obj, crel)
        rdesc, rloc = describe_slot(r.obj, rrel)
        if cdesc != rdesc:
            issues.append(dict(object=where, issue="slot-target", offset=off, c=list(cdesc),
                               retail=list(rdesc)))
            continue
        if cdesc[1] == "data" and cloc is not None and rloc is not None and depth < MAX_DEPTH:
            issues.extend(compare_objects(cloc, rloc, depth + 1, seen))
    return issues


def string_table(loc):
    """[text or None] per word of a read-only table of string pointers (NULL words allowed),
    or None when the object holds anything else."""
    if loc.kind != "rodata" or loc.size % 4 or not loc.size:
        return None
    slots, raw = loc.slots(), loc.bytes()
    out = []
    for off in range(0, loc.size, 4):
        rel = slots.get(off)
        if rel is None:
            if any(raw[off:off + 4]):
                return None
            out.append(None)
            continue
        desc, _ = describe_slot(loc.obj, rel)
        if desc[1] != "str":
            return None
        out.append(bytes.fromhex(desc[2]).decode("latin-1"))
    if all(v is None for v in out):
        return None
    return out


def case_results(jump):
    """[text or ('code', offset)] per entry of a retail switch jump table: the string a case
    arm returns when it starts `lui a0,%hi(.LC)` / `addi a0,a0,%lo(.LC)` and returns, else
    the arm's code offset."""
    obj = jump.obj
    out = []
    for off in range(0, jump.size, 4):
        target = resolve(obj, jump.slots()[off])
        index, where = target[1], target[2]
        text = None
        data = obj.data(index)
        for rel in obj.relocs.get(index, ()):
            if rel["r_offset"] != where or sa._rtype(obj, rel) != "R_RISCV_HI20":
                continue
            insn = int.from_bytes(data[where:where + 4], "little")
            # lui a0; addi a0,a0,lo (4 bytes); ret (c.jr ra)
            if insn & 0xFFF == 0x537 and data[where + 8:where + 10] == b"\x82\x80":
                tgt = resolve(obj, rel)
                if tgt and tgt[0] == "data":
                    raw = sa.c_string_at(obj.data(tgt[1]), tgt[2])
                    text = None if raw is None else raw.decode("latin-1")
        out.append(text if text is not None else ("code", where))
    return out


def switch_issues(c, jump):
    """Compare a C string table with a retail switch whose arms return strings, index by
    index. A NULL C word must land on one non-string retail arm (the shared fallback),
    which the body's own default path stands for; anything else is an issue."""
    table, arms = string_table(c), case_results(jump)
    if table is None:
        return None
    issues = []
    if len(table) != len(arms):
        issues.append(dict(object=c.label(), issue="size", c=len(table) * 4, retail=jump.size))
    fallback = {a for t, a in zip(table, arms) if t is None}
    if len(fallback) > 1 or any(isinstance(a, str) for a in fallback):
        issues.append(dict(object=c.label(), issue="switch-null", retail=sorted(map(str, fallback))))
    for i, (t, a) in enumerate(zip(table, arms)):
        if t is not None and t != a:
            issues.append(dict(object=c.label(), issue="switch-arm", index=i, c=t,
                               retail=a if isinstance(a, str) else f"code+{a[1]:#x}"))
    return issues


def pair_and_compare(c_objs, robj, rarchive, r_refs, r_jumps=()):
    """[(Loc C, Loc retail or None, how, issues)] for C-defined objects of one body."""
    r_refs = dict(r_refs)
    claimed = set()
    out = []
    pending = []
    for key, (loc, _) in c_objs.items():
        hit = find_named(robj, loc.name, loc.size, [v[0] for v in r_refs.values()])
        how = "name"
        if hit is None and loc.name:
            hit = rarchive.global_object(loc.name) if rarchive else None
            how = "archive-global"
        if hit is None:
            pending.append(loc)
            continue
        claimed.add(hit.key())
        out.append((loc, hit, how))
    for loc in pending:
        # Position pairs read-only with read-only: a C const table never stands for a
        # retail variable (retail may load the same constants as immediates into it).
        cands = [v[0] for k, v in r_refs.items() if k not in claimed and v[0].size == loc.size
                 and (v[0].kind == "rodata") == (loc.kind == "rodata")]
        if len(cands) == 1:
            claimed.add(cands[0].key())
            out.append((loc, cands[0], "position"))
            continue
        # A C string table where retail compiled a switch whose arms return the strings.
        table = string_table(loc)
        jumps = [j for j in r_jumps if j.key() not in claimed]
        if table is not None and jumps:
            best = None
            for jump in jumps:
                issues = switch_issues(loc, jump)
                if issues is not None and (best is None or len(issues) < len(best[1])):
                    best = (jump, issues)
            if best is not None:
                claimed.add(best[0].key())
                out.append((loc, best[0], "switch", best[1]))
                continue
        out.append((loc, None, "unpaired"))
    return [(item[0], item[1], item[2], item[3] if len(item) > 3
             else compare_objects(item[0], item[1]) if item[1] is not None else [])
            for item in out]


# ----------------------------------------------------------------------------------------
# Ledger, sources


def ledger_archive(entry, ledger):
    arch = entry.get("archive") or ledger["archive"]["name"]
    return "log_compressed/libble_mesh.a" if "log_compressed/libble_mesh.a" in arch else Path(arch).name


def obj_desc(loc, uses=()):
    return dict(name=loc.label(), section=loc.section.name, kind=loc.kind, size=loc.size,
                **({"uses": sorted(uses)} if uses else {}))


def audit_entry(key, entry, arch, rarchive, work, override=None):
    source = override or sa.source_for(key, entry)
    row = dict(key=key, member=entry["member"], section=entry["section"], offset=entry.get("offset", 0),
               source=str(source))
    if source is None:
        row["status"] = "no-source"
        return row
    robj = rarchive.member(entry["member"])
    rbody = sa.retail_body(robj, entry["section"], entry.get("offset", 0))
    if rbody is None:
        row["status"] = "no-retail-section"
        return row
    try:
        cdata = sa.compile_source(source, arch, work)
    except RuntimeError as err:
        row.update(status="compile-failure", diagnostic=str(err))
        return row
    cobj = prepare(sa.Obj(cdata))
    cbody = sa.c_body(cobj, sa.c_names(key, entry, source))
    if cbody is None:
        row["status"] = "no-c-function"
        return row
    c_objs, _, c_jumps = body_refs(cobj, *cbody[:3])
    row.update(c_function=cbody[3], retail_function=rbody[3])
    if c_jumps:
        row["jump_tables"] = len(c_jumps)
    if not c_objs:
        row["status"] = "no-c-objects"
        return row
    r_refs, _, r_jumps = body_refs(robj, *rbody[:3])
    results = pair_and_compare(c_objs, robj, rarchive, r_refs, r_jumps)
    row["objects"] = []
    status = "match"
    for c, r, how, issues in results:
        uses = c_objs[c.key()][1]
        item = dict(c=obj_desc(c, uses), pairing=how)
        if r is not None:
            item["retail"] = obj_desc(r)
            item["retail_member"] = entry["member"] if r.obj is robj else "(archive)"
        if issues:
            item["issues"] = issues
            status = "mismatch"
        elif r is None and status == "match":
            status = "unpaired"
        row["objects"].append(item)
    row["escapes"] = sorted({u for c, _, _, _ in results for u in c_objs[c.key()][1]
                             if u.startswith("addr")})
    row["status"] = status
    return row


def extra_sources(archives):
    """{archive: [source]} from seqdiff/members.py classes (AST only, nothing imported)."""
    out = {}
    tree = ast.parse(MEMBERS.read_text())
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        values = {}
        for stmt in node.body:
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                try:
                    values[stmt.targets[0].id] = ast.literal_eval(stmt.value)
                except ValueError:
                    pass
        arch = values.get("archive")
        if arch in archives and values.get("extra_sources"):
            out.setdefault(arch, []).extend(s for s in values["extra_sources"] if s not in out.get(arch, []))
    return out


def audit_source_objects(source, arch, rarchive, work, members=()):
    """Symbol-by-symbol comparison of every defined non-string data object in one data source
    with the retail object of the same name (in `members` first, then archive-wide)."""
    row = dict(source=str(source))
    try:
        cobj = prepare(sa.Obj(sa.compile_source(source, arch, work)))
    except RuntimeError as err:
        row.update(status="compile-failure", diagnostic=str(err))
        return row
    objects, status = [], "match"
    for sym in cobj.symbols:
        if (sym["st_info"]["type"] != "STT_OBJECT" or not isinstance(sym["st_shndx"], int)
                or not sym["st_shndx"] or not is_data_section(cobj.section(sym["st_shndx"]))):
            continue
        if is_string_object(cobj, sym["st_shndx"], sym["st_value"]):
            continue
        loc = Loc(cobj, sym["st_shndx"], sym["st_value"], sym["st_value"] + sym["st_size"], sym.name)
        hit = None
        for member in members:
            hit = find_named(rarchive.member(member), sym.name, loc.size)
            if hit:
                break
        if hit is None and sym["st_info"]["bind"] != "STB_LOCAL":
            hit = rarchive.global_object(sym.name)
        item = dict(c=obj_desc(loc), pairing="name" if hit else "unpaired")
        if hit is None:
            if status == "match":
                status = "unpaired"
        else:
            item["retail"] = obj_desc(hit)
            issues = compare_objects(loc, hit)
            if issues:
                item["issues"] = issues
                status = "mismatch"
        objects.append(item)
    row.update(status=status if objects else "no-c-objects", objects=objects)
    return row


def selected_entries(ledger, archives, keys=None):
    out = []
    for key, entry in ledger["entries"].items():
        if ledger_archive(entry, ledger) in archives and (not keys or key in keys
                                                          or key.split("::", 1)[-1] in keys):
            out.append((key, entry))
    return out


def run(archives, keys=None, jobs=8, work=None, data=True, overrides=None):
    overrides = overrides or {}
    ledger = json.loads(LEDGER.read_text())
    paths = sa.archive_paths()
    for arch in archives:
        if arch not in paths:
            raise SystemExit(f"{arch}: not a pinned archive ({', '.join(sorted(paths))})")
        sha = hashlib.sha256(paths[arch][0].read_bytes()).hexdigest()
        if sha != paths[arch][1]:
            raise SystemExit(f"{paths[arch][0]}: sha256 {sha} is not the pinned {paths[arch][1]}")
    entries = selected_entries(ledger, archives, keys)
    tmp = Path(work or tempfile.mkdtemp(prefix="ptr-audit-"))
    retails = {a: RetailArchive(paths[a][0]) for a in archives}
    for key, entry in entries:  # warm member caches serially
        retails[ledger_archive(entry, ledger)].member(entry["member"])
    jobs_list = [("body", i, key, entry) for i, (key, entry) in enumerate(entries)]
    if data and not keys:
        n = len(jobs_list)
        by_source = {}
        for name, row in ledger.get("data_entries", {}).items():
            arch = ledger_archive(row, ledger)
            if arch in archives and row.get("source"):
                by_source.setdefault((arch, row["source"]), set()).add(row["member"])
        for arch, sources in extra_sources(archives).items():
            for source in sources:
                by_source.setdefault((arch, source), set())
        for (arch, source), members in sorted(by_source.items()):
            for member in members:
                retails[arch].member(member)
            jobs_list.append(("data", n, arch, (source, sorted(members))))
            n += 1

    def one(job):
        what, i, a, b = job
        if what == "body":
            arch = ledger_archive(b, ledger)
            return arch, audit_entry(a, b, arch, retails[arch], tmp / "c" / str(i),
                                     overrides.get(a) or overrides.get(a.split("::", 1)[-1]))
        source, members = b
        return a, audit_source_objects(source, a, retails[a], tmp / "c" / str(i), members)

    # Archive-global lookups during bodies fill the index lazily: build it first per archive
    # that any body needs, so threads only read it.
    for arch in archives:
        retails[arch].global_object("")
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(one, jobs_list))
    if work is None:
        shutil.rmtree(tmp, ignore_errors=True)
    report = dict(tool="tools/ptr_content_audit.py", archives={})
    for arch in archives:
        body_rows = [r for (a, r), job in zip(rows, jobs_list) if a == arch and job[0] == "body"]
        data_rows = [r for (a, r), job in zip(rows, jobs_list) if a == arch and job[0] == "data"]
        counts, objects, issues = {}, 0, 0
        for r in body_rows + data_rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
            objects += len(r.get("objects", ()))
            issues += sum(len(o.get("issues", ())) for o in r.get("objects", ()))
        report["archives"][arch] = dict(
            sha256=paths[arch][1], bodies=len(body_rows), data_sources=len(data_rows), counts=counts,
            objects=objects, mismatching_objects=sum(1 for r in body_rows + data_rows
                                                     for o in r.get("objects", ()) if o.get("issues")),
            issues=issues,
            escaping_bodies=sum(1 for r in body_rows if r.get("escapes")),
            rows=[r for r in body_rows if r["status"] != "no-c-objects"],
            data=data_rows)
    return report


FAILING = ("mismatch", "unpaired", "compile-failure", "no-source", "no-retail-section", "no-c-function")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--archive", action="append", help="pinned archive name (repeatable)")
    parser.add_argument("--lane-d", action="store_true", help="all lane D archives")
    parser.add_argument("--key", action="append", help="only these ledger keys (repeatable)")
    parser.add_argument("--source", action="append", default=[], metavar="KEY=PATH",
                        help="audit PATH as KEY's C instead of the ledger's (a pre-fix copy, a mutant)")
    parser.add_argument("--no-data", action="store_true", help="skip data_entries / extra_sources")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--work", type=Path, help="keep compiled objects here")
    parser.add_argument("-j", "--jobs", type=int, default=8)
    parser.add_argument("--show", action="store_true", help="print every row with C-defined objects")
    args = parser.parse_args(argv)
    archives = list(LANE_D) if args.lane_d else list(dict.fromkeys(args.archive or []))
    if not archives:
        parser.error("give --archive or --lane-d")
    overrides = dict(item.split("=", 1) for item in args.source)
    report = run(archives, set(args.key or ()), args.jobs, args.work, not args.no_data,
                 {k: Path(v).resolve() for k, v in overrides.items()})
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=1) + "\n")
    bad = 0
    for arch, data in report["archives"].items():
        print(f"{arch}: {data['bodies']} bodies, {data['data_sources']} data sources, "
              f"{data['objects']} C objects, {data['mismatching_objects']} mismatching, "
              f"{data['escaping_bodies']} bodies pass an object's address; {data['counts']}")
        for row in data["rows"] + data["data"]:
            failing = row["status"] in FAILING
            bad += failing
            if not (failing or args.show):
                continue
            print(f"  {row['status']:16} {row.get('key') or row['source']}"
                  + (f" ({row['member']})" if "member" in row else "")
                  + (f" escapes={','.join(row['escapes'])}" if row.get("escapes") else ""))
            for item in row.get("objects", ()):
                r = item.get("retail", {})
                print(f"      {item['c']['name']} [{item['c']['kind']} {item['c']['size']}] "
                      f"<-{item['pairing']}-> {r.get('name', '-')} [{r.get('kind', '-')} {r.get('size', '-')}]")
                for issue in item.get("issues", ()):
                    print(f"        {json.dumps(issue)[:300]}")
            if row.get("diagnostic"):
                print(f"      {row['diagnostic'][:300]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
