#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (iii), input: who writes each global, with what, and what libmesh reads.

A forward may-analysis over every function of the pinned Wi-Fi and PHY archives
(tools/retail_arity.py's flow engine) tracks, per register: a data object's address plus an
offset, a set of constants, or unknown. Addresses come from %hi/%lo relocations against the
object's symbol or against a local alias of its section in the defining member (.LANCHORn or
the section symbol), resolved through the alias value plus addend, as tools/anchorrefs (review
40) does; an address computed through an alias whose addend falls outside the object is still
followed to the object its final offset lands in.

Recorded per object:
  stores    (offset, width, constants or null for unknown, writing function), for every store
            through the object's address (a direct %lo store, or a store through a register
            holding the address);
  escapes   reasons the object can be written in ways the stores above do not show: its address
            passed to an indirect call, to a function outside the archives, to a coupled function
            (one that stores through an argument pointer: tools/mesh_stub_coupling.py), or as the
            destination of memcpy/memset and the like,
            stored as a value, returned, combined with a non-constant (an index), formed
            pc-relative, or referenced from data (R_RISCV_32);
  writers   every (archive, function) that stores to the object, any field;
  fields    per field a libmesh body loads (offset:width): unconstrained (escape,
            initialized_data, non_constant, mixed_width) or the value set: zero (only .bss
            objects are screened) plus the constants of the stores that cover exactly that field;
  idf_source ESP-IDF C source outside the prebuilt libraries names it;
  rom       a C3 ROM linker script (any revision) names it: ROM stores are not in this census.
And per libmesh body: its loads from objects (object, offset, width).

    . $IDF_PATH/export.sh
    python3 tools/mesh_stub_coupling.py FLAT_MEMBER_DIR oracle/rv32/w5x_stub_callers.json COUPLED.json --args-only
    uv run --no-project --with pyelftools==0.33 python -B tools/mesh_global_writers.py --coupled COUPLED.json --out OUT.json
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity as ra  # noqa: E402
from elftools.elf.elffile import ELFFile  # noqa: E402
from elftools.elf.relocation import RelocationSection  # noqa: E402

LIBDIRS = ["components/esp_wifi/lib/esp32c3", "components/esp_phy/lib/esp32c3"]
PINNED = ROOT / "tools/c3-radio-archives.sha256"   # --all-archives: the 17 pinned C3 radio archives
UNKNOWN = "?"
MAX_CONSTS = 16
WIDTH = {"lb": 1, "lbu": 1, "lh": 2, "lhu": 2, "lw": 4, "sb": 1, "sh": 2, "sw": 4}
SYMADD = re.compile(r"^(.*?)(?:([+-])0x([0-9a-f]+))?$")


