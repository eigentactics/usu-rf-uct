#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers each callee provably reads, from the pinned retail objects (calleeargs).

verify.py compares, at every recorded call, the argument registers of the callee that this
table lists (calleeargs.py; verifier-audit-01 class B). Under the LIVE_ARGS rule an argument the
retail callee never reads is equivalent whatever its value, so the table is a lower bound: a
register is listed only if retail code provably reads it.

For every body in the 17 pinned archives (retail_arity.entry_taint), its `reads`: the entry
a-registers the body's own code reads before writing them on some path from entry (following
mv/addi copies and stack spills). A name with several bodies (static functions in different
members) gets the intersection. Variadic bodies are left out: retail_arity's `varargs`, or a
va_start spill of a6/a7 in the first 40 instructions (va_spill; wifi_log's comes at the 19th).

Registers a body only forwards to a call are NOT added. retail_arity's `forwards` lists every
argument register still holding its entry value at a call, which includes registers the caller
never meant to pass; following them marked a6/a7 live from ppRecycleRxPkt and pm_send_probe_stop
down to a few 7-argument bodies, and both sides then compared leftover register contents
(section-calleeargs.md). A register a callee only passes on is therefore not compared here.

Table slots (pass 3b). Two kinds of fixture label name a function-pointer table entry rather
than a body, and get entries by resolving the slot to the routine it holds:

  phyfun_slot_<off>  (wave43/44 libphy, wave46 libbtbb, wave52 librftest): byte <off> of the table
      g_phyFuns points at. Provenance "rom"/"archive" per candidate routine (phyfun_table):
      g_phyFuns = phy_get_romfuncs() = *rom_phyFuns = &g_phyFuns_instance, initialised ROM data
      (.data_phyrom of the ESP32-C3 rev3 ROM ELF, esp-rom-elfs); libphy's phy_get_romfunc_addr
      then overwrites 34 entries with libphy or ROM-linked symbols, on two paths. Each candidate's
      reads come from its body under the rules above (ROM bodies from the ROM ELF's disassembly);
      a slot gets the intersection over candidates. No ROM code and no other pinned archive
      stores into the table (checked when this was written). A slot whose routine only
      forwards (rom_i2c_readReg is `jr` through slot 400) gets nothing, as for archive bodies.
  osi_slot_<off>  (wave31/40/41/42/47/48/49; the BT families keep btdm_live_args): byte <off> of
      g_osi_funcs_p, ESP-IDF's wifi_osi_funcs_t (wifi_os_adapter.h, preprocessed for the C3, so
      +0 is _version and member k is at 4k). Provenance "impl" (osi_table): the routine in that
      word of g_wifi_osi_funcs in a built image (esp_adapter.c's initialiser), its object code
      analysed under the rules above and cut to the declared parameters. Provenance "declared":
      no routine in that word (_coex_condition_set is NULL in the C3 image), so the declared
      parameters, a 64-bit one taking an even-aligned pair; this is an upper bound, the only one
      in the table. Variadic members (_log_write) and variadic implementations get no entry.
      The image is not in Git, so what was read from it is committed in calleeargs_slots.json
      (`osi_image`: the image path, its SHA-256, each word's routine and reads); --osi-elf
      re-reads it.

calleeargs_slots.json also holds each slot label's provenance. A slot label that clashes with
an archive function name is an error.

Writes calleeargs_live.json: {callee name: [register indices]}, sorted, names with an empty set
left out, and calleeargs_slots.json.

    source ~/esp/esp-idf/export.sh
    python3 -B oracle/rv32/calleeargs_live.py [--check] [--osi-elf local/cumulative-check/removed/c3_diagnostic.elf]

--check regenerates in memory and exits 1 if either committed JSON differs (the unit test runs it).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
IDF = Path.home() / "esp/esp-idf"
OUT = HERE / "calleeargs_live.json"
SLOTS = HERE / "calleeargs_slots.json"  # provenance of the slot entries, and the osi image snapshot
OSI_HEADER = IDF / "components/esp_wifi/include/esp_private/wifi_os_adapter.h"
DIAGNOSTIC_ELF = ROOT / "local/cumulative-check/removed/c3_diagnostic.elf"
OBJDUMP = "riscv32-esp-elf-objdump"
PHYFUN_SLOTS = 560   # the fixtures (wave43/44/46/52) fill g_phyFuns entries 0..556
OSI_SLOTS = 512      # wave31/40/41/42/47/48/49 name osi_slot_0..508


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def va_spill(ra, fn):
    """A va_start spill: a6 and a7 stored to adjacent stack words (a7 above) within the first
    40 instructions. retail_arity's `varargs` looks at the first 16 only, and wifi_log's spill
    of a7 is its 19th instruction."""
    seen = {}
    for ins in fn.insns[:40]:
        if ins.op == "sw" and ins.ops[:1] and ins.ops[0] in ("a6", "a7") and ra.base_of(ins.ops) == "sp":
            try:
                seen[ins.ops[0]] = int(ins.ops[1].split("(")[0])
            except (IndexError, ValueError):
                continue
    return "a6" in seen and "a7" in seen and seen["a7"] == seen["a6"] + 4


def _reads(ra, funcs):
    """{name: set of a-register indices} over FUNCS, None for a name with a variadic body; a
    name with several bodies gets the intersection."""
    taint = ra.analyse(funcs)
    variadic = {(f.member, f.name) for f in funcs if va_spill(ra, f)}
    out = {}
    for key, t in taint.items():
        regs = None if t["varargs"] or key in variadic else {r for r in t["reads"] if 0 <= r < 8}
        if key[1] in out:
            prev = out[key[1]]
            out[key[1]] = None if prev is None or regs is None else prev & regs
        else:
            out[key[1]] = regs
    return out


def _parsed(ra, text, member):
    # A linked image prints 8-digit addresses at column 0; retail_arity.parse expects the
    # indented form of a relocatable object's dump.
    funcs = ra.parse(re.sub(r"(?m)^(?=[0-9a-f]+:\t)", " ", text), member)
    for f in funcs:
        f.text_labels, f.jump_tables = set(), {}
    return funcs


def rom_elf():
    roms = sorted((Path.home() / ".espressif/tools/esp-rom-elfs").glob("*/esp32c3_rev3_rom.elf"))
    if not roms:
        raise SystemExit("no esp32c3_rev3_rom.elf under ~/.espressif/tools/esp-rom-elfs")
    return roms[-1]


def _elf_symbols(elf):
    """({address: [function names]}, {name: (address, size)}, read(address, n)) of an ELF."""
    from elftools.elf.elffile import ELFFile
    handle = open(elf, "rb")
    f = ELFFile(handle)
    by_addr, by_name = {}, {}
    for sym in f.get_section_by_name(".symtab").iter_symbols():
        if sym["st_shndx"] in ("SHN_UNDEF", "SHN_ABS") or not sym.name:
            continue
        by_name.setdefault(sym.name, (sym["st_value"], sym["st_size"]))
        if sym["st_info"]["type"] == "STT_FUNC":
            by_addr.setdefault(sym["st_value"], []).append(sym.name)
    sections = [(s["sh_addr"], s.data()) for s in f.iter_sections()
                if s["sh_addr"] and s["sh_type"] == "SHT_PROGBITS" and s["sh_size"]]  # ROM .data_* lack SHF_ALLOC

    def read(address, n):
        for lo, data in sections:
            if lo <= address and address + n <= lo + len(data):
                return data[address - lo:address - lo + n]
        raise KeyError(hex(address))
    return by_addr, by_name, read


def romfunc_overrides(ra, funcs):
    """The g_phyFuns entries libphy's phy_get_romfunc_addr (phy_init.o) overwrites, per path:
    [{byte offset: symbol}] for each path from entry to return. It stores g_phyFuns =
    phy_get_romfuncs() through an anchor symbol (the LO12_S of that store), reloads the table
    through the anchor and stores %lo(symbol) addresses into it; a branch on
    chip726_phyrom_version_num() picks one of two override blocks."""
    fn = next(f for f in funcs if f.member == "phy_init.o" and f.name == "phy_get_romfunc_addr")
    anchor, after_call = None, False
    for ins in fn.insns:
        if any(t == "CALL" and s == "phy_get_romfuncs" for t, s in ins.relocs):
            after_call = True
        elif after_call and ins.op == "sw" and ins.ops[:1] == ["a0"]:
            anchor = next(s for t, s in ins.relocs if t == "LO12_S")
            break
    if anchor is None:
        raise SystemExit("phy_get_romfunc_addr: no g_phyFuns = phy_get_romfuncs() store")
    infos = [ra.classify(fn, i, fn.text_labels) for i in range(len(fn.insns))]
    paths = []

    def walk(i, regs, stores, seen):
        while i is not None and i < len(fn.insns):
            if i in seen:
                raise SystemExit("phy_get_romfunc_addr: a loop")
            seen = seen | {i}
            ins, info = fn.insns[i], infos[i]
            lo = [s for t, s in ins.relocs if t in ("HI20", "LO12_I")]
            rd = ins.ops[0] if ins.ops else None
            if ins.op == "sw":
                base = ra.base_of(ins.ops)
                if regs.get(base) == ("tbl",) and regs.get(rd, ("",))[0] == "sym":
                    off = int(ins.ops[1].split("(")[0] or 0, 0)
                    stores = {**stores, off: regs[rd][1]}
            elif info[0] in ("call", "icall"):
                regs = {r: v for r, v in regs.items() if r not in ra.CLOBBER}
            elif ins.op == "lw" and regs.get(ra.base_of(ins.ops)) == ("addr",) and ins.ops[1].startswith("0("):
                regs = {**regs, rd: ("tbl",)}
            elif rd and info[0] == "op":
                regs = dict(regs)
                regs.pop(rd, None)
                if anchor in lo and ins.op in ("mv", "addi", "lui"):
                    regs[rd] = ("addr",)
                elif lo and not lo[0].startswith(".L") and ins.op in ("mv", "addi", "lui"):
                    regs[rd] = ("sym", lo[0])
            succ = info[5]
            if info[0] in ("ret", "tail", "itail"):
                paths.append(stores)
                return
            if len(succ) > 1:
                for s in succ[1:]:
                    walk(s, regs, stores, seen)
            i = succ[0] if succ else None
        paths.append(stores)

    walk(0, {}, {}, frozenset())
    return paths


def phyfun_table(ra, funcs, archive_reads):
    """{phyfun_slot_<off>: sorted a-register indices}, with the routine(s) behind each slot.

    g_phyFuns = phy_get_romfuncs() (ROM 0x4003c7f2: `lw a0, rom_phyFuns`), and rom_phyFuns is
    initialised ROM data holding &g_phyFuns_instance, whose initialised .data_phyrom words are
    ROM routine addresses. phy_get_romfunc_addr then overwrites some entries with libphy (or
    ROM-linked) symbols, on two paths (romfunc_overrides). A slot's candidate routines are
    its ROM word's routine on paths that leave it alone and the stored symbol on paths that
    overwrite it; the entry is the intersection of their reads. A ROM word is the ROM body;
    when a pinned archive also defines that name, its reads are intersected in (a lower bound
    either way). A stored symbol is the archive body if a pinned archive defines it (that is
    what the link uses), else the ROM body of that name. An unresolved or variadic candidate
    leaves the slot out."""
    rom = rom_elf()
    by_addr, by_name, read = _elf_symbols(rom)
    table_addr = by_name["g_phyFuns_instance"][0]
    pointer = by_name["rom_phyFuns"][0]
    if struct.unpack("<I", read(pointer, 4))[0] != table_addr:
        raise SystemExit("rom_phyFuns does not point at g_phyFuns_instance")
    words = struct.unpack(f"<{(pointer - table_addr) // 4}I", read(table_addr, pointer - table_addr))
    text = subprocess.run([OBJDUMP, "-d", str(rom)], capture_output=True, text=True, check=True).stdout
    paths = romfunc_overrides(ra, funcs)
    # Only the bodies a slot can hold are analysed (the whole ROM takes minutes).
    wanted = {n for w in words[:PHYFUN_SLOTS // 4] for n in by_addr.get(w, [])}
    wanted |= {sym for stores in paths for sym in stores.values()}
    rom_reads = _reads(ra, [f for f in _parsed(ra, text, "rom") if f.name in wanted])
    table, provenance = {}, {}
    for off in range(0, min(PHYFUN_SLOTS, 4 * len(words)), 4):
        candidates = []
        for stores in paths:
            if off in stores:
                sym = stores[off]
                regs = archive_reads.get(sym, rom_reads.get(sym, "missing"))
                candidates.append((sym, "archive" if sym in archive_reads else "rom", regs))
            else:
                names = by_addr.get(words[off // 4], [])
                if not names:
                    candidates.append((hex(words[off // 4]), "rom", "missing"))
                    continue
                name = names[0]
                regs = rom_reads.get(name, "missing")
                if name in archive_reads and regs not in (None, "missing"):
                    other = archive_reads[name]
                    regs = None if other is None else regs & other
                candidates.append((name, "rom", regs))
        label = f"phyfun_slot_{off}"
        provenance[label] = sorted({(c[0], c[1]) for c in candidates})
        if any(c[2] in (None, "missing") for c in candidates):
            continue
        common = set.intersection(*(c[2] for c in candidates))
        if common:
            table[label] = sorted(common)
    return table, provenance


def osi_members():
    """{byte offset: (member, declared a-register indices or None if variadic)} of ESP-IDF's
    wifi_osi_funcs_t for the ESP32-C3: the struct preprocessed with CONFIG_IDF_TARGET_ESP32C3
    (its #if blocks drop members for other targets), every member one word (pointers and the
    int32_t _version/_magic, which get no entry). A 64-bit parameter takes an even-aligned
    register pair."""
    text = OSI_HEADER.read_text()
    body = text[text.index("typedef struct wifi_osi_funcs_t {"):]
    body = body[:body.index("} wifi_osi_funcs_t;") + len("} wifi_osi_funcs_t;")]
    pre = subprocess.run(["riscv32-esp-elf-gcc", "-E", "-P", "-DCONFIG_IDF_TARGET_ESP32C3=1", "-x", "c", "-"],
                         input=body, capture_output=True, text=True, check=True).stdout
    inner = pre[pre.index("{") + 1:pre.rindex("}")]
    out = {}
    for index, member in enumerate(m.strip() for m in inner.split(";") if m.strip()):
        f = re.match(r"^.*?\(\s*\*\s*(\w+)\s*\)\s*\((.*)\)$", " ".join(member.split()))
        if not f:
            if not re.match(r"^int32_t _\w+$", " ".join(member.split())):
                raise SystemExit(f"wifi_osi_funcs_t: unexpected member {member!r}")
            continue
        params, depth, cur = [], 0, ""
        for ch in f.group(2):
            depth += ch == "("
            depth -= ch == ")"
            if ch == "," and depth == 0:
                params.append(cur.strip())
                cur = ""
            else:
                cur += ch
        params.append(cur.strip())
        params = [x for x in params if x not in ("", "void")]
        if "..." in params:
            out[4 * index] = (f.group(1), None)
            continue
        regs = []
        for x in params:
            if re.search(r"\b(u?int64_t|long long|double)\b", x) and "*" not in x:
                k = len(regs) + (len(regs) & 1)
                regs += [k, k + 1]
            else:
                regs.append(len(regs))
        out[4 * index] = (f.group(1), [r for r in regs if r < 8])
    return out


def osi_impl_snapshot(ra, elf):
    """The routine in each word of g_wifi_osi_funcs (esp_adapter.c's initialiser) in a built
    ESP-IDF image, and the a-registers its object code provably reads (_reads rules)."""
    by_addr, by_name, read = _elf_symbols(elf)
    base, size = by_name["g_wifi_osi_funcs"]
    words = struct.unpack(f"<{size // 4}I", read(base, size))
    slots = {}
    for off, word in enumerate(words):
        off *= 4
        names = sorted(by_addr.get(word, []))
        if not names:
            slots[str(off)] = dict(impl=None, word=hex(word))
            continue
        name = names[0]
        lo, n = by_name[name]
        text = subprocess.run([OBJDUMP, "-d", f"--start-address={lo:#x}", f"--stop-address={lo + n:#x}", str(elf)],
                              capture_output=True, text=True, check=True).stdout
        reads = _reads(ra, [f for f in _parsed(ra, text, "image") if f.name in names])
        regs = reads.get(name)
        slots[str(off)] = dict(impl=name, reads=None if regs is None else sorted(regs))
    digest = hashlib.sha256(Path(elf).read_bytes()).hexdigest()
    shown = str(Path(elf).resolve()).replace(str(Path.home()), "~")
    return dict(elf=shown, elf_sha256=digest, slots=slots)


def osi_table(snapshot):
    """{osi_slot_<off>: sorted a-register indices} and per-label provenance ("impl" or
    "declared"). The implementation's reads, cut to the declared parameters, where the image
    has a routine in that word; the declared parameters where it has none (a NULL word)."""
    table, provenance = {}, {}
    for off, (member, declared) in sorted(osi_members().items()):
        if off >= OSI_SLOTS or declared is None:
            continue
        label = f"osi_slot_{off}"
        slot = snapshot["slots"].get(str(off))
        if slot and slot["impl"]:
            if slot["reads"] is None:
                continue  # a variadic implementation
            regs = sorted(set(slot["reads"]) & set(declared))
            provenance[label] = ["impl", member, slot["impl"]]
        else:
            regs = declared
            provenance[label] = ["declared", member, None]
        if regs:
            table[label] = regs
    return table, provenance


def generate(osi_elf=None):
    ra = _load(ROOT / "tools/retail_arity.py", "retail_arity_for_calleeargs")
    archives = [line.split()[1] for line in (ROOT / "sdk/c3-radio-archives.sha256").read_text().splitlines()
                if line.strip()]
    funcs = []
    for rel in archives:
        funcs += ra.load(IDF / rel)
    archive_reads = _reads(ra, funcs)
    table = {name: sorted(regs) for name, regs in archive_reads.items() if regs}
    phy, phy_prov = phyfun_table(ra, funcs, archive_reads)
    snapshot = osi_impl_snapshot(ra, osi_elf) if osi_elf else json.loads(SLOTS.read_text())["osi_image"]
    osi, osi_prov = osi_table(snapshot)
    clash = (set(phy) | set(osi)) & set(table)
    if clash:
        raise SystemExit(f"slot labels clash with archive names: {sorted(clash)}")
    table.update(phy)
    table.update(osi)
    return dict(sorted(table.items())), snapshot, dict(phyfun=phy_prov, osi=osi_prov)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--osi-elf", type=Path, help="re-read g_wifi_osi_funcs from this built image "
                        f"(default: the snapshot in {SLOTS.name}; it was taken from {DIAGNOSTIC_ELF.relative_to(ROOT)})")
    parser.add_argument("--update", action="store_true",
                        help="with --osi-elf: allow a snapshot from an image whose SHA-256 differs from the recorded one")
    args = parser.parse_args()
    if args.osi_elf is not None:
        recorded = json.loads(SLOTS.read_text())["osi_image"]["elf_sha256"] if SLOTS.is_file() else None
        current = hashlib.sha256(args.osi_elf.read_bytes()).hexdigest()
        print(f"osi image {args.osi_elf}: sha256 {current}; recorded {recorded}")
        if recorded is not None and current != recorded and not args.update:
            print("refusing to replace the osi snapshot from a different image; pass --update to accept it",
                  file=sys.stderr)
            return 1
    table, snapshot, provenance = generate(args.osi_elf)
    # One callee per line, so a regeneration diffs by callee.
    text = "{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(table.items())) + "\n}\n"
    slots = dict(provenance=provenance, osi_image=snapshot)
    slots_text = json.dumps(slots, indent=1, sort_keys=True) + "\n"
    if args.check:
        stale = [p.name for p, t in ((OUT, text), (SLOTS, slots_text)) if not p.is_file() or p.read_text() != t]
        if stale:
            print(f"{', '.join(stale)} stale: regenerate with calleeargs_live.py", file=sys.stderr)
            return 1
        print(f"{OUT.name} up to date ({len(table)} callees)")
        return 0
    OUT.write_text(text)
    SLOTS.write_text(slots_text)
    print(f"wrote {OUT.name}: {len(table)} callees ({len(provenance['phyfun'])} phyfun slots resolved, "
          f"{sum(k.startswith('phyfun_slot_') for k in table)} with entries; "
          f"{sum(k.startswith('osi_slot_') for k in table)} osi slots with entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
