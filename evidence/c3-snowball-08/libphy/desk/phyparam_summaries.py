# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callee summaries for every call site that receives a phy_param-derived pointer (libphy desk
follow-up, 2026-12-21: closes the chan14_mic_cfg / phy_11p_set analysis debt; README-desk.md,
"Callee summaries", and PROOF-phyparam-summaries.md).

usage: python3 -I phyparam_summaries.py [--rev N --rom-dis ROM.dis --rom-elf ROM.elf --ld LD ...]
              [--targets 230,239] [--reviewed REVIEWED.json] [--prior CENSUS.out.txt ...]
              [--json OUT.json] ARCHIVE.a|OBJ.o [...]
       (riscv32-esp-elf-objdump/-readelf/-ar/-nm on PATH; ROM.dis = objdump -d of ROM.elf)
       exit 1 when an unreviewed hit or a stale reviewed entry remains.

One interprocedural dataflow over RAM objects (relocations resolved; data relocations through
section anchors and addends resolved to the defining symbol) and the ROM listing (addresses
computed from lui/auipc/addi/li, never from objdump's comments). Abstract values (atoms) per
register and per stack slot:
  P(k)    phy_param + k (k exact, ">= m", or unknown);
  T/TO(o) the PHY function-table pointer (word g_phyFuns / rom_phyFuns, or phy_get_romfuncs'
          return), or that pointer + o;  F(o) a function pointer loaded from table slot o;
  S/K     symbol address (RAM) / constant (ROM);  SP(d) entry sp + d;
  NN(b)   a non-negative value (bound b or unbounded);  ROB/RO read-only-data base / loaded word;
  U       anything else (no atom: unknown, never P).
P seeds: addi/mv with R_RISCV_LO12_I on phy_param (anchor-aware) and loads of the word
phy_param_rom (ROM address or eco3.ld name). P + non-negative index keeps its floor; any other
arithmetic makes the offset unknown (pcalc). Branches on exact constant sets refine them.

Phase 1 (census, every function, empty context): table contents = the ROM .data_phyrom image of
g_phyFuns_instance plus every store through T/TO or into the image's address range; writes of
g_phyFuns, rom_phyFuns and phy_param_rom, ALU ops on T and T leaving the model are listed.
Phase 2 (summaries): from each P root, every call carrying P (a0-a7, outgoing stack slots, or the
caller's frame when a stack address is passed) analyses the callee under that context, memoised
per (callee, context), recursion iterated to a fixed point. Direct callees: RAM body by name plus
the ROM body if a ROM script binds the name; ROM addresses through fixed.text stubs. Indirect
callees: every value of the slot; a slot with no known content, or any other unresolved target,
is `open`. Switch jr: targets from ROM image words / the object's .rodata relocations. EXTERNAL
hand summaries (memcpy/memset, console printf, two ESP-IDF strong overrides) replace bodies.
Rows: store (bytes written), retain (P stored outside the frame), open, stack (stack address
escapes while P is spilled), recursion, external, switch, pidx/pcalc/a-mask (index notes).
Returns are tracked per register (a0, a1), also from callees passed no pointer (p-returners;
their callers become roots). A pointer stored into phy_param is a retain (premise: it holds none).
Non-negative indices are strict: below 2^31, never an unbounded value incremented or summed.
A target byte is hit by a store whose range can include it or by any retain/open/stack row.
Hits listed in --reviewed (NAME+OFF / 'rom NAME@ADDR', optional ctx_floor) are set apart.
"""
import argparse, bisect, collections, json, re, subprocess, sys, tempfile
from pathlib import Path

W = {"sb": 1, "sh": 2, "sw": 4}
LOADS = {"lw": 4, "lh": 2, "lhu": 2, "lb": 1, "lbu": 1}
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
ARGS = [f"a{i}" for i in range(8)]
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
      "bgt", "ble", "bgtu", "bleu"}
NO_RD = set(W) | BR | {"j", "jr", "ret", "fence", "ecall", "ebreak", "nop", "wfi", "mret", "unimp",
                       "csrw", "csrs", "csrc", "csrwi", "csrsi", "csrci", "fence.i", "sbreak", "tail"}
PMAX = 12
# The tracked object (phy_param; phy-ptrscreen runs the same analysis for chip7_phy_init_ctrl)
OBJ = "phy_param"
UNK = frozenset({("U",)})
PUNK_RET = frozenset({("a0", ("P", None)), ("a1", ("P", None))})  # widen a register's exact P offsets beyond this many

# Hand-written summaries for externals that receive P (checked against their C contract; README).
# floor: the callee writes only at or above (pointer + 0) for the listed argument (forward copy
# or fill); retains: never.
EXTERNAL = {
    # name: arity (None = variadic), writes (argument written forward from its pointer: bytes
    # [p, p+n)), copies_from (an argument whose pointees are copied into `writes`), source
    "memcpy": {"arity": 3, "writes": "a0", "copies_from": "a1", "note": "C contract: writes [a0, a0+n), reads [a1, a1+n); retains nothing"},
    "memset": {"arity": 3, "writes": "a0", "copies_from": None, "note": "C contract: writes [a0, a0+n); retains nothing"},
    "phy_printf": {"arity": None, "writes": None, "copies_from": None, "note": "esp_phy/src/lib_printf.c console text; no %n in any format (pt-arity ruling 2026-12-21)"},
    "ets_printf": {"arity": None, "writes": None, "copies_from": None, "note": "ROM console text; no %n in any format (pt-arity ruling 2026-12-21)"},
    "ets_vprintf": {"arity": None, "writes": None, "copies_from": None, "note": "ROM console text; no %n in any format (pt-arity ruling 2026-12-21)"},
    "esp_rom_printf": {"arity": None, "writes": None, "copies_from": None, "note": "ROM console text; no %n in any format (pt-arity ruling 2026-12-21)"},
    "phy_get_tsens_value": {"arity": 0, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_override.c:95 int16_t phy_get_tsens_value(void), strong, overrides libphy's weak copy (A-PROTO)"},
    "phy_enter_critical": {"arity": 0, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_init.c:196 uint32_t phy_enter_critical(void) (A-PROTO)"},
    "phy_exit_critical": {"arity": 1, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_init.c:208 void phy_exit_critical(uint32_t level) (A-PROTO)"},
    "phy_i2c_enter_critical": {"arity": 0, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_override.c:51 void phy_i2c_enter_critical(void), strong, overrides libphy's weak copy (A-PROTO)"},
    "phy_i2c_exit_critical": {"arity": 0, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_override.c:56 void phy_i2c_exit_critical(void), strong, overrides libphy's weak copy (A-PROTO)"},
    "phy_set_pwdet_power": {"arity": 1, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_override.c:61 void phy_set_pwdet_power(bool), strong, overrides libphy's weak copy (A-PROTO)"},
    "phy_set_tsens_power": {"arity": 1, "writes": None, "copies_from": None, "note": "esp_phy/src/phy_override.c:78 void phy_set_tsens_power(bool), strong, overrides libphy's weak copy (A-PROTO)"},
}


# ---------------------------------------------------------------- loading
def run(*cmd, cwd=None):
    return subprocess.run(list(cmd), capture_output=True, text=True, check=True, cwd=cwd).stdout


def ram_objects(paths, tmp):
    objs = []
    for p in paths:
        p = Path(p).resolve()
        if p.suffix == ".a":
            d = Path(tmp) / p.name
            d.mkdir()
            run("riscv32-esp-elf-ar", "x", str(p), cwd=d)
            objs += [(f"{p.name}({o.name})", o) for o in sorted(d.glob("*.o"))]
        else:
            objs.append((p.name, p))
    return objs


def symtab(obj):
    rows = []
    for l in run("riscv32-esp-elf-readelf", "-sW", str(obj)).splitlines():
        f = l.split()
        if len(f) >= 8 and f[0].rstrip(":").isdigit():
            rows.append({"value": int(f[1], 16), "size": int(f[2], 0), "type": f[3], "bind": f[4],
                         "ndx": f[6], "name": f[7]})
    return rows


def canon_factory(syms):
    """(reloc symbol, addend) -> (name, offset) of the object symbol it lands in (anchor-aware)."""
    by_name = {}
    for s in syms:
        if s["name"] and s["ndx"] not in ("UND", "ABS"):
            by_name.setdefault(s["name"], s)
    named = [s for s in syms if s["type"] in ("OBJECT", "FUNC") and s["ndx"] not in ("UND", "ABS")]

    def canon(sym, add):
        s = by_name.get(sym)
        if s is None or not (sym.startswith(".L") or s["type"] == "SECTION"):
            return sym, add
        addr = s["value"] + add
        for t in named:
            if t["ndx"] == s["ndx"] and t["value"] <= addr < t["value"] + max(t["size"], 1):
                return t["name"], addr - t["value"]
        return sym, add
    return canon


def parse_ram(label, obj):
    syms = symtab(obj)
    canon = canon_factory(syms)
    dis = run("riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", str(obj))
    funcs = collections.OrderedDict(); cur = None; last = None; sec = None
    for line in dis.splitlines():
        m = re.match(r"^Disassembly of section (\S+):$", line)
        if m:
            sec = m.group(1); cur = None; continue
        m = re.match(r"^([0-9a-f]{8}) <([^>]+)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                cur = (label, m.group(2)); funcs[cur] = {"sec": sec, "ins": []}
            continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)$", line)
        if m and last is not None:
            mm = re.match(r"(.+?)([+-]0x[0-9a-f]+)?$", m.group(3))
            add = int(mm.group(2), 16) if mm.group(2) else 0
            if m.group(2) in ("R_RISCV_HI20", "R_RISCV_LO12_I", "R_RISCV_LO12_S", "R_RISCV_32"):
                name, add = canon(mm.group(1), add)   # data addresses: resolve anchors and addends
            else:
                name = mm.group(1)                    # branch/jump/call targets keep their own symbol
            last["rel"].append((m.group(2), name, add)); continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$", line)
        if m and cur:
            args = m.group(3).split("#")[0]
            tgt = re.search(r"\b([0-9a-f]+) <", args)
            args = re.sub(r"\s*<[^>]*>", "", args).strip()
            last = {"ad": int(m.group(1), 16), "op": m.group(2),
                    "a": [x.strip() for x in args.split(",")] if args else [],
                    "tgt": int(tgt.group(1), 16) if tgt else None, "rel": []}
            funcs[cur]["ins"].append(last)
    glob = {s["name"] for s in syms if s["bind"] in ("GLOBAL", "WEAK") and s["type"] == "FUNC" and s["ndx"] != "UND"}
    # switch tables: R_RISCV_32 relocations in read-only data naming a code location
    secname = {}
    for l in run("riscv32-esp-elf-readelf", "-SW", str(obj)).splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", l)
        if m:
            secname[m.group(1)] = m.group(2)
    rodata = {s["name"] for s in syms if secname.get(s["ndx"], "").startswith((".rodata", ".srodata"))}
    jt = set(); cursec = None
    for l in run("riscv32-esp-elf-readelf", "-rW", str(obj)).splitlines():
        m = re.match(r"Relocation section '\.rela(\S+)'", l)
        if m:
            cursec = m.group(1); continue
        f = l.split()
        if cursec and cursec.startswith((".rodata", ".srodata")) and len(f) >= 7 and f[2] == "R_RISCV_32":
            sym = next((t for t in syms if t["name"] == f[4]), None)
            add = int(f[6], 16) if len(f) >= 7 and f[5] == "+" else 0
            if sym and secname.get(sym["ndx"], "").startswith((".text", ".iram1", ".iram")):
                jt.add((secname[sym["ndx"]], sym["value"] + add))
    return funcs, glob, rodata, jt


def parse_rom(path):
    funcs = collections.OrderedDict(); cur = None
    for line in open(path):
        m = re.match(r"^([0-9a-f]{8}) <([^>]+)>:$", line)
        if m:
            cur = int(m.group(1), 16); funcs.setdefault(cur, {"name": m.group(2), "ins": []}); continue
        m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m and cur is not None:
            raw = m.group(3).split("#")[0]
            op = m.group(2)
            tgt = re.match(r"^(?:.*,)?\s*([0-9a-f]+)\s*(?:<|$)", raw.strip()) if op in BR | {"j", "jal"} else None
            args = re.sub(r"\s*<[^>]*>", "", raw).strip()
            funcs[cur]["ins"].append({"ad": int(m.group(1), 16), "op": op,
                                      "a": [x.strip() for x in args.split(",")] if args else [],
                                      "tgt": int(tgt.group(1), 16) if tgt else None, "rel": []})
    return funcs


def rom_symbols(elf):
    out = {}
    for l in run("riscv32-esp-elf-nm", str(elf)).splitlines():
        f = l.split()
        if len(f) == 3:
            out.setdefault(f[2], int(f[0], 16))
    return out


def rom_section(elf, name):
    hdr = [l for l in run("riscv32-esp-elf-readelf", "-SW", str(elf)).splitlines() if f" {name} " in l]
    f = hdr[0].split("]")[1].split()
    addr, off, size = int(f[2], 16), int(f[3], 16), int(f[4], 16)
    data = Path(elf).read_bytes()[off:off + size]
    return addr, data


def ld_bindings(paths):
    """name -> (address, hard) from ROM linker scripts; hard = plain assignment (not PROVIDE)."""
    out = {}
    for p in paths:
        txt = re.sub(r"/\*.*?\*/", "", Path(p).read_text(), flags=re.S)
        for m in re.finditer(r"PROVIDE\s*\(\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*\)", txt):
            out.setdefault(m.group(1), (int(m.group(2), 16), False))
        for m in re.finditer(r"^\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*;", txt, flags=re.M):
            out[m.group(1)] = (int(m.group(2), 16), True)
    return out


# ---------------------------------------------------------------- program
class Program:
    def __init__(self, a):
        self.targets = [int(x, 0) for x in a.targets.split(",")]
        self.rev = a.rev
        self.tmp = tempfile.TemporaryDirectory()
        self.funcs = {}            # key -> {"ins", "idx", "name", "kind"}
        self.rodata_syms = set()
        self.glob = {}             # global RAM function name -> [key]
        self.local = {}            # (label, name) -> key
        for label, obj in ram_objects(a.objs, self.tmp.name):
            fs, glob, rodata, jt = parse_ram(label, obj)
            self.rodata_syms |= rodata
            for (lab, name), f in fs.items():
                key = ("ram", lab, name)
                self.funcs[key] = {"ins": f["ins"], "name": name, "kind": "ram", "label": lab, "sec": f["sec"],
                                   "jt": {o for sc, o in jt if sc == f["sec"]}}
                self.local[(lab, name)] = key
                if name in glob:
                    self.glob.setdefault(name, []).append(key)
        self.rom = {}
        if a.rom_dis:
            rf = parse_rom(a.rom_dis)
            for ad, f in rf.items():
                key = ("rom", ad, f["name"])
                self.funcs[key] = {"ins": f["ins"], "name": f["name"], "kind": "rom"}
                self.rom[ad] = key
        self.rom_starts = sorted(self.rom)
        self.romwords = set()
        self.rorange = []
        self.seeded = set()
        self.p_returners = set()
        self.midcalls = set()
        if a.rom_elf:
            blob = Path(a.rom_elf).read_bytes()
            for l in run("riscv32-esp-elf-readelf", "-SW", a.rom_elf).splitlines():
                m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)", l)
                if m and ".rodata" in m.group(1):
                    self.rorange.append((int(m.group(2), 16), int(m.group(2), 16) + int(m.group(4), 16)))
                if m and (".rodata" in m.group(1) or ".data" in m.group(1)):
                    off, size = int(m.group(3), 16), int(m.group(4), 16)
                    for o in range(off, off + size - 3, 2):
                        self.romwords.add(int.from_bytes(blob[o:o + 4], "little"))
        for f in self.funcs.values():
            f["idx"] = {i["ad"]: n for n, i in enumerate(f["ins"])}
        self.ld = ld_bindings(a.ld or [])
        self.romsym = rom_symbols(a.rom_elf) if a.rom_elf else {}
        self.slot = self.romsym.get("phy_param_rom")
        self.tbl_word = self.romsym.get("rom_phyFuns")
        self.tbl_base = self.romsym.get("g_phyFuns_instance")
        self.tbl_size = (self.tbl_word - self.tbl_base) if self.tbl_base else 0
        self.table = collections.defaultdict(set)      # slot -> {("rom", addr) | ("name", n)}
        self.table_src = collections.defaultdict(set)
        if a.rom_elf and self.tbl_base:
            base, data = rom_section(a.rom_elf, ".data_phyrom")
            for o in range(0, self.tbl_size, 4):
                v = int.from_bytes(data[self.tbl_base - base + o:self.tbl_base - base + o + 4], "little")
                if v:
                    self.table[o].add(("rom", v)); self.table_src[o].add("rom .data image")
            # the word rom_phyFuns must hold g_phyFuns_instance in the same image
            w = int.from_bytes(data[self.tbl_word - base:self.tbl_word - base + 4], "little")
            self.tbl_word_init = w
        self.rows = collections.defaultdict(set)       # (key, ctx) -> rows
        self.trows = []                                # table census rows
        self.memo = {}
        self.partial = {}
        self.recur = set()
        self.inprog = set()
        self.mode = "census"

    # ---- name / address resolution
    def rom_func_at(self, ad, depth=0):
        """ROM body for an address, following fixed.text `j` stubs."""
        i = bisect.bisect_right(self.rom_starts, ad) - 1
        if i < 0:
            return None
        key = self.rom[self.rom_starts[i]]
        f = self.funcs[key]
        if not f["ins"] or ad > f["ins"][-1]["ad"]:
            return None
        if ad < 0x40001d80 and depth < 3:  # fixed.text stub: j body
            ins = f["ins"][f["idx"][ad]] if ad in f["idx"] else None
            if ins and ins["op"] == "j" and ins["tgt"] is not None:
                return self.rom_func_at(ins["tgt"], depth + 1)
        return key if ad == key[1] else ("rom-mid", ad, f["name"])

    def resolve_name(self, name, label):
        out = []
        if (label, name) in self.local:
            out.append(self.local[(label, name)])
        out += [k for k in self.glob.get(name, []) if k not in out]
        if name in self.ld and self.rom:
            r = self.rom_func_at(self.ld[name][0])
            if r is not None:
                out.append(r)
        elif name in self.romsym and self.rom and not out:
            out.append(self.rom_func_at(self.romsym[name]))
        return out

    def resolve_target(self, t, label):
        if t[0] == "rom":
            r = self.rom_func_at(t[1])
            return [r] if r else []
        return self.resolve_name(t[1], label)

    # ---- per-function abstract interpretation
    def analyse(self, key, ctx):
        """returns frozenset of (register, atom) for P/T atoms in a0 and a1 at return; records rows. Recursive cycles are
        iterated until the return set is stable (at most 6 rounds, then P unknown)."""
        mk = (key, ctx)
        if mk in self.memo:
            return self.memo[mk]
        if mk in self.inprog:
            self.recur.add(mk)
            return self.partial.get(mk, frozenset())
        f = self.funcs.get(key)
        if key[0] == "rom-mid" or f is None or not f["ins"]:
            self.rows[mk].add(("open", "-", f"no body for {key}", "-"))
            self.memo[mk] = PUNK_RET
            return self.memo[mk]
        self.inprog.add(mk)
        for rnd in range(6):
            self.recur.discard(mk)
            ret = self._analyse(key, f, ctx)
            if mk not in self.recur or self.partial.get(mk) == ret:
                break
            self.partial[mk] = ret
        else:
            self.rows[mk].add(("recursion", "-", "return set not stable", "-"))
            ret = PUNK_RET
        self.inprog.discard(mk)
        self.memo[mk] = ret
        return ret

    def _analyse(self, key, f, ctx):
        ins, idx = f["ins"], f["idx"]
        label = f.get("label")
        rows = self.rows[(key, ctx)]
        regs0 = {"sp": frozenset({("SP", 0)}), "zero": frozenset({("K", 0)})}
        stk0 = {}
        for r, v in ctx:
            if r.startswith("stk"):
                stk0[int(r[3:])] = v
            else:
                regs0[r] = v
        state = [None] * len(ins); state[0] = (regs0, stk0)
        work = [0]; ret = set()
        pend_call = None
        visits = collections.Counter()
        while work:
            n = work.pop()
            visits[n] += 1
            if visits[n] > 400:
                rows.add(("open", hex(ins[n]["ad"]), "fixpoint not reached", "-")); continue
            i = ins[n]; op, a = i["op"], i["a"]
            regs, stk = dict(state[n][0]), dict(state[n][1])
            rel = i["rel"]
            mem = re.match(r"(-?\d+)\((\w+)\)$", a[1]) if len(a) == 2 else None
            lo12 = next(((nm, ad) for t, nm, ad in rel if t in ("R_RISCV_LO12_I", "R_RISCV_LO12_S")), None)
            # -------- stores
            if op in W and len(a) == 2 and mem:
                d = int(mem.group(1)); base = mem.group(2)
                val = regs.get(a[0], frozenset())
                pval = {x for x in val if x[0] == "P"}
                tgt_addrs = self.addr_atoms(regs.get(base, frozenset()), d, lo12)
                self.store(key, rows, i, op, tgt_addrs, val, pval, stk, regs, base, d, lo12)
            # -------- calls
            prev = ins[n - 1]["rel"] if n > 0 and op in ("jalr", "jr") else []
            callee_names = [nm for t, nm, ad in prev if t in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")]
            pend_call = callee_names[0] if callee_names else None
            is_jalr = op == "jalr" and not (len(a) >= 1 and a[0] == "zero")
            is_jal = op == "jal" and not (a and a[0] == "zero")
            is_tail = op in ("tail",) or (op == "jr" and a and a[0] != "ra") or \
                (op == "j" and i["tgt"] is not None and (i["tgt"] not in idx or any(t in ("R_RISCV_JAL", "R_RISCV_RVC_JUMP") and not nm.startswith(".L") for t, nm, ad in rel)))
            jreg = regs.get(a[0], frozenset()) if op == "jr" and a else frozenset()
            if op == "jr" and jreg and all(x[0] == "RO" for x in jreg) and not pend_call:
                # switch: target loaded from read-only data; successors = table entries in this function
                succs = [m for m, x in enumerate(ins) if (x["ad"] in self.romwords if f["kind"] == "rom" else x["ad"] in f["jt"])]
                rows.add(("switch", hex(i["ad"]), f"jr through a read-only table: {len(succs)} successors", "-"))
                if not succs:
                    rows.add(("open", hex(i["ad"]), "switch with no table entries found", "-"))
                for m in succs:
                    if state[m] is None:
                        state[m] = (regs, stk); work.append(m)
                    else:
                        nr, ns = join(state[m][0], regs), join(state[m][1], stk)
                        if nr != state[m][0] or ns != state[m][1]:
                            state[m] = (nr, ns); work.append(m)
                continue
            if is_jalr or is_jal or is_tail:
                targets, why = self.call_targets(i, regs, label, pend_call)
                rv = self.do_call(key, rows, i, targets, why, regs, stk)
                if is_tail and op == "jr" and ("unresolved",) in targets and not pend_call:
                    # possibly an intra-function indirect jump (switch table). ROM: successors are the
                    # instructions whose address is a word of the ROM data/rodata image (GCC jump
                    # tables live there). RAM: every instruction (flooding).
                    succs = [m for m, x in enumerate(ins) if x["ad"] in self.romwords] if f["kind"] == "rom" else range(len(ins))
                    rows.add(("indirect-jump", hex(i["ad"]), f"jr with unresolved target: {len(succs)} successors"
                              + (" (ROM image words)" if f["kind"] == "rom" else " (all instructions)"), "-"))
                    for m in succs:
                        if state[m] is None:
                            state[m] = (regs, stk); work.append(m)
                        else:
                            nr, ns = join(state[m][0], regs), join(state[m][1], stk)
                            if nr != state[m][0] or ns != state[m][1]:
                                state[m] = (nr, ns); work.append(m)
                if is_tail:
                    ret |= rv
                    continue
                for r in CALLER_SAVED:
                    regs.pop(r, None)
                for r in ("a0", "a1"):
                    v = frozenset(x for rr, x in rv if rr == r)
                    if v:
                        regs[r] = v
            elif op == "ret" or (op == "jr" and a and a[0] == "ra"):
                for r in ("a0", "a1"):
                    ret |= {(r, x) for x in regs.get(r, frozenset()) if x[0] in ("P", "T", "TO")}
                if any(x[0] == "T" for r in ("a0", "a1") for x in regs.get(r, frozenset())):
                    self.trows.append((key, hex(i["ad"]), "returns T"))
                continue
            else:
                self.transfer(i, regs, stk, rows, lo12, key)
            # -------- successors
            succ = []
            if op in ("ret", "jr", "tail") or is_tail:
                pass
            elif op == "j" and i["tgt"] is not None:
                succ = [i["tgt"]]
            else:
                if n + 1 < len(ins):
                    succ.append(ins[n + 1]["ad"])
                if op in BR and i["tgt"] is not None:
                    succ.append(i["tgt"])
            for s in succ:
                m = idx.get(s)
                if m is None:
                    continue
                rg = refine(op, a, regs, taken=(op in BR and s == i["tgt"] and not (n + 1 < len(ins) and ins[n + 1]["ad"] == s)))
                if state[m] is None:
                    state[m] = (rg, stk); work.append(m); continue
                nr, ns = join(state[m][0], rg), join(state[m][1], stk)
                if nr != state[m][0] or ns != state[m][1]:
                    state[m] = (nr, ns); work.append(m)
        return frozenset(ret)

    def addr_atoms(self, base_atoms, d, lo12):
        """abstract addresses a load/store touches."""
        out = set()
        if lo12:
            out.add(("P", lo12[1] + d) if lo12[0] == OBJ else ("S", lo12[0], lo12[1]))
            return out
        for x in base_atoms:
            if x[0] == "P":
                out.add(("P", padd(x[1], d)))
            elif x[0] == "SP":
                out.add(("SP", x[1] + d))
            elif x[0] == "T":
                out.add(("TS", d))
            elif x[0] == "TO":
                out.add(("TS", x[1] + d))
            elif x[0] == "K":
                out.add(("K", (x[1] + d) & 0xffffffff))
            elif x[0] == "S":
                out.add(("S", x[1], x[2] + d))
            elif x[0] == "ROB":
                out.add(("ROB",))
            elif x[0] == "H":
                out.add(("?",))
            else:
                out.add(("?",))
        if not base_atoms:
            out.add(("?",))
        return out

    def is_ro(self, x):
        """an address in read-only data (switch-table base)."""
        if x[0] == "ROB":
            return True
        if x[0] == "K":
            return any(lo <= x[1] < hi for lo, hi in self.rorange)
        if x[0] == "S":
            return x[1] in self.rodata_syms or x[1].startswith(("CSWTCH", ".LSW", ".rodata", ".srodata"))
        return False

    def in_table(self, x):
        if x[0] == "TS":
            return x[1]
        if x[0] == "K" and self.tbl_base and self.tbl_base <= x[1] < self.tbl_base + self.tbl_size:
            return x[1] - self.tbl_base
        if x[0] == "S" and x[1] == "g_phyFuns_instance":
            return x[2]
        return None

    def store(self, key, rows, i, op, addrs, val, pval, stk, regs, base, d, lo12=None):
        for x in addrs:
            o = self.in_table(x)
            if o is not None:
                tv = set()
                for v in val:
                    if v[0] == "S" and v[2] == 0:
                        tv.add(("name", v[1]))
                    elif v[0] == "K":
                        tv.add(("rom", v[1]))
                    elif v[0] == "F" and v[1] == o:
                        tv.add(("same-slot",))
                if not tv or len(tv) != len(val):
                    self.trows.append((key, hex(i["ad"]), f"table slot {o} <- unresolved {sorted(map(str, val))}"))
                if op != "sw":
                    self.trows.append((key, hex(i["ad"]), f"table slot {o}: {op}"))
                for t in tv:
                    if t[0] != "same-slot":
                        self.table[o].add(t); self.table_src[o].add(f"{self.funcs[key]['name']}@{hex(i['ad'])}")
            if x[0] == "S" and x[1] in ("g_phyFuns", "rom_phyFuns") or \
                    x[0] == "K" and x[1] == self.tbl_word or x[0] == "S" and x[1] == "phy_param_rom" or \
                    x[0] == "K" and x[1] == self.slot:
                self.trows.append((key, hex(i["ad"]), f"word {x} <- {sorted(map(str, val))}"))
            if x[0] == "P":
                if lo12 and lo12[0] == OBJ:
                    self.seeded.add(key)
                if any(v[0] in ("P", "SP", "T", "TO") for v in val):
                    # premise: phy_param holds no pointer (its .data has no relocations); a pointer
                    # stored into it would be loaded back as a plain value, so it is a retain
                    rows.add(("retain", hex(i["ad"]), f"{op} pointer into phy_param", "-"))
                k = x[1]
                rng = "unknown" if k is None else (("ge", k[1]) if isinstance(k, tuple) else (k, k + W[op] - 1))
                rows.add(("store", hex(i["ad"]), op, rng))
            elif x[0] == "SP":
                if x[1] >= 0 and pval:
                    rows.add(("retain", hex(i["ad"]), f"{op} P into caller frame sp+{x[1]}", "-"))
                strong = len(addrs) == 1 and op == "sw"
                if op == "sw":
                    keep = {v for v in val if v[0] in ("P", "T", "F", "S", "K", "SP", "NN", "U")}
                    if strong:
                        stk[x[1]] = frozenset(keep)
                    else:
                        stk[x[1]] = stk.get(x[1], frozenset()) | frozenset(keep)
                else:
                    for s in (x[1] - 3, x[1] - 2, x[1] - 1, x[1]):
                        stk.pop(s, None) if strong else None
            elif pval and (x == ("S", "phy_param_rom", 0) or x == ("K", self.slot)) and op == "sw" and pval == {("P", 0)}:
                rows.add(("slot-store", hex(i["ad"]), "P+0 to phy_param_rom (the modelled ROM channel: its loads seed P+0)", "-"))
            elif pval:
                rows.add(("retain", hex(i["ad"]), f"{op} P to {x}", "-"))
        if any(v[0] == "SP" and v[1] != 0 for v in val) and any(any(y[0] == "P" for y in s) for s in stk.values()):
            if not all(y[0] == "SP" for y in addrs):
                rows.add(("stack", hex(i["ad"]), "stack address stored while P is spilled", "-"))
        if any(v[0] in ("T", "TO") for v in val) and not all(self.in_table(y) is None and y[0] == "SP" for y in addrs) \
                and not any(y[0] == "S" and y[1] == "g_phyFuns" for y in addrs):
            self.trows.append((self.funcs[key]["name"], hex(i["ad"]), f"T stored to {sorted(map(str, addrs))}"))

    def call_targets(self, i, regs, label, pend):
        op, a = i["op"], i["a"]
        if pend:
            return [("name", pend)], f"call {pend}"
        if op in ("jal", "j") and i["tgt"] is not None:
            jn = next((nm for t, nm, ad in i["rel"] if t in ("R_RISCV_JAL", "R_RISCV_RVC_JUMP") and not nm.startswith(".L")), None)
            if jn:
                return [("name", jn)], f"call {jn}"
            if self.funcs and i["rel"] == [] and i["tgt"] >= 0x40000000:
                return [("rom", i["tgt"])], f"call {hex(i['tgt'])}"
        reg = a[0] if op in ("jr",) or (op == "jalr" and len(a) == 1) else (a[1] if op == "jalr" and len(a) >= 2 else None)
        if reg and "(" in reg:
            reg = re.sub(r".*\((\w+)\)", r"\1", reg)
        ts, why = [], []
        for x in regs.get(reg, frozenset()):
            if x[0] == "F":
                ts += sorted(self.table.get(x[1], set())) or [("unresolved",)]
                why.append(f"slot {x[1]}" + ("" if self.table.get(x[1]) else " (no known content)"))
            elif x[0] == "S" and x[2] == 0:
                ts.append(("name", x[1])); why.append(x[1])
            elif x[0] == "K":
                ts.append(("rom", x[1])); why.append(hex(x[1]))
            else:
                ts.append(("unresolved",)); why.append(str(x))
        if not regs.get(reg):
            ts.append(("unresolved",)); why.append("unknown")
        return ts, "indirect " + ",".join(why)

    def do_call(self, key, rows, i, targets, why, regs, stk):
        """argument context: P (and, in the table census, T) atoms in a0-a7; stack addresses in
        a0-a7 rebased to the callee's entry sp; the caller's stack slots at or above its sp that
        hold P/T, rebased (incoming stack arguments: always; the whole frame when a stack
        address is passed)."""
        label = self.funcs[key].get("label")
        track = ("P", "T", "TO") if self.mode == "census" else ("P",)
        spd = next((x[1] for x in regs.get("sp", frozenset()) if x[0] == "SP"), None)
        held = {o: frozenset(x for x in v if x[0] in track) for o, v in stk.items()}
        held = {o: v for o, v in held.items() if v and spd is not None and o >= spd}
        argp = {}
        passes_sp = False
        for r in ARGS:
            v = {x for x in regs.get(r, frozenset()) if x[0] in track}
            sps = {("SP", x[1] - spd) for x in regs.get(r, frozenset()) if x[0] == "SP" and spd is not None and x[1] >= spd}
            if sps and held:
                v |= sps; passes_sp = True
            if any(x[0] == "SP" for x in regs.get(r, frozenset())) and spd is None and stk:
                rows.add(("stack", hex(i["ad"]), f"stack address passed to {why} with unknown sp", "-"))
            if v:
                argp[r] = frozenset(v)
        for o, v in held.items():
            if passes_sp or o - spd < 128:
                argp[f"stk{o - spd}"] = v
        hasp = any(x[0] == "P" for v in argp.values() for x in v)
        hast = any(x[0] in ("T", "TO") for v in argp.values() for x in v)
        ret = set()
        if any(t == ("name", "phy_get_romfuncs") for t in targets):
            ret.add(("a0", ("T",)))
        if not (hasp or hast):
            # no pointer passed: the callee can still return one it materialised itself (a root,
            # or a caller of one). Census: analyse every callee; summaries: the known returners.
            for t in targets:
                if t[0] == "unresolved":
                    continue
                nm0 = t[1] if t[0] == "name" else (self.funcs[self.rom_func_at(t[1])]["name"] if self.rom_func_at(t[1]) in self.funcs else None)
                if nm0 in EXTERNAL:
                    continue      # hand summaries: void or scalar returns
                for k in self.resolve_target(t, label):
                    if k[0] == "rom-mid":
                        # a mid-function ROM entry with no pointer passed: it could only return P by
                        # reading phy_param_rom itself; report() checks its enclosing function is not
                        # a slot reader (seeded)
                        self.midcalls.add(k[2]); continue
                    if self.mode == "census" or k in self.p_returners:
                        r = self.analyse(k, ())
                        if any(x[0] == "P" for _, x in r):
                            self.p_returners.add(k); self.seeded.add(key)
                            rows.add(("p-return", hex(i["ad"]), f"{why} -> {fname(k)} returns P "
                                      + ",".join(sorted(f"{rr}={fmt(((rr, frozenset({x})),)).split('=')[1]}" for rr, x in r if x[0] == "P")), "-"))
                        ret |= r
            if self.mode != "census":
                ret = {(r, x) for r, x in ret if x[0] == "P"} | {(r, x) for r, x in ret if x == ("T",)}
            return frozenset(ret)
        ctx = widen_ctx(argp)
        for t in targets:
            if t[0] == "unresolved":
                rows.add(("open", hex(i["ad"]), f"{why} unresolved with {fmt(ctx)}", "-"))
                if hast:
                    self.trows.append((key, hex(i["ad"]), f"T passed to unresolved {why}"))
                continue
            nm0 = t[1] if t[0] == "name" else (self.funcs[self.rom_func_at(t[1])]["name"] if self.rom_func_at(t[1]) in self.funcs else None)
            keys = [] if nm0 in EXTERNAL else self.resolve_target(t, label)
            if not keys:
                nm = nm0 or (t[1] if t[0] == "name" else hex(t[1]))
                ext = EXTERNAL.get(nm)
                verdict = self.apply_external(ext, regs, stk, spd, argp) if ext is not None else None
                if verdict is not None:
                    rows.add(("external", hex(i["ad"]), f"{nm} with {fmt(ctx)}: {ext['note']}", verdict))
                else:
                    rows.add(("open", hex(i["ad"]), f"{why}: no body for {nm} with {fmt(ctx)}", "-"))
                if hast:
                    self.trows.append((key, hex(i["ad"]), f"T passed to bodiless {nm}"))
                continue
            for k in keys:
                rows.add(("call", hex(i["ad"]), f"{why} -> {fname(k)} with {fmt(ctx)}", (k, ctx)))
                ret |= self.analyse(k, ctx)
        if self.mode != "census":
            ret = {(r, x) for r, x in ret if x[0] == "P"} | {(r, x) for r, x in ret if x == ("T",)}
        return frozenset(ret)

    def apply_external(self, ext, regs, stk, spd, argp):
        """'HIT' / 'no-hit' from a hand summary, or None when it does not cover the call."""
        ar = ext["arity"]
        live = [r for r in ARGS if ar is None or int(r[1]) < ar]
        if ar is not None and ar <= 8 and any(k.startswith("stk") for k in argp) and \
                not all(int(k[3:]) >= 0 for k in argp if k.startswith("stk")):
            return None
        for r in live:
            v = regs.get(r, frozenset())
            sps = [x for x in v if x[0] == "SP"]
            if sps and r != ext["writes"] and r != ext["copies_from"]:
                if ext["arity"] is not None:
                    return None      # a stack address the summary does not describe
            if sps and r == ext["copies_from"] and any(any(y[0] == "P" for y in sv) for sv in stk.values()):
                return None          # could copy a spilled P
            if sps and r == ext["writes"]:
                lo = min(x[1] for x in sps)
                for o in list(stk):
                    if o >= lo:
                        stk[o] = stk[o] | UNK     # weak update: P atoms stay
        hit = False
        if ext["writes"] in live:
            for x in regs.get(ext["writes"], frozenset()):
                if x[0] == "P":
                    k = x[1]
                    floor = None if k is None else (k[1] if isinstance(k, tuple) else k)
                    if floor is None or any(floor <= t for t in self.targets):
                        hit = True
        return "HIT" if hit else "no-hit"

    def transfer(self, i, regs, stk, rows, lo12, key):
        op, a = i["op"], i["a"]
        rd = a[0] if a and op not in NO_RD else None
        if rd is None or rd == "zero":
            return
        val = None
        src = [x for x in a[1:] if x in regs]
        mem = re.match(r"(-?\d+)\((\w+)\)$", a[1]) if len(a) == 2 else None
        rel = i["rel"]
        hi = next(((nm, ad) for t, nm, ad in rel if t == "R_RISCV_HI20"), None)
        try:
            if op == "lui" and hi:
                val = {("H", hi[0], hi[1])}
            elif op == "lui":
                val = {("K", (int(a[1], 0) << 12) & 0xffffffff)}
            elif op == "auipc" and not rel:
                val = {("K", (i["ad"] + (int(a[1], 0) << 12)) & 0xffffffff)}
            elif op == "auipc":
                val = None
            elif op == "li" and len(a) == 2:
                val = {("K", int(a[1], 0) & 0xffffffff)}
            elif op in ("addi", "mv") and lo12:
                nm, ad = lo12
                val = {("P", ad)} if nm == OBJ else {("S", nm, ad)}
                if nm == OBJ:
                    self.seeded.add(key)
            elif op == "mv" and len(a) == 2:
                val = regs.get(a[1])
            elif op == "addi" and len(a) == 3:
                imm = int(a[2], 0); val = set()
                for x in regs.get(a[1], frozenset()):
                    if x[0] == "P":
                        val.add(("P", padd(x[1], imm)))
                    elif x[0] == "SP":
                        val.add(("SP", x[1] + imm))
                    elif x[0] == "K":
                        val.add(("K", (x[1] + imm) & 0xffffffff))
                    elif x[0] == "S":
                        val.add(("S", x[1], x[2] + imm))
                    elif x[0] in ("T", "TO"):
                        val.add(("TO", (x[1] if x[0] == "TO" else 0) + imm))
                        self.trows.append((key, hex(i["ad"]), "addi on the table pointer (interior pointer tracked)"))
                    elif x[0] == "NN" and imm >= 0 and x[1] is not None and x[1] + imm < 2 ** 31:
                        val.add(("NN", x[1] + imm))   # strict: an unbounded NN + imm could pass 2^31
                    else:
                        val.add(("U",))
            elif op in ("zext.b", "zext.h") and len(a) == 2:
                if a[1] in regs and any(x[0] == "P" for x in regs[a[1]]):
                    rows.add(("a-mask", hex(i["ad"]), f"{op} leaves at most 16 bits of P (A-MASK)", "-"))
                val = {("NN", 0xff if op == "zext.b" else 0xffff)}
            elif op in ("mul", "srai") and not any(x[0] == "P" for s_ in src for x in regs[s_]):
                b1 = nn(regs.get(a[1], UNK))
                b2 = int(a[2], 0) if op == "srai" else nn(regs.get(a[2], UNK))
                if op == "srai" and isinstance(b1, int):
                    val = {("NN", b1 >> b2)}
                elif op == "srai" and b1 is None:
                    val = {("NN", None)}
                elif op == "mul" and isinstance(b1, int) and isinstance(b2, int) and b1 * b2 < 2 ** 31:
                    val = {("NN", b1 * b2)}
            elif op in ("lbu", "lhu"):
                val = {("NN", 0xff if op == "lbu" else 0xffff)}
            elif op in LOADS and mem:
                addrs = self.addr_atoms(regs.get(mem.group(2), frozenset()), int(mem.group(1)), lo12)
                val = set()
                if op == "lw" and (any(x[0] == "ROB" for x in regs.get(mem.group(2), frozenset())) or any(self.is_ro(x) for x in addrs)):
                    val.add(("RO",))
                for x in addrs:
                    if op != "lw":
                        continue
                    o = self.in_table(x)
                    if o is not None:
                        val.add(("F", o))
                    elif x == ("S", "g_phyFuns", 0) or x == ("S", "rom_phyFuns", 0) or (x[0] == "K" and x[1] == self.tbl_word):
                        val.add(("T",))
                    elif x == ("S", "phy_param_rom", 0) or (x[0] == "K" and x[1] == self.slot):
                        val.add(("P", 0)); self.seeded.add(key)
                    elif x[0] == "SP":
                        val |= set(stk.get(x[1], frozenset()))
                if lo12 and lo12[0] == OBJ or any(x[0] == "P" for x in addrs):
                    pass  # a load of phy_param contents: a value, not a pointer
            elif op in ("andi", "srli", "slli") and len(a) == 3 and a[1] in regs:
                imm = int(a[2], 0); v = regs[a[1]]; hp = any(x[0] == "P" for x in v)
                b = nn(v)
                if op == "andi":
                    val = {("NN", imm)} if imm >= 0 else None
                    keep = 0 <= imm <= 0xffff
                elif op == "srli":
                    val = {("NN", None if b is None or b is False else b >> imm)} if imm >= 1 else None
                    keep = imm >= 16
                else:
                    val = {("NN", b << imm)} if isinstance(b, int) and (b << imm) < 2 ** 31 else None
                    keep = imm >= 16
                if hp and keep:
                    rows.add(("a-mask", hex(i["ad"]), f"{op} {imm} leaves at most 16 bits of P (A-MASK)", "-"))
                elif hp:
                    val = {("P", None)}
                    rows.add(("pcalc", hex(i["ad"]), f"{op} on P", "-"))
            elif op == "add" and len(a) == 3 and any(x[0] == "P" for s in src for x in regs[s]):
                va, vb = regs.get(a[1], UNK), regs.get(a[2], UNK)
                pa, pb = [x for x in va if x[0] == "P"], [x for x in vb if x[0] == "P"]
                if pa and pb or (pa and nn(vb) is False) or (pb and nn(va) is False):
                    val = {("P", None)}
                    rows.add(("pcalc", hex(i["ad"]), f"{op} on P", "-"))
                else:
                    val = {("P", None if x[1] is None else ("ge", x[1][1] if isinstance(x[1], tuple) else x[1])) for x in (pa or pb)}
                    rows.add(("pidx", hex(i["ad"]), f"P + non-negative index: offset >= base", "-"))
            elif any(x[0] == "P" for s in src for x in regs[s]):
                val = {("P", None)}
                rows.add(("pcalc", hex(i["ad"]), f"{op} on P", "-"))
            elif any(x[0] in ("T", "TO") for s in src for x in regs[s]) and op not in LOADS:
                self.trows.append((key, hex(i["ad"]), f"{op} on the table pointer (slot unknown)"))
            elif op in ("add", "sh1add", "sh2add", "sh3add") and any(self.is_ro(x) for s in src for x in regs[s]):
                val = {("ROB",)}
            elif op == "add" and len(a) == 3 and nn(regs.get(a[1], UNK)) is not False and nn(regs.get(a[2], UNK)) is not False:
                b1, b2 = nn(regs[a[1]]), nn(regs[a[2]])
                val = {("NN", b1 + b2)} if b1 is not None and b2 is not None and b1 + b2 < 2 ** 31 else None
        except ValueError:
            val = None
        regs.pop(rd, None)
        if val:
            regs[rd] = frozenset(widen(val))


# ---------------------------------------------------------------- helpers
def refine(op, a, regs, taken):
    """branch refinement for a register whose value set is all constants (K) and a constant
    comparand: keep the constants consistent with the edge (sound: only exact K sets are cut)."""
    if op not in BR:
        return regs
    ops = {"beqz": ("beq", "zero"), "bnez": ("bne", "zero"), "blez": ("bge", "zero", True), "bgez": ("bge", None),
           "bltz": ("blt", None), "bgtz": ("blt", "zero", True)}
    if op in ops:
        spec = ops[op]
        if len(spec) == 3:          # blez x == bge zero,x ; bgtz x == blt zero,x
            r1, r2, cop = "zero", a[0], spec[0]
        else:
            r1, r2, cop = a[0], "zero", spec[0]
    else:
        if len(a) < 3:
            return regs
        cop = {"bgt": "blt", "ble": "bge", "bgtu": "bltu", "bleu": "bgeu"}.get(op, op)
        r1, r2 = (a[1], a[0]) if op in ("bgt", "ble", "bgtu", "bleu") else (a[0], a[1])
    v1, v2 = regs.get(r1, UNK), regs.get(r2, UNK)

    def sg(x):
        return x - 2 ** 32 if x >= 2 ** 31 else x
    test = {"beq": lambda x, y: x == y, "bne": lambda x, y: x != y, "blt": lambda x, y: sg(x) < sg(y),
            "bge": lambda x, y: sg(x) >= sg(y), "bltu": lambda x, y: x < y, "bgeu": lambda x, y: x >= y}[cop]
    out = None
    for r, v, other, first in ((r1, v1, v2, True), (r2, v2, v1, False)):
        if r == "zero" or not v or len(other) != 1:
            continue
        o = next(iter(other))
        if o[0] == "P" and isinstance(o[1], int) and cop in ("beq", "bne") and all(x[0] == "P" and isinstance(x[1], int) for x in v):
            keep = frozenset(x for x in v if (x[1] != o[1]) == (cop == "bne") or (x[1] == o[1]) == (cop == "beq") and False)
            keep = frozenset(x for x in v if ((x[1] == o[1]) == (cop == "beq")) == taken)
            if keep != v:
                out = dict(regs) if out is None else out
                out[r] = keep if keep else v
            continue
        if not all(x[0] == "K" for x in v) or o[0] != "K":
            continue
        c = next(iter(other))[1]
        keep = frozenset(x for x in v if test(x[1], c) == taken) if first else frozenset(x for x in v if test(c, x[1]) == taken)
        if keep != v:
            out = dict(regs) if out is None else out
            out[r] = keep if keep else v   # an infeasible edge keeps the set (no bottom value)
    return out if out is not None else regs


def nn(atoms):
    """max bound if every atom is a non-negative value (None = unbounded), else False."""
    if not atoms:
        return False
    b = 0
    for x in atoms:
        if x[0] == "NN":
            if x[1] is None or b is None:
                b = None
            else:
                b = max(b, x[1])
        elif x[0] == "K" and x[1] < 2 ** 31:
            b = None if b is None else max(b, x[1])
        else:
            return False
    return b


def padd(k, imm):
    if k is None:
        return None
    if isinstance(k, tuple):
        return ("ge", k[1] + imm) if imm >= 0 else None
    return k + imm


def widen(vals):
    vals = set(vals)
    ps = [x[1] for x in vals if x[0] == "P"]
    if ps:
        rest = {x for x in vals if x[0] != "P"}
        if None in ps:
            return rest | {("P", None)}
        ints = [k for k in ps if isinstance(k, int)]
        ges = [k[1] for k in ps if isinstance(k, tuple)]
        if len(ints) > PMAX or any(k > 0x400 or k < -64 for k in ints) or ges:
            return rest | {("P", ("ge", min(ints + ges)))}
    nns = [x[1] for x in vals if x[0] == "NN"]
    if len(nns) > 1:
        vals = {x for x in vals if x[0] != "NN"} | {("NN", None)}
    ks = [x for x in vals if x[0] in ("K", "H", "S", "SP")]
    if ("U",) in vals or len(ks) > 40:
        vals = {x for x in vals if x[0] not in ("K", "H")} | {("U",)}
        if len([x for x in vals if x[0] in ("S", "SP")]) > 8:
            vals = {x for x in vals if x[0] not in ("S", "SP")} | {("U",)}
    return vals


def join(a, b):
    """a key missing on one side is an unknown non-P value there (U); P atoms only grow."""
    out = {}
    for r in set(a) | set(b):
        va, vb = a.get(r, UNK), b.get(r, UNK)
        out[r] = va if va == vb else frozenset(widen(va | vb))
    return out


def widen_ctx(argp):
    out = []
    for r, v in sorted(argp.items()):
        ps = sorted((x[1] for x in v if x[0] == "P"), key=str)
        ints = [k for k in ps if isinstance(k, int)]
        if len(ints) > 4:
            v = frozenset({x for x in v if x[0] != "P"} | widen({("P", k) for k in ps} | {("P", ("ge", min(ints)))}))
        out.append((r, frozenset(v)))
    return tuple(out)


def fmt(ctx):
    return ";".join(f"{r}=" + "|".join(sorted(("P" + ("?" if x[1] is None else (f">={x[1][1]}" if isinstance(x[1], tuple) else f"+{x[1]}"))) if x[0] == "P" else (f"SP{x[1]:+d}" if x[0] == "SP" else x[0]) for x in v)) for r, v in ctx)


def fname(k):
    if k[0] == "ram":
        return f"{k[1]}:{k[2]}"
    if k[0] == "rom":
        return f"rom {k[2]}@{hex(k[1])}"
    return str(k)


def row_hits(row, t, ctx_floor=None):
    kind, _, _, rng = row
    if kind in ("retain", "open", "stack", "recursion", "indirect-jump"):
        return True
    if kind == "external":
        return rng == "HIT"
    if kind == "store":
        if rng == "unknown":
            return True
        if rng[0] == "ge":
            return t >= rng[1]
        return rng[0] <= t <= rng[1]
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="-")
    ap.add_argument("--rom-dis"); ap.add_argument("--rom-elf")
    ap.add_argument("--ld", action="append")
    ap.add_argument("--targets", default="230,239")
    ap.add_argument("--json")
    ap.add_argument("--reviewed", help="hand-reviewed sites (phyparam_reviewed.json)")
    ap.add_argument("--prior", action="append", help="earlier census output whose call-site escapes must all be covered")
    ap.add_argument("objs", nargs="+")
    a = ap.parse_args()
    pg = Program(a)
    # phase 1: table census and P roots
    roots = []
    import time; t0 = time.time()
    for n, key in enumerate(list(pg.funcs)):
        if n % 500 == 0:
            print(f"census {n}/{len(pg.funcs)} {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
        t1 = time.time()
        pg.analyse(key, ())
        if time.time() - t1 > 2:
            print(f"slow {fname(key)} {time.time() - t1:.0f}s", file=sys.stderr, flush=True)
        if key in pg.seeded:
            roots.append(key)
    census_rows = list(pg.trows)
    # phase 2
    pg.mode = "summary"; pg.memo.clear(); pg.partial.clear(); pg.rows.clear(); pg.trows = []
    for key in roots:
        pg.analyse(key, ())
    sys.exit(1 if report(pg, roots, census_rows, a) else 0)


def ctx_floor_ok(floor, ctx):
    """a reviewed row with ctx_floor holds only where each named register's P values are >= the floor."""
    if not floor:
        return True
    c = dict(ctx)
    for r, m in floor.items():
        ps = [x[1] for x in c.get(r, ()) if x[0] == "P"]
        if not ps or any(k is None or (k[1] if isinstance(k, tuple) else k) < m for k in ps):
            return False
    return True


def reviewed_key(k, ad):
    return f"{k[2]}+{ad}" if k[0] == "ram" else f"rom {k[2]}@{ad}"


def report(pg, roots, census_rows, a):
    t = pg.targets
    rev = json.load(open(a.reviewed))["sites"] if a.reviewed else {}
    used = set()
    print(f"# phyparam_summaries.py rev={pg.rev} targets={t}")
    print(f"# table: g_phyFuns_instance={hex(pg.tbl_base or 0)} size={pg.tbl_size} rom_phyFuns={hex(pg.tbl_word or 0)}"
          f" (initial word {hex(getattr(pg, 'tbl_word_init', 0))}); phy_param_rom={hex(pg.slot or 0)}")
    print(f"# table census: {len(set(census_rows))} rows to read (writes of the table/slot words; T leaving the model)")
    for r in sorted(set(census_rows), key=str):
        print("  census", fname(r[0]) if isinstance(r[0], tuple) else r[0], r[1], r[2])
    ov = {o: sorted(s) for o, s in pg.table_src.items() if any(x != "rom .data image" for x in s)}
    print(f"# slots overridden by code: {len(ov)}")
    for o in sorted(ov):
        print(f"  slot {o}: {sorted(map(str, pg.table[o]))} from {ov[o]}")
    contexts = sorted(pg.rows, key=lambda k: (fname(k[0]), fmt(k[1])))
    # per-context hits, with hand-reviewed sites (reviewed JSON) set apart
    own = {}
    for mk in contexts:
        hh, rr = [], []
        for r in pg.rows[mk]:
            if r[0] == "call" or not any(row_hits(r, x) for x in t):
                continue
            rk = reviewed_key(mk[0], r[1])
            if rk in rev and ctx_floor_ok(rev[rk].get("ctx_floor"), mk[1]):
                rr.append(r); used.add(rk)
            else:
                hh.append(r)
        own[mk] = (hh, rr)
    succ = {mk: {r[3] for r in pg.rows[mk] if r[0] == "call"} for mk in contexts}

    def closure(mk):
        seen, todo = set(), [mk]
        while todo:
            m = todo.pop()
            if m in seen:
                continue
            seen.add(m); todo += list(succ.get(m, ()))
        return seen
    seeded_names = {f["name"] for k, f in pg.funcs.items() if k in pg.seeded and k[0] == "rom"}
    bad = sorted(pg.midcalls & seeded_names)
    print(f"# mid-function ROM entries called without a pointer: {len(pg.midcalls)} enclosing functions, "
          f"{len(bad)} of them read phy_param_rom" + (f": {bad}" if bad else ""))
    print(f"# functions returning P to a caller that passed none: {len(pg.p_returners)}")
    for k in sorted(pg.p_returners, key=fname):
        print("  p-returner", fname(k))
    print(f"# roots (functions holding a P seed or receiving P from a call): {len(roots)}")
    print(f"# summarised (function, argument context) pairs: {len(contexts)}")
    for mk in contexts:
        k, ctx = mk
        rows = pg.rows[mk]
        rel = [r for r in rows if r[0] != "call"]
        calls = [r for r in rows if r[0] == "call"]
        hh, rr = own[mk]
        print(f"{fname(k)} [{fmt(ctx) or 'root'}]: {'HIT' if hh else ('reviewed' if rr else 'no hit')}"
              f" (stores {sum(1 for r in rel if r[0] == 'store')}, calls {len(calls)})")
        for r in sorted(rel, key=lambda r: (r[0], r[1], r[2], str(r[3]))):
            print("   ", r[0], r[1], r[2], r[3])
        for r in sorted(calls, key=lambda r: (int(r[1], 16), r[2])):
            print("    call", r[1], r[2])
    # call sites of the roots: verdict over everything the callee reaches
    sites = []
    for k in roots:
        mk = (k, ())
        for r in sorted((r for r in pg.rows.get(mk, ()) if r[0] in ("call", "external", "open") and r[1] != "-"),
                        key=lambda r: (int(r[1], 16), r[0], r[2])):
            if r[0] == "call":
                reach = closure(r[3])
                hh = sorted({(fname(m[0]), fmt(m[1]), x[0], x[1], str(x[3])) for m in reach for x in own.get(m, ([], []))[0]})
                rr = sorted({reviewed_key(m[0], x[1]) for m in reach for x in own.get(m, ([], []))[1]})
            else:
                reach = ()
                hh = [(fname(k), "root", r[0], r[1], str(r[3]))] if any(row_hits(r, x) for x in t) and reviewed_key(k, r[1]) not in rev else []
                rr = [reviewed_key(k, r[1])] if any(row_hits(r, x) for x in t) and reviewed_key(k, r[1]) in rev else []
            sites.append({"root": fname(k), "kind": k[0], "site": r[1], "call": r[2] if r[0] == "call" else f"{r[0]}: {r[2]}",
                          "verdict": "HIT" if hh else ("reviewed" if rr else "no-write"),
                          "contexts": len(reach), "hits": hh, "reviewed": rr})
    root_rows = []
    for k in roots:
        hh, rr = own.get((k, ()), ([], []))
        for x in hh:
            root_rows.append({"root": fname(k), "row": list(map(str, x[:4])), "verdict": "HIT"})
        for x in rr:
            root_rows.append({"root": fname(k), "row": list(map(str, x[:4])), "verdict": "reviewed",
                              "why": rev[reviewed_key(k, x[1])]})
    root_rows.sort(key=lambda x: (x["root"], x["row"]))
    print(f"# call sites in the roots that pass P: {len(sites)} "
          f"(RAM {sum(1 for x in sites if x['kind'] == 'ram')}, ROM {sum(1 for x in sites if x['kind'] == 'rom')})")
    for v in ("no-write", "reviewed", "HIT"):
        print(f"#   {v}: {sum(1 for x in sites if x['verdict'] == v)}")
    for x in sites:
        print(f"  site {x['root']} {x['site']} {x['verdict']} ({x['contexts']} contexts) {x['call']}")
        for h in x["hits"]:
            print("      HIT", h)
        for h in x["reviewed"]:
            print("      reviewed", h)
    print(f"# stores and escapes in the roots themselves at {t}: {len(root_rows)}")
    for x in root_rows:
        print(f"  root {x['root']} {x['row']} {x['verdict']}")
    stale = sorted(set(k for k in rev if (k.startswith("rom ") == (pg.rev != "-")) or not k.startswith("rom ")) - used)
    stale = [k for k in stale if not k.startswith("rom ") or k.split("@")[0] in {f"rom {f['name']}" for f in pg.funcs.values() if f["kind"] == "rom"}]
    stale = [k for k in stale if rev[k].get("revs") in (None, pg.rev) or pg.rev in rev[k].get("revs", [])]
    print(f"# reviewed entries not matched by any row (stale): {len(stale)}")
    for k in stale:
        print("  stale", k)
    unrev = sorted({h for x in sites for h in x["hits"]}) + [x for x in root_rows if x["verdict"] == "HIT"]
    print(f"# unreviewed hits: {len(unrev)}")
    if a.prior:
        prior_check(a.prior, sites, pg)
    if a.json:
        json.dump({"rev": pg.rev, "targets": t, "table_overrides": {str(o): sorted(map(str, pg.table[o])) for o in sorted(ov)},
                   "census_rows": sorted({f"{fname(r[0]) if isinstance(r[0], tuple) else r[0]} {r[1]} {r[2]}" for r in census_rows}),
                   "roots": sorted(fname(k) for k in roots), "sites": sites, "root_rows": root_rows,
                   "unreviewed": [str(u) for u in unrev], "stale_reviewed": stale},
                  open(a.json, "w"), indent=1, sort_keys=True)
    return len(unrev) + len(stale) + len(bad)


def prior_check(paths, sites, pg):
    """every call-site escape of the earlier census (phyparam_writers.py / romparam.py) must be a site here."""
    have = {(x["root"].split(":")[-1].split("@")[0].replace("rom ", ""), int(x["site"], 16)) for x in sites}
    miss = []; n = 0
    for p in paths:
        fn = None
        for l in open(p):
            m = re.match(r"^\S+\((\S+)\) \S+ (\S+):$", l) or re.match(r"^(\S+)(): slot accesses", l)
            m2 = re.match(r"^(\S+): slot accesses", l)
            if m2:
                fn = m2.group(1)
            elif m:
                fn = m.group(2)
            e = re.match(r"\s+\('escape', '(0x[0-9a-f]+)', 'call ", l)
            if e and fn:
                n += 1
                if (fn, int(e.group(1), 16)) not in have and (fn, int(e.group(1), 16) + 4) not in have:
                    miss.append(f"{fn} {e.group(1)}")
    miss = sorted(set(miss))
    print(f"# earlier-census call-site escapes: {n} rows, {len(miss)} sites not among the sites above")
    for m in miss:
        print("  prior-missing", m)


if __name__ == "__main__":
    main()