class Objects:
    """Data objects of one member and the aliases that reach them."""

    def __init__(self, path, archive, member):
        self.archive, self.member = archive, member
        self.objs = {}      # (section index, value, size, name, gid)
        self.alias = {}     # local alias name -> (section index, value)
        self.globals = {}   # global object name -> gid
        self.by_sec = {}    # section index -> [(value, size, gid)]
        self.init = {}      # gid -> bytes or None per byte (data relocation)
        self.data_refs = set()  # gids referenced from data sections (R_RISCV_32)
        self.sec_names = {}
        with open(path, "rb") as f:
            elf = ELFFile(f)
            secs = list(elf.iter_sections())
            for i, s in enumerate(secs):
                self.sec_names[i] = s.name
            symtab = elf.get_section_by_name(".symtab")
            syms = list(symtab.iter_symbols()) if symtab else []
            for sym in syms:
                ndx = sym["st_shndx"]
                if not isinstance(ndx, int) or ndx >= len(secs):
                    continue
                sec = secs[ndx]
                if not (sec["sh_flags"] & 2) or (sec["sh_flags"] & 4):  # SHF_ALLOC, not SHF_EXECINSTR
                    continue
                kind = sym["st_info"]["type"]
                if kind == "STT_OBJECT" and sym["st_size"]:
                    bind = sym["st_info"]["bind"]
                    gid = sym.name if bind != "STB_LOCAL" else f"{member}:{sym.name}"
                    self.objs[gid] = (ndx, sym["st_value"], sym["st_size"], sym.name)
                    self.by_sec.setdefault(ndx, []).append((sym["st_value"], sym["st_size"], gid))
                    if bind != "STB_LOCAL":
                        self.globals[sym.name] = gid
                    if sec["sh_type"] == "SHT_NOBITS":
                        self.init[gid] = [0] * sym["st_size"]
                    else:
                        data = sec.data()[sym["st_value"]:sym["st_value"] + sym["st_size"]]
                        self.init[gid] = list(data)
                elif sym["st_info"]["bind"] == "STB_LOCAL" and (sym.name.startswith(".L") or kind == "STT_SECTION"):
                    name = sym.name or sec.name
                    self.alias[name] = (ndx, sym["st_value"])
            # A static with no symbol of its own (-fdata-sections keeps only its section and an
            # anchor, as with mesh_tx_task): the section is the object, named after the section.
            for ndx, sec in enumerate(secs):
                if not (sec["sh_flags"] & 2) or (sec["sh_flags"] & 4) or not sec["sh_size"] or self.by_sec.get(ndx):
                    continue
                if not re.match(r"^\.(s?bss|s?data|dram\d*)\.", sec.name):
                    continue
                gid = f"{member}:{sec.name}"
                name = re.sub(r"^\.(s?bss|s?data|dram\d*)\.", "", sec.name)
                self.objs[gid] = (ndx, 0, sec["sh_size"], name)
                self.by_sec[ndx] = [(0, sec["sh_size"], gid)]
                self.init[gid] = [0] * sec["sh_size"] if sec["sh_type"] == "SHT_NOBITS" else list(sec.data())
            for rs in elf.iter_sections():
                if not isinstance(rs, RelocationSection):
                    continue
                target = secs[rs["sh_info"]]
                if target["sh_flags"] & 4:
                    continue  # code relocations are read from the disassembly
                for r in rs.iter_relocations():
                    sym = syms[r["r_info_sym"]]
                    name = sym.name or secs[sym["st_shndx"]].name if isinstance(sym["st_shndx"], int) else sym.name
                    # a pointer stored in data: the pointed-to object escapes
                    hit = self.resolve(name, r["r_addend"] if r.is_RELA() else 0)
                    if hit:
                        self.data_refs.add(hit[0])
                    elif name in self.globals or (name and not name.startswith(".")):
                        self.data_refs.add(name)
                    # the relocated word inside an object's initial value is an address
                    for v, size, gid in self.by_sec.get(rs["sh_info"], ()):
                        if v <= r["r_offset"] < v + size:
                            for k in range(r["r_offset"] - v, min(size, r["r_offset"] - v + 4)):
                                self.init[gid][k] = None

    def resolve(self, name, addend):
        """(gid, offset) for symbol NAME + ADDEND, or None (not a data object of this member)."""
        if name in self.alias:
            ndx, value = self.alias[name]
            at = value + addend
            for v, size, gid in self.by_sec.get(ndx, ()):
                if v <= at < v + size:
                    return gid, at - v
            # addr-alias: an address formed outside any object; the offset added later decides
            return ("@", ndx), at
        if name in self.globals:
            return self.globals[name], addend
        return None


def reloc_target(ins, kinds):
    for t, s in ins.relocs:
        if t in kinds:
            m = SYMADD.match(s)
            add = int(m[3], 16) * (-1 if m[2] == "-" else 1) if m[3] else 0
            return m[1], add
    return None


# C library routines: the argument registers they write through (all others are read only)
LIBC_WRITES = {"memcpy": {0}, "memmove": {0}, "memset": {0}, "strcpy": {0}, "strncpy": {0}, "strcat": {0},
               "bzero": {0}, "memcmp": set(), "strcmp": set(), "strncmp": set(), "strlen": set(), "strnlen": set(),
               "strchr": set(), "strstr": set()}


