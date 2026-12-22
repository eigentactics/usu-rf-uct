#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy domain screen (ii), input: the argument values default-build callers pass to each libphy body.

The libphy counterpart of tools/mesh_caller_args.py (libmesh screen (ii)), built for audit A-1222's
follow-up (evidence/c3-snowball-08/phy-argscreen/README.md). For every graded libphy body:

  sites      every direct call or tail call in the pinned archives, per call site, with each argument
             register's constants (tools/mesh_caller_args.py's forward may-analysis over the caller's
             retail code), "addr" for the address of a symbol or stack slot, or null (unknown);
  live       the argument registers the body may read at entry: backward liveness over its retail code
             (oracle/rv32/mesh_live_args.py's dataflow, conservative: a call to a callee outside the
             archives or through a pointer reads a0..a7, a return reads a0), iterated over every function
             of the archives;
  unconstrained  the reasons the body admits every argument, as in mesh_caller_args.py: public (an
             ESP-IDF public header declares it), idf_source (ESP-IDF source or a linker script outside the
             prebuilt libraries names it), address_taken (a non-call relocation anywhere in a default-build
             archive resolves to its first byte), no_default_caller.

Differences from mesh_caller_args.py, each with a control in tools/test_phy_arg_domain.py:

* Anchor- and addend-aware. Every relocation is resolved through the object's symbol table to (section,
  offset) and from there to the function at that offset, so a call or an address taken through a
  section symbol, a local label or SYMBOL+ADDEND is attributed to the function it lands in
  (`anchor_resolution` in the output counts them; on the pinned archives every call names its callee).
  A direct jump or call without a relocation that leaves its function is an error.
* Executable sections of every kind (.text.*, .iram1*, .wifi*iram*), not only .text.
* Pass-through constant propagation. A register that holds the caller's own incoming argument
  unchanged at the call site takes the values the caller's own default-build sites pass there
  (per site, so registers stay correlated), when the caller is itself constrained; otherwise it is
  unknown. Iterated to a fixpoint; a cycle stays unknown.
* Default-build archives. The Wi-Fi archives (esp_wifi), libphy and libbtbb (esp_phy), libcoexist
  (esp_coex) and libbtdm_app (bt; the BT domain is the default sdkconfig plus CONFIG_BT_ENABLED,
  coordinator 2026-12-21). Not default: librftest.a and libbttestmode.a
  (CONFIG_ESP_PHY_ENABLE_CERT_TEST, default n) and libbtdm_app_flash.a (RUN_IN_FLASH_ONLY, default n,
  archive-level disabled-by-esp-idf 2026-12-22): their sites are listed apart and never widen a set.
* ROM. The C3 ROM (any revision) cannot name a flash or IRAM body: ROM code reaches one only through
  a pointer that some image stores, and storing it needs a relocation that resolves to the body (or
  an ESP-IDF source naming it), so such a body is address_taken or idf_source here
  (evidence/c3-snowball-08/libphy/README-desk.md, "ROM slots"). `rom_ld` lists, per body, the
  ESP32-C3 ROM linker scripts that assign its name. Those are plain assignments, not PROVIDE()s, so
  when a script is linked it overrides the libphy definition and image references bind to the ROM
  address (review 73). esp32c3.rom.eco3.ld is linked with the default CONFIG_ESP32C3_REV_MIN (3);
  esp32c3.rom.eco7.ld only with REV_MIN >= 101 (non-default), where it removes entries into the libphy
  body rather than adding any. The default-build domain here is REV_MIN 3. For a body bound by a
  default-linked script (eco3), the caller domain is the ROM-override image's (rulings 2026-12-18 and
  2026-12-22; `rom_bound`, see rom_bound()). There, the image's direct calls reach the C (they are the
  census sites). g_phyFuns slots stay ROM (tools/rom-override/rom_override.py), so ROM code reaches the C
  only through an override table_init slot, and none exists for libphy. A ROM_ONLY body stays on ROM,
  so no caller reaches its C.

