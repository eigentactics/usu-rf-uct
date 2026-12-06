#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers each libbtdm_app fixture callback really receives (mesh_live_args.py for btdm).

The wave53..wave57 stubs record a0 and a1 of every callee by default (their ARITY
table names a few exceptions). That compares a dead a1 for callees taking zero or
one argument (whatever each image last left there; a searched case exposes it as a
false divergence) and never compares a2..a7 of wider callees.

This derives the argument registers from object code instead:

* the fixture's table slots are resolved to the routines they hold: ip_slot_<off>,
  mod_slot_<off> and plf_slot_<off> are entry <off> of r_ip_funcs_ro,
  r_modules_funcs_ro and r_plf_funcs_ro (relocations in ip_funcs.o,
  modules_funcs.o and plf_funcs.o), and osi_slot_<off> is the member at byte <off>
  of ESP-IDF's struct osi_funcs_t (components/bt/controller/esp32c3/bt.c), whose
  declared parameter count is used;
* a routine's live-in a-registers come from backward liveness over its retail
  disassembly: the libbtdm_app.a body if the archive defines it (that is what the
  link uses), else the body in the ESP32-C3 ROM ELF (esp-rom-elfs, rev3).

Liveness is computed twice: with calls to routines of unknown body using every
argument register (an over-approximation of the true set) and using none (an
under-approximation). Calls through a ROM table slot inside a body are resolved to
the routine in that slot (table_calls), so they are not unknown. The recorded set is
the stubs' default a0/a1 minus registers outside the over-approximation (provably
dead), plus the under-approximation (provably read); osi slots use the declared
osi_funcs_t parameters. Where that equals a0/a1 nothing is written.
Variadic routines (prologue spills a7)
are left out. Writes btdm_live_args.json: {callback: [register indices]}.

  python3 oracle/rv32/btdm_live_args.py [--under OUT.json]

--under OUT.json also writes, for every wave53..57 stub, the under-approximation alone (the
registers provably read: "under"), the over-approximation ("over") and where they come from
("source": "liveness", "declared" for osi slots, whose registers are the osi_funcs_t
parameters, not liveness, or "unresolved"). btdm_live_args.json is written as without it.

  python3 oracle/rv32/btdm_live_args.py --calleeargs [--check]

writes (or, with --check, compares and exits 1 if stale) calleeargs_btdm.json instead of
btdm_live_args.json: {stub: under-approximation} for every stub resolved by liveness with a
non-empty set. calleeargs reads it for the BT families' dropped registers (section-calleeargs.md,
round 3).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mesh_live_args as M  # noqa: E402

IDF = Path.home() / "esp/esp-idf"
LIB = IDF / "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"
BT_C = IDF / "components/bt/controller/esp32c3/bt.c"


def rom_elf(name="esp32c3_rev3_rom.elf"):
    """The ESP32-C3 ROM ELF from esp-rom-elfs: ESP_ROM_ELF_DIR (set by ESP-IDF's export.sh), else the newest
    version under $IDF_TOOLS_PATH or ~/.espressif. FileNotFoundError says what to install when it is absent."""
    found = []
    if os.environ.get("ESP_ROM_ELF_DIR"):
        found.append(Path(os.environ["ESP_ROM_ELF_DIR"]) / name)
    for tools in (os.environ.get("IDF_TOOLS_PATH"), str(Path.home() / ".espressif")):
        if tools:
            found += sorted((Path(tools) / "tools/esp-rom-elfs").glob(f"*/{name}"), reverse=True)
    for path in found:
        if path.is_file():
            return path
    raise FileNotFoundError(f"ROM ELF not found ({name}; install esp-rom-elfs: ESP-IDF's install.sh installs it, "
                            "or set ESP_ROM_ELF_DIR)")


ROM = rom_elf()
TABLES = {"ip": ("ip_funcs.o", "r_ip_funcs_ro"), "mod": ("modules_funcs.o", "r_modules_funcs_ro"),
          "plf": ("plf_funcs.o", "r_plf_funcs_ro")}
SECTION = re.compile(r"^Disassembly of section \S+:")
SYMBOL = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")
INSN = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
TARGET = re.compile(r"<([^>+]+)>")
A = [f"a{i}" for i in range(8)]
WRAP = {"ip": 4096, "mod": 2048, "plf": 1024, "osi": 1024}  # ip: entries 512.. have own stubs
ANY_RELOC = re.compile(r"^\s*[0-9a-f]+:\s+R_RISCV_(HI20|LO12_I|LO12_S)\s+(\S+)")
# The table pointers: archive symbols, and their fixed RAM addresses in the ROM (esp32c3.rom.ld).
POINTERS = {"r_ip_funcs_p": "ip", "r_modules_funcs_p": "mod", "r_osi_funcs_p": "osi", "r_plf_funcs_p": "plf"}
ROM_POINTERS = {0x3fcdff8c: "ip", 0x3fcdff88: "mod", 0x3fcdff84: "osi", 0x3fcdff80: "plf"}
CALLEEARGS_OUT = HERE / "calleeargs_btdm.json"
MEM = re.compile(r"^(\w+),\s*(-?\d+)\((\w+)\)$")