def analyse(fn, objs, out, mesh_bodies, defined, coupled):
    """Run the flow over FN; add its stores, escapes and (libmesh bodies) loads to OUT."""
    init = {r: frozenset({UNKNOWN}) for r in ra.AREGS + tuple(f"s{i}" for i in range(12)) + tuple(f"t{i}" for i in range(7)) + ("ra",)}
    init["zero"] = frozenset({0})
    loads = out["loads"].setdefault(fn.name, []) if fn.name in mesh_bodies else None

    def val(st, r):
        if r == "zero":
            return frozenset({0})
        return st.get(r, frozenset({UNKNOWN}))

    def extern(name, add):
        """An object of another member, by its global name."""
        return name, add

    def address(sym, add):
        hit = objs.resolve(sym, add)
        if hit is None:
            if sym.startswith(".") or not sym:
                return None
            hit = extern(sym, add)
        return hit

    def settle(gid, off):
        """An alias address plus its final offset lands in an object (or nowhere)."""
        if isinstance(gid, tuple):
            ndx = gid[1]
            for v, size, g in objs.by_sec.get(ndx, ()):
                if v <= off < v + size:
                    return g, off - v
            return None
        return gid, off

    def escape(gid, why, record):
        if record and not isinstance(gid, tuple):
            out["escapes"].setdefault(gid, set()).add(why)

    def esc_all(v, why, record):
        for x in v:
            if isinstance(x, tuple) and x[0] == "G":
                escape(x[1], why, record)

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        op, ops = ins.op, ins.ops
        st = dict(st)
        if kind in ("call", "tail", "icall", "itail"):
            for k, a in enumerate(ra.AREGS):
                if callee in LIBC_WRITES:
                    if k not in LIBC_WRITES[callee]:
                        continue  # a source or compared operand: read only
                elif callee in defined and callee not in coupled:
                    continue  # the callee stores through no argument pointer (mesh_stub_coupling.py)
                esc_all(val(st, a), f"passed to {callee or 'an indirect call'} by {fn.name}", record)
            if kind in ("call", "icall"):
                for r in ra.CLOBBER:
                    st[r] = frozenset({UNKNOWN})
            return st
        if kind == "ret":
            esc_all(val(st, "a0"), f"returned by {fn.name}", record)
            return st
        hi = reloc_target(ins, ("HI20",))
        lo_i = reloc_target(ins, ("LO12_I",))
        lo_s = reloc_target(ins, ("LO12_S",))
        if reloc_target(ins, ("PCREL_HI20",)):
            # pc-relative data addressing: not followed; whatever it names escapes
            t = reloc_target(ins, ("PCREL_HI20",))
            hit = address(*t)
            if hit and record and not isinstance(hit[0], tuple):
                escape(hit[0], f"pc-relative address in {fn.name}", record)
            if rd:
                st[rd] = frozenset({UNKNOWN})
            return st
        if op in STORES:
            src = ops[0]
            esc_all(val(st, src), f"stored as a value by {fn.name}", record)
            w = WIDTH.get(op, 4)
            m = ra.MEM.match(ops[-1])
            imm = int(m[1], 0) if m and m[1] not in ("", "-") else 0
            targets = []
            if lo_s:
                hit = address(*lo_s)
                if hit:
                    targets.append(settle(*hit) if isinstance(hit[0], tuple) else hit)
            elif m:
                for x in val(st, m[2]):
                    if isinstance(x, tuple) and x[0] == "G":
                        targets.append(settle(x[1], x[2] + imm) if isinstance(x[1], tuple) else (x[1], x[2] + imm))
            sv = val(st, src)
            consts = None if UNKNOWN in sv or any(isinstance(x, tuple) for x in sv) or len(sv) > MAX_CONSTS \
                else sorted(x & ((1 << (8 * w)) - 1) for x in sv)
            if record:
                for t in targets:
                    if t:
                        out["stores"].setdefault(t[0], []).append([t[1], w, consts, fn.name])
                        out["writer_archives"].setdefault(t[0], set()).add((objs.archive, fn.name))
            return st
        if op in WIDTH and op.startswith("l"):
            w = WIDTH[op]
            m = ra.MEM.match(ops[-1])
            imm = int(m[1], 0) if m and m[1] not in ("", "-") else 0
            targets = []
            if lo_i:
                hit = address(*lo_i)
                if hit:
                    targets.append(settle(*hit) if isinstance(hit[0], tuple) else hit)
            elif m:
                for x in val(st, m[2]):
                    if isinstance(x, tuple) and x[0] == "G":
                        targets.append(settle(x[1], x[2] + imm) if isinstance(x[1], tuple) else (x[1], x[2] + imm))
            if record and loads is not None:
                for t in targets:
                    if t:
                        loads.append([t[0], t[1], w])
            if rd:
                st[rd] = frozenset({UNKNOWN})
            return st
        if not rd or rd == "zero":
            return st
        new = frozenset({UNKNOWN})
        if op == "lui" and hi:
            hit = address(*hi)
            new = frozenset({("H", hit)}) if hit else frozenset({UNKNOWN})
        elif op in ("addi", "mv") and lo_i:
            hit = address(*lo_i)
            new = frozenset({("G", hit[0], hit[1])}) if hit else frozenset({UNKNOWN})
        elif not ins.relocs:
            if op in ("li",) and len(ops) == 2:
                try:
                    new = frozenset({int(ops[1], 0)})
                except ValueError:
                    pass
            elif op == "lui" and len(ops) == 2:
                try:
                    new = frozenset({(int(ops[1], 0) << 12) & 0xffffffff})
                except ValueError:
                    pass
            elif op == "mv" and len(ops) == 2:
                new = val(st, ops[1])
            elif op == "addi" and len(ops) == 3:
                try:
                    k = int(ops[2], 0)
                except ValueError:
                    k = None
                src = val(st, ops[1])
                if k is not None and UNKNOWN not in src:
                    new = frozenset(("G", x[1], x[2] + k) if isinstance(x, tuple) and x[0] == "G"
                                    else (x + k) & 0xffffffff for x in src if not (isinstance(x, tuple) and x[0] == "H"))
                    if not new:
                        new = frozenset({UNKNOWN})
                else:
                    esc_all(src, f"address combined with a non-constant in {fn.name}", record)
            else:
                for u in uses:
                    esc_all(val(st, u), f"address combined with a non-constant in {fn.name}", record)
        else:
            for u in uses:
                esc_all(val(st, u), f"address combined with a non-constant in {fn.name}", record)
        if len(new) > MAX_CONSTS:
            new = frozenset({UNKNOWN})
        st[rd] = new
        return st

    ra._flow(fn, init, step, fn.text_labels)