Values from the PHY NVS namespace (calibration data) are loads, so a register carrying one is unknown at
the site and the body admits any value there (PHY-namespace ruling, 2026-12-18).

    . $IDF_PATH/export.sh
    python3 -B tools/phy_caller_args.py --out oracle/rv32/phy_caller_args.json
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
sys.path.insert(0, str(ROOT / "oracle" / "rv32"))
import retail_arity as ra  # noqa: E402
import mesh_caller_args as mca  # noqa: E402

LIBDIRS = {
    "components/esp_wifi/lib/esp32c3": None,
    "components/esp_phy/lib/esp32c3": None,
    "components/esp_coex/lib/esp32c3": None,
    "components/bt/controller/lib_esp32c3_family/esp32c3": None,
}
NON_DEFAULT = {"librftest.a": "CONFIG_ESP_PHY_ENABLE_CERT_TEST (default n)",
               "libbttestmode.a": "CONFIG_ESP_PHY_ENABLE_CERT_TEST (default n)",
               "libbtdm_app_flash.a": "BT_CTRL_RUN_IN_FLASH_ONLY (default n)"}
CALL_RELOCS = {"R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL", "R_RISCV_RVC_JUMP"}
# Relocations that do not name a target address of their own
NO_TARGET = {"R_RISCV_RELAX", "R_RISCV_ALIGN", "R_RISCV_PCREL_LO12_I", "R_RISCV_PCREL_LO12_S",
             "R_RISCV_BRANCH", "R_RISCV_RVC_BRANCH", "R_RISCV_ADD8", "R_RISCV_ADD16", "R_RISCV_ADD32",
             "R_RISCV_SUB8", "R_RISCV_SUB16", "R_RISCV_SUB32", "R_RISCV_SUB6", "R_RISCV_SET6",
             "R_RISCV_SET8", "R_RISCV_SET16", "R_RISCV_SET32", "R_RISCV_SET_ULEB128", "R_RISCV_SUB_ULEB128",
             "R_RISCV_NONE"}
EXEC_SECTION = re.compile(r"^\.(text|iram1|wifi\w*iram|wifirxiram|wifislprxiram|wifislpiram|wifiextrairam|"
                          r"wifi0iram|wifiorslpiram|coexiram|coexsleepiram|phyiram)")
ARG = "arg"  # ("arg", k): the caller's own incoming a<k>, unchanged


def sh(*cmd, cwd=None):
    return subprocess.run(list(cmd), capture_output=True, text=True, check=True, cwd=cwd).stdout


def symbols(readelf_s):
    """[(num, value, size, type, bind, ndx, name)] and {section index: name} from `readelf -sW -SW`."""
    syms, secs = [], {}
    for line in readelf_s.splitlines():
        m = re.match(r"^\s*\[\s*(\d+)\]\s+(\S+)\s+(\w+)\s", line)
        if m:
            secs[int(m[1])] = m[2]
            continue
        m = re.match(r"^\s*(\d+):\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)\s*(\S*)", line)
        if m:
            syms.append((int(m[1]), int(m[2], 16), int(m[3]), m[4], m[5], m[6], m[7]))
    return syms, secs


def relocations(readelf_r):
    """[(section, offset, type, symbol, symbol value, addend)] from `readelf -rW`."""
    out, section = [], None
    for line in readelf_r.splitlines():
        m = re.match(r"^Relocation section '\.rela(\S+)'", line)
        if m:
            section = m[1]
            continue
        m = re.match(r"^([0-9a-f]+)\s+[0-9a-f]+\s+(R_RISCV_\w+)\s+([0-9a-f]+)?\s*(\S+)?\s*([+-])\s*([0-9a-f]+)", line)
        if m and section:
            value = int(m[3], 16) if m[3] else 0
            addend = int(m[6], 16) * (-1 if m[5] == "-" else 1)
            out.append((section, int(m[1], 16), m[2], m[4] or "", value, addend))
    return out