class Known(dict):
    """Callee live-in sets; a callee of unknown body uses `default`."""
    def __init__(self, items=(), default=()):
        super().__init__(items)
        self.default = default

    def get(self, key, default=None):
        return super().get(key, self.default)


def parse(dump, local_labels=True):
    """{symbol: [insn]}; a call's target comes from its relocation or its <symbol> annotation."""
    funcs, cur = {}, None
    for line in dump.splitlines():
        if SECTION.match(line):
            cur = None
            continue
        m = SYMBOL.match(line)
        if m:
            if m.group(2).startswith(".L") and cur is not None:
                continue
            cur = funcs.setdefault(m.group(2), [])
            continue
        if cur is None:
            continue
        r = M.RELOC.match(line)
        if r and cur:
            cur[-1]["reloc"] = r.group(3).split("+")[0]
            continue
        r = ANY_RELOC.match(line)
        if r and cur:
            cur[-1].setdefault("syms", []).append(r.group(2).split("+")[0])
            continue
        m = INSN.match(line)
        if m:
            raw = m.group(4).split("#")[0]
            t = TARGET.search(raw)
            ops = raw.split("<")[0].strip()
            ins = dict(addr=int(m.group(1), 16), mn=m.group(3), ops=ops, reloc=None)
            if t and m.group(3) in ("jal", "c.jal") and not t.group(1).startswith(".L"):
                ins["reloc"] = t.group(1)
            cur.append(ins)
    return {k: v for k, v in funcs.items() if v}


def table_calls(insns):
    """{instruction index: (prefix, offset)} for calls and tail calls through a ROM table slot.

    Tracks, in address order, registers holding a table pointer's address (lui of the
    pointer symbol in the archive, its fixed RAM address in the ROM), the table base
    (a load through that address), a base plus constant, and a slot (a load from the
    base). Registers are forgotten when redefined and, for a0-a7/t0-t6/ra, at calls."""
    prov, out = {}, {}
    for i, ins in enumerate(insns):
        mn, ops = ins["mn"], ins["ops"].replace(" ", "")
        rs = ops.split(",") if ops else []
        syms = ins.get("syms", [])
        rd = rs[0] if rs else None
        new = None
        if mn in ("lui", "c.lui") and len(rs) == 2:
            ptr = next((POINTERS[x] for x in syms if x in POINTERS), None)
            new = ("addr", ptr) if ptr else ("const", (int(rs[1], 16) << 12) & 0xffffffff)
        elif mn in ("addi", "c.addi", "c.li", "li") and len(rs) >= 2:
            if mn in ("c.li", "li"):
                new = ("const", int(rs[-1], 0) & 0xffffffff)
            else:
                base = prov.get(rs[1] if mn == "addi" else rs[0])
                if base and base[0] == "const":
                    new = ("const", (base[1] + int(rs[-1], 0)) & 0xffffffff)
                elif base and base[0] == "addr" and syms:
                    new = base
        elif mn in ("lw", "c.lw"):
            m = MEM.match(ops)
            if m:
                off, base = int(m.group(2)), prov.get(m.group(3))
                ptr = next((POINTERS[x] for x in syms if x in POINTERS), None)
                if base and base[0] == "addr" and ptr == base[1]:
                    new = ("tbl", ptr, 0)
                elif base and base[0] == "const" and (base[1] + off) & 0xffffffff in ROM_POINTERS:
                    new = ("tbl", ROM_POINTERS[(base[1] + off) & 0xffffffff], 0)
                elif base and base[0] == "tbl":
                    new = ("slot", base[1], base[2] + off)
        elif mn in ("add", "c.add") and len(rs) >= 2:
            a, b = (prov.get(rs[1]), prov.get(rs[2])) if mn == "add" else (prov.get(rs[0]), prov.get(rs[1]))
            for x, y in ((a, b), (b, a)):
                if x and y and x[0] == "tbl" and y[0] == "const":
                    new = ("tbl", x[1], x[2] + (y[1] if y[1] < 0x80000000 else y[1] - (1 << 32)))
        elif mn in ("c.mv", "mv") and len(rs) == 2:
            new = prov.get(rs[1])
        if mn in ("jalr", "c.jalr", "c.jr"):
            base = rs[-1].split("(")[1].rstrip(")") if mn == "jalr" and "(" in rs[-1] else rs[-1] if mn == "jalr" else rs[0]
            p = prov.get(base)
            if p and p[0] == "slot":
                out[i] = (p[1], p[2])
            for r in M.CALL_CLOBBER:
                prov.pop(r, None)
            continue
        if mn in ("jal", "c.jal") and ins.get("reloc"):
            for r in M.CALL_CLOBBER:
                prov.pop(r, None)
            continue
        if rd and mn not in M.STORES and mn not in M.BRANCHES:
            if new is None:
                prov.pop(rd, None)
            else:
                prov[rd] = new
    return out