STORES = {"sb", "sh", "sw"}


def idf_source_names(idf, names):
    found = set()
    if not names:
        return found
    pat = re.compile(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\b")
    for path in Path(idf, "components").rglob("*"):
        if path.suffix in (".c", ".cpp", ".cc") and "/lib/" not in path.as_posix():
            found.update(pat.findall(path.read_text(errors="replace")))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--coupled", required=True,
                    help="tools/mesh_stub_coupling.py output over the same archives (every coupled function)")
    ap.add_argument("--bodies-archive", default="libmesh.a",
                    help="the archive whose bodies' loads are recorded (default libmesh.a)")
    ap.add_argument("--all-archives", action="store_true",
                    help="census over the 17 pinned C3 radio archives (tools/c3-radio-archives.sha256), "
                         "not only the Wi-Fi and PHY directories")
    ap.add_argument("--dead-writers", type=Path, metavar="JSON",
                    help="functions excluded as writers (coordinator ruling 2026-12-22: a function with no caller "
                         "anywhere is not an in-domain writer): {\"functions\": [{\"name\", \"why\"}]}; each must "
                         "pass tools/dead_writers.py's reference scan, or the census fails; their stores and escapes "
                         "are recorded under \"dead_writers\", not counted")
    ap.add_argument("--data", action="store_true",
                    help="screen initialized data too (A-1222): its field values are the linked initial "
                         "value plus the store constants; an initial value with a data relocation in "
                         "the field stays unconstrained (default: initialized data is unconstrained)")
    args = ap.parse_args()
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
    if args.all_archives:
        archives = sorted(Path(idf, line.split()[1]) for line in PINNED.read_text().splitlines() if line.strip())
    else:
        archives = sorted(p for d in LIBDIRS for p in Path(idf, d).glob("*.a"))
    out = {"stores": {}, "escapes": {}, "loads": {}, "writer_archives": {}}
    objects, loaded = {}, []
    for a in archives:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["riscv32-esp-elf-ar", "x", str(a)], cwd=d, check=True)
            for obj in sorted([*Path(d).glob("*.o"), *Path(d).glob("*.obj")]):
                objs = Objects(obj, a.name, f"{a.name}:{obj.name}")
                dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
                rel = subprocess.run(["riscv32-esp-elf-objdump", "-r", str(obj)], capture_output=True, text=True, check=True).stdout
                sym = subprocess.run(["riscv32-esp-elf-readelf", "-sW", "-SW", str(obj)], capture_output=True, text=True, check=True).stdout
                tables = ra.jump_tables(rel, sym)
                fs = ra.parse(dis, obj.name)
                labels = {lb for f in fs for lb in f.labels}
                mesh = {f.name for f in fs} if a.name == args.bodies_archive else set()
                for f in fs:
                    f.jump_tables, f.text_labels = tables, labels
                    loaded.append((f, objs, mesh))
                for gid in objs.data_refs:
                    out["escapes"].setdefault(gid, set()).add(f"referenced from data in {objs.member}")
                for gid, (ndx, value, size, name) in objs.objs.items():
                    objects[gid] = {"name": name, "member": objs.member, "section": objs.sec_names[ndx],
                                    "size": size, "init": objs.init[gid]}
    defined = {f.name for f, _, _ in loaded}
    coupled = set(json.loads(Path(args.coupled).read_text())["coupled"])
    dead, dead_scan = set(), None
    if args.dead_writers:
        import dead_writers
        dead = {e["name"] for e in json.loads(args.dead_writers.read_text())["functions"]}
        try:
            dead_scan = dead_writers.check(dead, idf)
        except dead_writers.DeadWriterRefused as e:
            sys.exit(f"mesh_global_writers: --dead-writers refused: {e}")
    out_dead = {"stores": {}, "escapes": {}, "loads": {}, "writer_archives": {}}
    for f, objs, mesh in loaded:
        analyse(f, objs, out_dead if f.name in dead else out, mesh, defined, coupled)
    for body, ls in out_dead["loads"].items():   # a dead body's own loads are still its loads
        out["loads"].setdefault(body, []).extend(ls)
    names = {o["name"] for o in objects.values()}
    src = idf_source_names(idf, names)
    # ROM: the census reads no ROM code, so an object a ROM linker script names (any C3 ROM
    # revision: its address is bound to ROM, or ROM code reaches it) is unconstrained
    rom = set()
    for ld in Path(idf, "components/esp_rom/esp32c3/ld").glob("*.ld"):
        rom.update(re.findall(r"\b([A-Za-z_]\w*)\b", ld.read_text(errors="replace")))
    rom &= names
    result = {"objects": {}, "loads": {}}
    if dead_scan is not None:
        result["dead_writers"] = dict(dead_scan, excluded={
            gid: sorted({st[3] for st in sts}) for gid, sts in sorted(out_dead["stores"].items())})
    for body, ls in sorted(out["loads"].items()):
        uniq = sorted({tuple(x) for x in ls if x[0] in objects})
        if uniq:
            result["loads"][body] = [list(x) for x in uniq]
    fields = {}
    for body, ls in result["loads"].items():
        for gid, off, w in ls:
            fields.setdefault(gid, set()).add((off, w))
    for gid in sorted(fields):
        o = objects[gid]
        esc = sorted(out["escapes"].get(gid, ()))
        if o["name"] in src:
            esc.append("named in ESP-IDF C source")
        if o["name"] in rom:
            esc.append("rom: named in a C3 ROM linker script")
        stores = out["stores"].get(gid, [])
        row = {"name": o["name"], "section": o["section"], "member": o["member"], "size": o["size"],
               "escapes": esc, "fields": {},
               # every function that stores to the object, by archive (whatever field it writes)
               "writers": [list(x) for x in sorted(out["writer_archives"].get(gid, ()))]}
        bss = all(b == 0 for b in o["init"]) and o["section"].startswith((".bss", ".sbss"))
        for off, w in sorted(fields[gid]):
            key = f"{off}:{w}"
            over = [st for st in stores if st[0] < off + w and off < st[0] + st[1]]
            writers = sorted({st[3] for st in over})
            if esc:
                row["fields"][key] = {"unconstrained": "escape"}
            elif not bss and not (args.data and None not in o["init"][off:off + w]
                                  and o["section"].startswith((".data", ".sdata", ".bss", ".sbss"))):
                # initialized data: the image's bytes are loaded there, not the case's
                row["fields"][key] = {"unconstrained": "initialized_data"}
            elif any(st[2] is None for st in over):
                row["fields"][key] = {"unconstrained": "non_constant", "writers": writers}
                if args.data and not bss and None not in o["init"][off:off + w]:
                    row["fields"][key]["initial"] = int.from_bytes(bytes(o["init"][off:off + w]), "little")
            elif any((st[0], st[1]) != (off, w) for st in over):
                row["fields"][key] = {"unconstrained": "mixed_width", "writers": writers}
            else:
                init = int.from_bytes(bytes(o["init"][off:off + w]), "little") if None not in o["init"][off:off + w] else 0
                vals = {0 if bss else init} | {v for st in over for v in st[2]}
                row["fields"][key] = {"values": sorted(vals), "writers": writers}
                if not bss:
                    row["fields"][key]["initial"] = init
        result["objects"][gid] = row
    Path(args.out).write_text(json.dumps(result, indent=0, sort_keys=True) + "\n")
    print(f"mesh_global_writers: {len(result['loads'])} {args.bodies_archive} bodies read {len(result['objects'])} objects; "
          f"{sum(1 for v in result['objects'].values() if v['escapes'])} escape")


if __name__ == "__main__":
    main()