class Object:
    """One archive member: its functions by (section, offset) and its resolved relocations."""

    def __init__(self, archive, path):
        self.archive, self.name = archive, path.name
        syms, secs = symbols(sh("riscv32-esp-elf-readelf", "-sW", "-SW", str(path)))
        self.secs = secs
        self.funcs = {}   # (section name, offset) -> function name (STT_FUNC, defined)
        self.extent = {}  # function name -> (section, start, end)
        bysym = {}
        self.globals = set()  # names this member defines with global or weak binding
        for num, value, size, typ, bind, ndx, name in syms:
            if not ndx.isdigit():
                bysym.setdefault(name, ("UND", 0))
                continue
            sec = secs.get(int(ndx), "?")
            bysym.setdefault(name, (sec, value))
            if bind in ("GLOBAL", "WEAK") and name:
                self.globals.add(name)
            if typ == "FUNC" and name:
                self.funcs.setdefault((sec, value), []).append(name)
                self.extent[name] = (sec, value, value + size)
            if typ == "SECTION":
                bysym[sec] = (sec, 0)
        self.bysym = bysym
        self.relocs = relocations(sh("riscv32-esp-elf-readelf", "-rW", str(path)))

    def resolve_global(self, sym, value, addend, defs):
        """As resolve, but an undefined SYMBOL+ADDEND (addend non-zero) is resolved in the member that
        defines SYMBOL (DEFS: name -> Object), so it lands on the function there (review 73, M3).
        Returns (name, how, defining Object)."""
        name, how = self.resolve(sym, value, addend)
        if how == "external+addend" and sym in defs:
            d = defs[sym]
            sec, base = d.bysym[sym]
            name, how = d.resolve(sym, base, addend)
            return name, how, d
        return name, how, self

    def alias(self, name):
        """The names defined at NAME's first byte (aliases share one body)."""
        sec, lo, _ = self.extent.get(name, (None, 0, 0))
        return self.funcs.get((sec, lo), [name])

    def resolve(self, sym, value, addend):
        """(function name or None, 'start' | 'interior' | 'external' | 'data') for a relocation target."""
        sec, base = self.bysym.get(sym, ("UND", 0)) if sym else ("UND", 0)
        if sec == "UND":
            return (sym, "external") if addend == 0 else (sym, "external+addend")
        off = value + addend
        names = self.funcs.get((sec, off))
        if names:
            return (sym if sym in names else names[0]), "start"
        for fname, (fsec, lo, hi) in self.extent.items():
            if fsec == sec and lo <= off < hi:
                return fname, "interior"
        if EXEC_SECTION.match(sec):
            return None, "code"
        return None, "data"


def load_all(idf):
    """[(archive name, Object, ra.Function list, mesh_live_args graph text)] for every member."""
    out = []
    for d in LIBDIRS:
        for a in sorted(Path(idf, d).glob("*.a")):
            with tempfile.TemporaryDirectory() as tmp:
                sh("riscv32-esp-elf-ar", "x", str(a), cwd=tmp)
                for obj in sorted(Path(tmp).glob("*.o")):
                    o = Object(a.name, obj)
                    dis = sh("riscv32-esp-elf-objdump", "-dr", str(obj))
                    live_dis = sh("riscv32-esp-elf-objdump", "-d", "-r", "-M", "no-aliases", str(obj))
                    rel = sh("riscv32-esp-elf-objdump", "-r", str(obj))
                    symtab = sh("riscv32-esp-elf-readelf", "-sW", "-SW", str(obj))
                    fs = ra.parse(dis, obj.name)
                    tables = ra.jump_tables(rel, symtab)
                    labels = {lb for f in fs for lb in f.labels}
                    for f in fs:
                        f.jump_tables, f.text_labels, f.archive = tables, labels, a.name
                    out.append((a.name, o, fs, live_dis))
    return out