def graph_of(insns, slots):
    """mesh_live_args.cfg, with calls through a ROM table slot named after the routine in
    that slot (osi slots after the osi_funcs_t member); an unrelocated slot stays unknown."""
    g = M.cfg(insns)
    for i, (prefix, off) in table_calls(insns).items():
        if prefix == "osi":
            callee = f"osi_slot_{off}"
        else:
            callee = slots[prefix][0].get(off)
        uses, defs, succ, _, call = g[i]
        g[i] = (uses, defs, succ, callee, call)
    return g


def variadic(insns):
    return any(i["mn"] in ("sw", "c.swsp") and i["ops"].startswith("a7,") and "(sp)" in i["ops"] for i in insns[:40])


def fixpoint(graphs, default, fixed=None):
    fixed = fixed or {}
    known = Known(fixed, default=default)
    for _ in range(60):
        new = {name: sorted(r for r in M.live_in(g, known) if r in A) for name, g in graphs.items()}
        new.update(fixed)
        if new == dict(known):
            break
        known = Known(new, default)
    return dict(known)


def table(work, member, symbol):
    path = Path(work) / member
    out = subprocess.check_output(["riscv32-esp-elf-readelf", "-rW", path], text=True)
    slots, inside = {}, False
    sections = subprocess.check_output(["riscv32-esp-elf-readelf", "-SW", path], text=True)
    size = next(int(line.split()[-6], 16) for line in sections.splitlines() if f".rodata.{symbol} " in line + " "
                and "PROGBITS" in line)
    for line in out.splitlines():
        if line.startswith("Relocation section"):
            inside = f"'.rela.rodata.{symbol}'" in line
            continue
        parts = line.split()
        if inside and len(parts) >= 5 and parts[2] == "R_RISCV_32":
            slots[int(parts[0], 16)] = parts[4]
    return slots, size