def anchor_fix(o, fs, stats, defs=None):
    """Rewrite each call relocation in FS to the function it resolves to; check unrelocated transfers."""
    by_site = {(sec, off): (typ, sym, val, add) for sec, off, typ, sym, val, add in o.relocs}
    for f in fs:
        sec = f.section
        start = o.extent.get(f.name, (sec, 0, 0))[1]
        for ins in f.insns:
            new = []
            for t, s in ins.relocs:
                key = (sec, start + ins.off)
                if f"R_RISCV_{t}" in CALL_RELOCS and key in by_site:
                    typ, sym, val, add = by_site[key]
                    name, how, _ = o.resolve_global(sym, val, add, defs or {})
                    if how in ("start", "external") and name and name != s:
                        stats["calls_via_anchor"].append(f"{o.archive}:{o.name}:{f.name}+{ins.off:#x}: {sym}+{add} -> {name}")
                        s = name
                    elif how == "interior" and name in o.alias(f.name) and s.startswith(".L"):
                        pass  # a jump inside the function
                    elif how not in ("start", "external"):
                        stats["calls_unresolved"].append(f"{o.archive}:{o.name}:{f.name}+{ins.off:#x} -> {sym}+{add} ({how})")
                new.append((t, s))
            ins.relocs = new
            if ins.op in ("jal", "j") and not ins.relocs and ins.ops:
                try:
                    tgt = int(ins.ops[-1], 16)
                except ValueError:
                    continue
                if tgt not in f.index():
                    stats["unrelocated_transfers"].append(f"{o.archive}:{o.name}:{f.name}+{ins.off:#x}")


def address_taken(o, stats, defs=None):
    """Functions whose first byte some non-call relocation of O resolves to: anchor- and addend-aware
    within O, and, for an undefined SYMBOL+ADDEND, in the member defining SYMBOL (DEFS)."""
    taken = set()
    for sec, off, typ, sym, val, add in o.relocs:
        if typ in CALL_RELOCS or typ in NO_TARGET:
            continue
        name, how, d = o.resolve_global(sym, val, add, defs or {})
        if how == "start" or (how == "external" and name):
            taken.update(d.alias(name) if how == "start" else [name])
            if how == "start" and sym != name:
                stats["address_via_anchor"].append(f"{o.archive}:{o.name}: {sym}+{add} -> {name}")
        elif how == "external+addend":
            taken.add(name)  # SYMBOL+ADDEND with SYMBOL defined nowhere in the archives: count SYMBOL
    return taken


TRACKED = ra.AREGS + tuple(f"s{i}" for i in range(12)) + tuple(f"t{i}" for i in range(7))
SLOT = {r: i for i, r in enumerate(TRACKED)}
MAX_ENVS = 32   # environments kept per program point before they are merged (differing registers -> unknown)
UNK = None


def is_addr(v):
    """An address: "addr:SYMBOL" (a %hi/%lo pair, SYMBOL as the relocation names it, anchors unresolved) or
    "addr:stack" (an sp offset). Never NULL; the screen only asks that a case pass some address."""
    return isinstance(v, str) and v.startswith("addr")


def _merge(envs):
    """One environment covering ENVS: a register that differs between them becomes unknown."""
    envs = list(envs)

    def one(vals):
        if all(v == vals[0] for v in vals):
            return vals[0]
        return "addr:various" if all(map(is_addr, vals)) else UNK
    return tuple(one([e[i] for e in envs]) for i in range(len(TRACKED)))


def call_site_args(fn, want):
    """Relational constant analysis of FN's direct calls: [(callee, offset, [tuple of a0..a7])].

    The state at each instruction is a set of environments (one register file each: an int, "addr" for
    the address of a symbol or stack slot, ("arg", k) for the caller's own incoming a<k> unchanged, or
    None for anything else), so values that paths set together stay together: a call site reached by a
    path passing (32, 6) and one passing (128, 40) gives those two tuples, never (32, 40). More than
    MAX_ENVS environments at a point are merged (registers that differ become unknown). Transfer rules
    are tools/mesh_caller_args.py's (li, lui, mv, addi of a constant; %hi/%lo pairs and sp offsets are
    addresses); a call clobbers a0..a7 and t0..t6."""
    sites = []
    init = [UNK] * len(TRACKED)
    for k in range(8):
        init[k] = (ARG, k)
    init = {"envs": frozenset({tuple(init)})}

    def get(env, r):
        if r == "zero":
            return 0
        i = SLOT.get(r)
        return env[i] if i is not None else UNK

    def transfer(env, ins, kind, rd):
        if kind in ("call", "icall"):
            env = list(env)
            for r in ra.CLOBBER:
                if r in SLOT:
                    env[SLOT[r]] = UNK
            return tuple(env)
        if not rd or rd == "zero" or rd not in SLOT:
            return env
        op, ops = ins.op, ins.ops
        new = UNK
        hi = any(t in ("HI20", "PCREL_HI20") for t, _ in ins.relocs)
        lo = any(t in ("LO12_I", "PCREL_LO12_I") for t, _ in ins.relocs)
        if op in ("lui", "auipc") and hi:
            new = "addr:" + next(sym for t, sym in ins.relocs if t in ("HI20", "PCREL_HI20"))
        elif op in ("addi", "mv") and lo and len(ops) >= 2 and is_addr(get(env, ops[1])):
            new = get(env, ops[1])
        elif op in ("addi", "c.addi4spn") and len(ops) == 3 and ops[1] == "sp" and not ins.relocs:
            new = "addr:stack"
        elif op in ("mv", "c.mv") and len(ops) == 2 and ops[1] == "sp":
            new = "addr:stack"
        elif not ins.relocs:
            if op in ("li", "c.li") and len(ops) == 2 and mca.const_of(ops[1]) is not None:
                new = mca.const_of(ops[1]) & 0xffffffff
            elif op in ("lui", "c.lui") and len(ops) == 2 and mca.const_of(ops[1]) is not None:
                new = (mca.const_of(ops[1]) << 12) & 0xffffffff
            elif op in ("mv", "c.mv") and len(ops) == 2:
                new = get(env, ops[1])
            elif op in ("addi", "c.addi") and len(ops) == 3 and mca.const_of(ops[2]) is not None:
                src = get(env, ops[1])
                if mca.const_of(ops[2]) == 0:
                    new = src  # addi rd, rs, 0 is mv
                elif is_addr(src):
                    new = src  # a field of a global or stack object: still an address
                elif isinstance(src, int):
                    new = (src + mca.const_of(ops[2])) & 0xffffffff
        env = list(env)
        env[SLOT[rd]] = new
        return tuple(env)

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        envs = st["envs"]
        if len(envs) > MAX_ENVS:
            envs = frozenset({_merge(envs)})
        if record and kind in ("call", "tail") and callee and (want is None or callee in want):
            sites.append((callee, ins.off, sorted({e[:8] for e in envs}, key=repr)))
        return {"envs": frozenset(transfer(e, ins, kind, rd) for e in envs)}

    ra._flow(fn, init, step, fn.text_labels)
    return sites


def union(tuples):
    """Per register: the sorted values over TUPLES ("addr" last), or None when any is unknown."""
    out = []
    for k in range(8):
        vals = [t[k] for t in tuples]
        if not vals or any(v is UNK or isinstance(v, tuple) for v in vals):
            out.append(None)
        else:
            out.append(sorted({v for v in vals if isinstance(v, int)}) + ([mca.ADDR] if any(map(is_addr, vals)) else []))
    return out