def osi_slots():
    text = BT_C.read_text()
    body = text[text.index("struct osi_funcs_t {") + len("struct osi_funcs_t {"):]
    body = body[:body.index("};")]
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    out = {}
    for index, member in enumerate(m.strip() for m in body.split(";") if m.strip()):
        f = re.search(r"\(\s*\*\s*\w+\s*\)\s*\((.*)\)\s*$", member, re.S)
        if not f:
            continue
        params = [p.strip() for p in f.group(1).split(",") if p.strip() not in ("", "void")]
        regs = []
        for p in params:
            if re.search(r"\b(u?int64_t|long long|double)\b", p) and "*" not in p:
                regs += [len(regs) + (len(regs) & 1), len(regs) + (len(regs) & 1) + 1]
            else:
                regs.append(len(regs))
        out[f"osi_slot_{index * 4}"] = regs
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    under_out, calleeargs_mode, check = None, False, False
    rest = list(argv)
    while rest:
        opt = rest.pop(0)
        if opt == "--under" and rest:
            under_out = Path(rest.pop(0))
        elif opt == "--calleeargs":
            calleeargs_mode = True
        elif opt == "--check" and calleeargs_mode:
            check = True
        else:
            raise SystemExit("usage: btdm_live_args.py [--under OUT.json] | --calleeargs [--check]")
    archive, rom = {}, {}
    with tempfile.TemporaryDirectory() as work:
        for member in subprocess.check_output(["ar", "t", LIB], text=True).split():
            path = Path(work) / member
            path.write_bytes(subprocess.check_output(["ar", "p", LIB, member]))
            dump = subprocess.check_output(["riscv32-esp-elf-objdump", "-d", "-r", "-M", "no-aliases", path], text=True)
            for name, insns in parse(dump).items():
                archive.setdefault(name, insns)
        slots = {prefix: table(work, member, sym) for prefix, (member, sym) in TABLES.items()}
        # btdm_cca_feature_enable (arch_main.o) copies r_cca_funcs_ro (156 bytes) over
        # r_ip_funcs_p + 0x944 at run time: those ip entries hold the cca routines.
        cca, cca_size = table(work, "ip_funcs.o", "r_cca_funcs_ro")
        ip, ip_size = slots["ip"]
        for off, sym in cca.items():
            ip[0x944 + off] = sym
    dump = subprocess.check_output(["riscv32-esp-elf-objdump", "-d", "-M", "no-aliases", ROM], text=True)
    rom = parse(dump)
    bodies = {**{k: v for k, v in rom.items()}, **archive}  # the archive's definition wins at link time
    graphs = {k: graph_of(v, slots) for k, v in bodies.items() if not variadic(v)}
    osi_fixed = {name: [f"a{i}" for i in regs] for name, regs in osi_slots().items()}
    over = fixpoint(graphs, A, osi_fixed)
    under = fixpoint(graphs, (), osi_fixed)
    callbacks = {}
    # The fixture tables wrap: ip/mod slot names repeat every 512 entries and osi/plf
    # names every 256 (verify.py fills entry i with <prefix>_slot_<(i % N) * 4>), so
    # one stub name stands for every table entry that aliases onto it.
    # A table entry without a relocation (r_ip_funcs_ro has a tail that is filled at
    # run time) is a routine of unknown body: every name aliasing onto it is unresolved.
    for prefix, (entries, size) in slots.items():
        wrap = WRAP[prefix]
        for off in range(0, size, 4):
            name = f"{prefix}_slot_{off % wrap}"
            callbacks.setdefault(name, []).append(entries.get(off, "<no relocation>"))
    result, unresolved = {}, []
    names = set(archive) | set(rom)
    import wave53_callbacks, wave54_callbacks, wave55_callbacks, wave56_callbacks, wave57_callbacks
    stubs = set()
    for mod in (wave53_callbacks, wave54_callbacks, wave55_callbacks, wave56_callbacks, wave57_callbacks):
        stubs |= set(mod.CALLBACKS)
    osi = osi_slots()
    under_only = {}
    for cb in sorted(stubs):
        if cb.startswith("osi_slot_"):
            if cb in osi:
                under_only[cb] = dict(under=osi[cb], over=osi[cb], source="declared")
            if cb in osi and osi[cb] != [0, 1]:
                result[cb] = osi[cb]
            continue
        syms = callbacks.get(cb, [cb] if cb in names else [])
        if not syms or any(sym not in graphs for sym in syms):
            under_only[cb] = dict(under=[], over=list(range(8)), source="unresolved", routines=syms)
            unresolved.append(cb)
            continue
        # Over every routine the name can stand for: the union of the over-approximations
        # and the intersection of the under-approximations.
        o = sorted({int(r[1]) for sym in syms for r in over[sym]})
        u = sorted(set.intersection(*({int(r[1]) for r in under[sym]} for sym in syms)))
        # Keep the default a0/a1 except where provably dead (outside the over-
        # approximation), and add every provably live register (the under-approximation).
        under_only[cb] = dict(under=u, over=o, source="liveness", routines=sorted(set(syms)))
        regs = sorted(({0, 1} & set(o)) | set(u))
        if regs != [0, 1]:
            result[cb] = regs
    if calleeargs_mode:
        # calleeargs' lower bound for the BT families (wave53..57): the under-approximation of
        # every stub resolved by liveness, empty sets left out. osi slots are not in it (their
        # registers are declared, not read); neither are unresolved stubs.
        found = {cb: u["under"] for cb, u in sorted(under_only.items()) if u["source"] == "liveness" and u["under"]}
        text = "{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in found.items()) + "\n}\n"
        if check:
            if not CALLEEARGS_OUT.is_file() or CALLEEARGS_OUT.read_text() != text:
                print(f"{CALLEEARGS_OUT.name} stale: regenerate with btdm_live_args.py --calleeargs", file=sys.stderr)
                return 1
            print(f"{CALLEEARGS_OUT.name} up to date ({len(found)} stubs)")
            return 0
        CALLEEARGS_OUT.write_text(text)
        print(f"wrote {CALLEEARGS_OUT.name}: {len(found)} stubs")
        return 0
    (HERE / "btdm_live_args.json").write_text(json.dumps(dict(sorted(result.items())), separators=(",", ":")) + "\n")
    if under_out is not None:
        under_out.write_text(json.dumps(dict(sorted(under_only.items())), indent=0, sort_keys=True) + "\n")
        print(f"{len(under_only)} stubs written to {under_out}")
    narrow = sum(len(v) < 2 for v in result.values())
    print(f"{len(stubs)} stubs; {len(result)} written ({narrow} narrower, {len(result) - narrow} wider than a0/a1); "
          f"{len(unresolved)} unresolved (keep the default)")


if __name__ == "__main__":
    sys.exit(main())