def propagate(raw, constrained):
    """Resolve ("arg", k) entries. RAW {callee: [site]}, each site {"caller", ..., "tuples": [a0..a7]};
    CONSTRAINED {name: bool}. A tuple entry ("arg", k) takes, per resolved tuple of the caller's own
    sites, that tuple's a<k> (so the caller's registers stay correlated); when the caller is not
    constrained it is unknown. A cycle is unknown. Returns {callee: [resolved site]}."""
    memo, active = {}, set()

    def resolved(name):
        if name in memo:
            return memo[name]
        if name in active:
            return None
        active.add(name)
        out = [expand(s) for s in raw.get(name, ())]
        active.discard(name)
        memo[name] = out
        return out

    def expand(site):
        if not any(isinstance(v, tuple) for t in site["tuples"] for v in t):
            return site
        caller = site["caller"]
        parent = resolved(caller) if constrained.get(caller) else None
        ptuples = [pt for p in parent for pt in p["tuples"]] if parent else None
        out, via = set(), "unconstrained caller" if not parent else f"{caller}'s {len(parent)} sites"
        for t in site["tuples"]:
            if not any(isinstance(v, tuple) for v in t):
                out.add(t)
                continue
            if not ptuples:
                out.add(tuple(UNK if isinstance(v, tuple) else v for v in t))
                continue
            for pt in ptuples:
                out.add(tuple(pt[v[1]] if isinstance(v, tuple) else v for v in t))
        out = sorted(out, key=repr)
        if len(out) > MAX_ENVS:
            out = [_merge([o + (UNK,) * (len(TRACKED) - 8) for o in out])[:8]]
        return dict(site, tuples=out, via=via)

    return {name: resolved(name) for name in raw}


DEFAULT_ROM_SCRIPTS = ("esp32c3.rom.ld", "esp32c3.rom.eco3.ld")   # linked with the default REV_MIN 3


def rom_override_bodies():
    """{symbol: {"table_init": [...], "rom_only": bool}} for the bodies tools/rom-override links in
    place of their mask-ROM binding (bodies.json), with ROM_ONLY (kept on ROM even in the override
    image) read from rom_override.py without importing it."""
    import ast
    here = ROOT / "tools/rom-override"
    rows = json.loads((here / "bodies.json").read_text())["bodies"]
    tree = ast.parse((here / "rom_override.py").read_text())
    rom_only = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ROM_ONLY" for t in node.targets):
            rom_only = {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    return {r["symbol"]: {"table_init": r.get("table_init") or [], "rom_only": r["symbol"] in rom_only,
                          "script": r.get("rom_script")} for r in rows}


def rom_bound(name, rom_ld, override):
    """For a body a default-linked ROM script binds to mask ROM, its caller domain in the ROM-override
    image (2026-12-18 override-image ruling, applied to libphy 2026-12-22):
    - the image's direct call sites now resolve to this C: they are the census sites (the census reads
      relocations, not the link's binding), so nothing changes for them;
    - ROM code reaches this C only through a table slot: the override's own table_init (bodies.json),
      or a slot the image stores the address in (then address_taken already). A table_init slot is
      unconstrained here (rom_table_slot);
    - a ROM_ONLY body stays on ROM in the override image, so no caller reaches this C (rom_only);
    - a bound body the override does not list is reached by nobody (rom_bound_not_overridden).
    None for a body no default-linked script binds."""
    scripts = [x for x in rom_ld.get(name, ()) if x in DEFAULT_ROM_SCRIPTS]
    if not scripts:
        return None
    row = override.get(name)
    reasons = []
    if row is None:
        reasons.append("rom_bound_not_overridden")
    else:
        if row["table_init"]:
            reasons.append("rom_table_slot")
        if row["rom_only"]:
            reasons.append("rom_only")
    return {"scripts": scripts, "override": row is not None, "table_init": row["table_init"] if row else [],
            "rom_only": bool(row and row["rom_only"]), "unconstrained": reasons}


def live_args(loaded, bodies):
    """{name: [k]}: the argument registers each body may read at entry (conservative liveness)."""
    import mesh_live_args as mla
    graphs = {}
    for archive, o, fs, live_dis in loaded:
        if archive in NON_DEFAULT:
            continue
        # mla.parse knows numbered sections (.iram1.3); an unnumbered .iram1 holding several functions
        # (libphy phy_init.o) is named through its function labels
        live_dis = re.sub(r"^(Disassembly of section \.[\w.]*?)(iram1|text):$", r"\1\2.0:", live_dis, flags=re.M)
        for name, insns in mla.parse(live_dis).items():
            if insns and name not in graphs and not name.startswith("."):
                graphs[name] = mla.cfg(insns)
    live, _ = mla.fixpoint(graphs, {}, lambda name: ("a0",), mla.ARGS)
    return {b: live.get(b) for b in bodies}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--bodies", help="JSON list of body names (default: the ledger's libphy.a entries)")
    args = ap.parse_args()
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
    if args.bodies:
        bodies = set(json.loads(Path(args.bodies).read_text()))
    else:
        ledger = json.loads((ROOT / "ledger" / "esp32c3.json").read_text())["entries"]
        bodies = {k for k, v in ledger.items() if v.get("archive") == "libphy.a"}
    loaded = load_all(idf)
    stats = {"calls_via_anchor": [], "calls_unresolved": [], "unrelocated_transfers": [], "address_via_anchor": []}
    funcs, addr = [], set()
    defined = {}
    defs = {}  # global name -> defining member (default-build archives first)
    for archive, o, fs, _ in sorted(loaded, key=lambda x: x[0] in NON_DEFAULT):
        for n in o.globals:
            defs.setdefault(n, o)
    for archive, o, fs, _ in loaded:
        anchor_fix(o, fs, stats, defs)
        funcs += fs
        for f in fs:
            defined.setdefault(f.name, archive)
        if archive not in NON_DEFAULT:
            addr |= address_taken(o, stats, defs)
    phy_defined = {f.name for archive, o, fs, _ in loaded if archive == "libphy.a" for f in fs}
    missing = sorted(bodies - phy_defined)
    if missing:
        sys.exit(f"phy_caller_args: graded bodies not defined in libphy.a: {missing[:5]}")
    pub_all = mca.public_names(idf)
    names = {f.name for f in funcs}
    # ESP-IDF source, assembly and linker scripts outside the prebuilt libraries (identifiers)
    source, rom_ld = set(), {}
    for path in Path(idf, "components").rglob("*"):
        # (.lf linker fragments only place code; they call nothing)
        if path.suffix not in (".c", ".cpp", ".cc", ".S", ".s", ".ld") or "/lib/" in path.as_posix():
            continue
        text = path.read_text(errors="replace")
        if path.suffix == ".ld" and "esp_rom" in path.parts:
            if "esp32c3" not in path.parts:
                continue  # another chip's ROM
            # ROM symbol assignments (plain `name = 0x...;` or PROVIDE(name = ...)), outside comments
            text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
            for m in re.finditer(r"(?m)^\s*(PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=", text):
                if m[2] in names:
                    rom_ld.setdefault(m[2], set()).add(path.name + (" (PROVIDE)" if m[1] else ""))
        else:
            source |= set(re.findall(r"\b[A-Za-z_]\w*\b", text)) & names
    # every direct call site of every function (callers' own sites feed pass-through propagation)
    raw_all = {}
    for f in funcs:
        if not EXEC_SECTION.match(f.section):
            continue
        first = f.insns[0].off if f.insns else 0   # offsets are function-relative (review 73): a function
        for callee, off, tuples in call_site_args(f, None):   # in a shared .iram1 starts past offset 0
            raw_all.setdefault(callee, []).append({"caller": f.name, "archive": f.archive, "offset": off - first,
                                                   "tuples": tuples})
    # aliases (several names at one first byte) share one body: its sites and its address
    aliases = {}
    for archive, o, fs, _ in loaded:
        for group in o.funcs.values():
            if len(group) > 1:
                for n in group:
                    aliases.setdefault(n, set()).update(group)
    for n, group in aliases.items():
        raw_all[n] = [s for g in sorted(group) for s in raw_all.get(g, ())]
        if group & addr:
            addr |= group
    override = rom_override_bodies()
    why = {}
    for name in names | set(raw_all):
        default = [s for s in raw_all.get(name, ()) if s["archive"] not in NON_DEFAULT]
        why[name] = [r for r, hit in (("public", name in pub_all), ("idf_source", name in source),
                                      ("address_taken", name in addr), ("no_default_caller", not default)) if hit]
        # bound to mask ROM by a default-linked script: the caller domain is the ROM-override image
        # (coordinator rulings 2026-12-18 and 2026-12-22); see rom_bound()
        rb = rom_bound(name, rom_ld, override) if name in bodies else None
        if rb:
            why[name] += [r for r in rb["unconstrained"] if r not in why[name]]
    raw_default = {n: [s for s in v if s["archive"] not in NON_DEFAULT] for n, v in raw_all.items()}
    resolved = propagate(raw_default, {n: not w for n, w in why.items()})
    live = live_args(loaded, bodies)
    out = {}
    for b in sorted(bodies):
        sites = resolved.get(b, [])
        apart = [s for s in raw_all.get(b, ()) if s["archive"] in NON_DEFAULT]
        const, screen = {}, None
        if not why[b]:
            u = union([t for s in sites for t in s["tuples"]])
            const = {f"a{r}": u[r] for r in range(8) if u[r] is not None and mca.ADDR not in u[r]}
            # the screen: every in-domain tuple, over the registers the body may read; a tuple that
            # leaves all of them unknown admits every case (no screen)
            alts = {tuple((k, mca.ADDR if is_addr(t[k]) else t[k]) for k in live[b]
                          if t[k] is not UNK and not isinstance(t[k], tuple))
                    for s in sites for t in s["tuples"]}
            if alts and all(alts):
                screen = sorted(([[k, v] for k, v in alt] for alt in alts), key=repr)
        out[b] = {"unconstrained": why[b], "live": live[b], "constant_args": const, "screen": screen,
                  **({"aliases": sorted(aliases[b] - {b})} if b in aliases else {}),
                  "rom_ld": sorted(rom_ld.get(b, ())),
                  **({"rom_bound": {k: v for k, v in rom_bound(b, rom_ld, override).items() if k != "unconstrained"}}
                     if rom_bound(b, rom_ld, override) else {}),
                  "sites": [{"caller": s["caller"], "archive": s["archive"], "offset": s["offset"],
                             "tuples": [[v if not isinstance(v, tuple) else None for v in t] for t in s["tuples"]],
                             **({"via": s["via"]} if "via" in s else {})} for s in sites],
                  "non_default_sites": [{"caller": s["caller"], "archive": s["archive"], "offset": s["offset"],
                                         "why": NON_DEFAULT[s["archive"]]} for s in apart]}
    for line in stats["calls_via_anchor"] + stats["address_via_anchor"]:
        print("phy_caller_args: anchor:", line)
    if stats["calls_unresolved"] or stats["unrelocated_transfers"]:
        print("phy_caller_args: unresolved call targets:", stats["calls_unresolved"][:10], file=sys.stderr)
        print("phy_caller_args: unrelocated direct transfers leaving a function:", stats["unrelocated_transfers"][:10],
              file=sys.stderr)
    doc = {"about": "libphy screen (ii) input (tools/phy_caller_args.py): per graded libphy body, its default-build "
                    "direct call sites (offset: the call or tail-call instruction, the jalr of an auipc/jalr pair, "
                    "from the caller's first byte) with each argument register's constants (\"addr\": an address; null: unknown), "
                    "after pass-through propagation; live: the argument registers it may read; unconstrained: why "
                    "every argument is admitted.",
           "anchor_resolution": {"calls_via_anchor": len(stats["calls_via_anchor"]),
                                 "address_via_anchor": len(stats["address_via_anchor"]),
                                 "calls_unresolved": len(stats["calls_unresolved"]),
                                 "unrelocated_transfers": len(stats["unrelocated_transfers"])},
           "bodies": out}
    Path(args.out).write_text(json.dumps(doc, indent=0, sort_keys=True) + "\n")
    print(f"phy_caller_args: {len(out)} libphy bodies; {sum(1 for v in out.values() if v['unconstrained'])} unconstrained; "
          f"{sum(1 for v in out.values() if v['constant_args'])} with constant-only arguments; "
          f"{sum(1 for v in out.values() if v['screen'])} screened; "
          f"anchors: {doc['anchor_resolution']}")


if __name__ == "__main__":
    main()
