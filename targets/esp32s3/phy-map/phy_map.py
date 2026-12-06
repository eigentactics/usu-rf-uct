#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Map ESP32-S3 retail libphy.a / libcoexist.a functions onto their ESP32-C3 counterparts.

For every function symbol in the S3 (Xtensa LX7) and C3 (RV32IMC) retail archives this
extracts a structural fingerprint and compares same-name pairs:

  calls      ordered direct callees (Xtensa call*/ASM_EXPAND callx*, RISC-V CALL/JAL relocs)
  call_args  constant arguments at each direct call (registers tracked through
             lui/addi/li/movi/l32r within the function; heuristic, see README)
  refs       named symbols referenced (data, function pointers), and rodata strings
  mmio       absolute addresses 0x60000000..0x600fffff used as load/store targets or
             materialized as constants (peripheral registers)
  consts     materialized constants outside the 12-bit immediate range of both ISAs
             (|v| > 2047), other than MMIO / RAM / ROM addresses
  branches   conditional branches (Xtensa adds conditional moves, min/max and zero-overhead
             loops, which replace branches RISC-V must emit)

Classes (same name, or paired by ROM/RAM prefix or version suffix, see README):
  equivalent           callees in order, constant call args, refs, wide consts, symbol fields
                       and MMIO all match; branch counts within tolerance
  equivalent_mod_mmio  as above except peripheral register addresses differ
  equivalent_trivial   both fingerprints empty (nothing to compare; e.g. register-free leaf)
  differs_weak         only weak differences: mask-like or off-by-one constants, branch
                       counts, g_phyFuns ROM-table slot offsets (chip-specific, undecoded)
  differs              a strong difference: callees, call order, call args, refs, fields,
                       non-mask constants
  s3_only / c3_only    no counterpart in the other chip's archive

This is structural correspondence across two ISAs and two compilations, not equivalence.

  phy_map.py [--out phy_map.json] [--idf ~/esp/esp-idf] [--repo .]
"""
import argparse, collections, glob, json, os, pathlib, re, struct, subprocess, sys

HOME = os.path.expanduser("~")
ARCHIVES = {
    "libphy.a": ("components/esp_phy/lib/esp32s3/libphy.a", "components/esp_phy/lib/esp32c3/libphy.a"),
    "libcoexist.a": ("components/esp_coex/lib/esp32s3/libcoexist.a", "components/esp_coex/lib/esp32c3/libcoexist.a"),
}
ROM_LD = {"s3": "components/esp_rom/esp32s3/ld/*.ld", "c3": "components/esp_rom/esp32c3/ld/*.ld"}
MMIO = (0x60000000, 0x60100000)
NOT_CONST = ((0x3FC80000, 0x3FD00000), (0x40000000, 0x40060000), (0x40370000, 0x40400000),
             (0x42000000, 0x44000000), (0x3C000000, 0x3E000000), (0x50000000, 0x50002000))


def tool(pattern):
    hits = sorted(glob.glob(f"{HOME}/.espressif/tools/{pattern}"))
    if not hits:
        sys.exit(f"tool not found: {pattern}")
    return hits[-1]


# ---------------------------------------------------------------- ELF / ar reading
class Elf:
    def __init__(self, name, data):
        self.name, self.d = name, data
        shoff, = struct.unpack_from("<I", data, 0x20)
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x2E)
        raw = [struct.unpack_from("<10I", data, shoff + i * shentsize) for i in range(shnum)]
        strtab = raw[shstrndx]
        self.secs = []
        for i, s in enumerate(raw):
            self.secs.append(dict(idx=i, name=self._str(strtab[4], s[0]), type=s[1], flags=s[2],
                                  off=s[4], size=s[5], link=s[6], info=s[7], entsize=s[9]))
        self.by_name = {s["name"]: s for s in self.secs}
        self.syms = []
        for s in self.secs:
            if s["type"] == 2:
                stro = self.secs[s["link"]]["off"]
                for j in range(s["size"] // 16):
                    n, v, sz, info, oth, shn = struct.unpack_from("<IIIBBH", data, s["off"] + j * 16)
                    nm = self._str(stro, n)
                    typ = info & 15
                    if typ == 3 and shn < len(self.secs):
                        nm = self.secs[shn]["name"]
                    self.syms.append(dict(name=nm, value=v, size=sz, bind=info >> 4, type=typ, shndx=shn))
        self.named = collections.defaultdict(list)
        for y in self.syms:
            if y["type"] in (0, 1, 2) and y["name"] and not y["name"].startswith((".L", "$")):
                self.named[y["shndx"]].append(y)
        self.relocs = collections.defaultdict(dict)   # section idx -> {offset: (type, symname, addend, sym)}
        for s in self.secs:
            if s["type"] in (4, 9):
                ent = 12 if s["type"] == 4 else 8
                for j in range(s["size"] // ent):
                    o = s["off"] + j * ent
                    off, info = struct.unpack_from("<II", data, o)
                    add = struct.unpack_from("<i", data, o + 8)[0] if ent == 12 else 0
                    sym = self.syms[info >> 8] if (info >> 8) < len(self.syms) else None
                    self.relocs[s["info"]].setdefault(off, []).append((info & 0xFF, sym["name"] if sym else "", add, sym))

    def _str(self, base, off):
        end = self.d.index(b"\0", base + off)
        return self.d[base + off:end].decode("latin1")

    def word(self, sec, off):
        s = self.by_name.get(sec)
        if s is None or s["type"] == 8 or off + 4 > s["size"]:
            return None
        return struct.unpack_from("<I", self.d, s["off"] + off)[0]

    def cstr(self, sec, off):
        s = self.by_name.get(sec)
        if s is None or s["type"] == 8 or off >= s["size"]:
            return None
        b = self.d[s["off"] + off:s["off"] + s["size"]]
        b = b[:b.index(b"\0")] if b"\0" in b else b
        t = b.decode("latin1")
        return t if t and all(32 <= ord(c) < 127 or c in "\n\t" for c in t) else None


def read_ar(path):
    d = pathlib.Path(path).read_bytes()
    assert d[:8] == b"!<arch>\n"
    pos, longnames, out = 8, b"", []
    while pos + 60 <= len(d):
        hdr = d[pos:pos + 60]
        name = hdr[:16].decode().strip()
        size = int(hdr[48:58].decode().strip())
        body = d[pos + 60:pos + 60 + size]
        if name == "//":
            longnames = body
        elif name not in ("/", "/SYM64/"):
            if name.startswith("/") and name[1:].isdigit():
                o = int(name[1:])
                name = longnames[o:longnames.index(b"/\n", o)].decode()
            out.append(Elf(name.rstrip("/"), body))
        pos += 60 + size + (size & 1)
    return out


# ---------------------------------------------------------------- disassembly
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2,8}\s+)*?([a-z][\w.]*)\s*(.*)$")


def disassemble(objdump, path):
    """{(member_index, section): {offset: (mnemonic, operands)}}"""
    out = subprocess.check_output([objdump, "-d", "--no-show-raw-insn", path], text=True, errors="replace")
    res, member, sec = collections.defaultdict(dict), -1, None
    for line in out.splitlines():
        if re.match(r"^\S+\.o:\s+file format", line):
            member += 1
            continue
        m = re.match(r"^Disassembly of section (\S+):", line)
        if m:
            sec = m.group(1)
            continue
        m = INSN.match(line)
        if m and sec and member >= 0:
            ops = m.group(3).split("#")[0].split("<")[0].strip()
            res[(member, sec)][int(m.group(1), 16)] = (m.group(2), ops)
    return res


# ---------------------------------------------------------------- per-ISA analysis
XT_BR = {"beq", "bne", "bge", "blt", "bgeu", "bltu", "beqz", "bnez", "bgez", "bltz", "beqi", "bnei",
         "bgei", "blti", "bgeui", "bltui", "bbci", "bbsi", "bbc", "bbs", "bany", "bnone", "ball",
         "bnall", "beqz.n", "bnez.n", "bbci.l", "bbsi.l"}
XT_SEL = {"moveqz", "movnez", "movltz", "movgez", "min", "max", "minu", "maxu", "movt", "movf",
          "salt", "saltu", "clamps"}
XT_LOOP = {"loop", "loopnez", "loopgtz"}
XT_STORE = {"s8i", "s16i", "s32i", "s32i.n", "s32ri", "s32c1i", "ssi", "ssip", "ssx", "ssxp"}
XT_LOAD = {"l8ui", "l16ui", "l16si", "l32i", "l32i.n", "l32ai", "lsi", "lsip", "lsx"}
RV_BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
         "bgt", "ble", "bgtu", "bleu", "c.beqz", "c.bnez"}
RV_STORE = {"sb", "sh", "sw", "c.sw", "c.swsp"}
RV_LOAD = {"lb", "lbu", "lh", "lhu", "lw", "c.lw", "c.lwsp"}
RV_NODEST = RV_STORE | RV_BR | {"j", "jr", "ret", "nop", "fence", "ecall", "ebreak", "c.j", "c.jr"}


def addr_kind(v):
    v &= 0xFFFFFFFF
    if MMIO[0] <= v < MMIO[1]:
        return "mmio"
    if any(lo <= v < hi for lo, hi in NOT_CONST):
        return "addr"
    return None


def ref_at(elf, sym, add):
    """Name a relocation target as (name, offset within it). Section symbols and local
    anchors (.LANCHORn, .Lnnn) resolve to the named symbol covering value+addend, else to
    the rodata string there; otherwise None (jump tables, unnamed locals)."""
    if sym is None:
        return None
    local = sym["type"] == 3 or sym["name"].startswith(".L") or sym["name"].startswith("$")
    if not local:
        return sym["name"], add
    shn = sym["shndx"]
    if not 0 < shn < len(elf.secs):
        return None
    off = (0 if sym["type"] == 3 else sym["value"]) + add
    for y in elf.named.get(shn, ()):
        if y["value"] <= off < y["value"] + max(y["size"], 1):
            return y["name"], off - y["value"]
    sec = elf.secs[shn]["name"]
    if sec.startswith((".rodata", ".dram", ".srodata")):
        t = elf.cstr(sec, off)
        if t is not None:
            return "str:" + t, 0
    return None


def norm_ref(elf, sym, add):
    r = ref_at(elf, sym, add)
    return r[0] if r else None


def s32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def parse_int(t):
    t = t.strip()
    try:
        return int(t, 0)
    except ValueError:
        return None


class Fn:
    def __init__(self, name):
        self.name = name
        self.calls, self.call_args, self.refs = [], [], collections.Counter()
        self.mmio, self.consts = set(), collections.Counter()
        self.branches = self.selects = self.loops = self.indirect = self.insns = 0
        self.size = 0
        self.pending = []
        self.fields = set()

    # Symbolic register values: ("@sym", name, off) = address of name+off;
    # ("@ptr", name, off) = value loaded from name+off. Accesses are word-granular.
    def sym_access(self, base, disp, store=False):
        rw = ":w" if store else ":r"
        if base[0] == "@sym":
            self.fields.add(f"{base[1]}+{(base[2] + disp) & ~3:#x}{rw}")
            return ("@ptr", base[1], base[2] + disp)
        if base[0] == "@ptr" and not base[1].startswith("str:"):
            self.fields.add(f"{base[1]}+{base[2] & ~3:#x}->{disp & ~3:#x}{rw}")
        return None

    # A materialized value (lui/li/movi/l32r/addi result) is pending until the function ends.
    # If it is consumed as an address base or as the input of an addi, it is cancelled, so
    # only effective addresses and values used as such are recorded.
    def mat(self, v):
        self.pending.append(v)
        return (v, len(self.pending) - 1)

    def consume(self, rv):
        if rv is not None and len(rv) == 2 and rv[1] is not None:
            self.pending[rv[1]] = None

    def access(self, a):
        if addr_kind(a) == "mmio":
            self.mmio.add(a & 0xFFFFFFFF)

    def flush(self):
        for v in self.pending:
            if v is None:
                continue
            k = addr_kind(v)
            if k == "mmio":
                self.mmio.add(v & 0xFFFFFFFF)
            elif k is None and not -2048 <= s32(v) <= 2047:
                self.consts[s32(v)] += 1
        self.pending = []

    def summary(self):
        return dict(size=self.size, insns=self.insns, calls=self.calls,
                    call_args=[list(a) for a in self.call_args], refs=sorted(self.refs),
                    mmio=[hex(v) for v in sorted(self.mmio)], fields=sorted(self.fields),
                    consts=sorted(hex(v & 0xFFFFFFFF) for v in self.consts.elements()),
                    branches=self.branches, selects=self.selects, loops=self.loops,
                    indirect_calls=self.indirect)


def fmt_arg(rv):
    if rv is None or rv[0] is None:
        return "?"
    if len(rv) == 3:
        return ("&" if rv[0] == "@sym" else "*") + f"{rv[1]}+{rv[2]:#x}"
    v = rv[0]
    return hex(v & 0xFFFFFFFF) if not -2048 <= s32(v) <= 2047 else str(s32(v))


def analyze_xtensa(elf, sec, insns, start, end, fn):
    sidx = elf.by_name[sec]["idx"]
    rel = elf.relocs.get(sidx, {})
    regs, pending = {}, None
    for off in sorted(o for o in insns if start <= o < end):
        mn, ops = insns[off]
        fn.insns += 1
        ar = [o.strip() for o in ops.split(",")] if ops else []
        rs = rel.get(off, [])
        expand = next((r for r in rs if r[0] == 11), None)          # R_XTENSA_ASM_EXPAND
        slot = next((r for r in rs if r[0] == 20), None)            # R_XTENSA_SLOT0_OP
        if mn == "l32r" and ar:
            regs.pop(ar[0], None)
            if slot and slot[3] is not None:
                lsec, loff = slot[3]["name"], slot[2]
                lit_rel = elf.relocs.get(elf.by_name.get(lsec, {}).get("idx"), {}).get(loff)
                if lit_rel:
                    t, nm, add, sym = lit_rel[0]
                    add += elf.word(lsec, loff) or 0             # R_XTENSA_32 keeps part of the addend in place
                    if expand:
                        pending = expand[1]
                    else:
                        r = ref_at(elf, sym, add)
                        if r:
                            fn.refs[r[0]] += 1
                            regs[ar[0]] = ("@sym", r[0], r[1])
                else:
                    v = elf.word(lsec, loff)
                    if v is not None:
                        regs[ar[0]] = fn.mat(s32(v))
            continue
        if mn in ("movi", "movi.n") and len(ar) == 2:
            v = parse_int(ar[1])
            if v is not None:
                regs[ar[0]] = fn.mat(v)
            else:
                regs.pop(ar[0], None)
            continue
        if mn in ("addi", "addi.n", "addmi") and len(ar) == 3 and regs.get(ar[1]) is not None:
            base = regs[ar[1]]
            if len(base) == 3:
                regs[ar[0]] = (base[0], base[1], base[2] + (parse_int(ar[2]) or 0)) if base[0] == "@sym" else None
                continue
            fn.consume(base)
            regs[ar[0]] = fn.mat(s32(base[0] + (parse_int(ar[2]) or 0)))
            continue
        if mn in ("mov", "mov.n") and len(ar) == 2:
            if ar[1] in regs:
                regs[ar[0]] = regs[ar[1]]
            else:
                regs.pop(ar[0], None)
            continue
        if (mn in XT_STORE or mn in XT_LOAD) and len(ar) == 3:
            base = regs.get(ar[1])
            loaded = None
            if base is not None and len(base) == 3:
                loaded = fn.sym_access(base, parse_int(ar[2]) or 0, mn in XT_STORE)
            elif base is not None:
                fn.consume(base)
                fn.access(base[0] + (parse_int(ar[2]) or 0))
            if mn in XT_LOAD:
                regs[ar[0]] = loaded
            continue
        if mn in ("call0", "call4", "call8", "call12", "callx0", "callx4", "callx8", "callx12"):
            w = int(re.sub(r"\D", "", mn) or 0)
            argregs = [f"a{2 + w + i}" for i in range(4)] if w else ["a2", "a3", "a4", "a5"]
            if mn.startswith("callx"):
                callee, pending = pending, None
            else:
                callee = slot[1] if slot else (rs[0][1] if rs else None)
            if callee:
                fn.calls.append(callee)
                fn.call_args.append((callee, *[fmt_arg(regs.get(r)) for r in argregs]))
            else:
                fn.indirect += 1
            for i in range(w, 16):
                regs.pop(f"a{i}", None)
            if not w:
                regs.clear()
            continue
        if mn in XT_BR:
            fn.branches += 1
            continue
        if mn in XT_SEL:
            fn.selects += 1
        if mn in XT_LOOP:
            fn.loops += 1
            continue
        if mn in ("j", "jx", "ret", "retw", "ret.n", "retw.n", "memw", "nop", "nop.n", "entry", "isync",
                  "rsync", "esync", "dsync", "extw", "excw"):
            if mn == "entry":
                regs.clear()
            continue
        if mn in ("mulsh", "muluh"):                 # division by constant via magic multiply
            for r in ar[1:]:
                fn.consume(regs.get(r))
        if ar:
            regs.pop(ar[0], None)
    fn.flush()


RV_CALLER = {"ra", "t0", "t1", "t2", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "t3", "t4", "t5", "t6"}


def analyze_riscv(elf, sec, insns, start, end, fn, known_funcs):
    sidx = elf.by_name[sec]["idx"]
    rel = elf.relocs.get(sidx, {})
    regs = {}

    def call(target):
        fn.calls.append(target)
        fn.call_args.append((target, *[fmt_arg(regs.get(f"a{i}")) for i in range(4)]))
        for k in RV_CALLER:
            regs.pop(k, None)

    for off in sorted(o for o in insns if start <= o < end):
        mn, ops = insns[off]
        fn.insns += 1
        ar = [o.strip() for o in ops.split(",")] if ops else []
        # drop RELAX and local branch/jump relocs (BRANCH, RVC_BRANCH, RVC_JUMP)
        rs = [r for r in rel.get(off, []) if r[0] not in (51, 16, 44, 45)]
        kinds = {r[0] for r in rs}
        if mn in RV_BR:
            fn.branches += 1
            continue
        if kinds & {18, 19}:                                          # CALL / CALL_PLT (auipc+jalr)
            call(next(r for r in rs if r[0] in (18, 19))[1])
            continue
        if 17 in kinds:                                               # R_RISCV_JAL
            r = next(r for r in rs if r[0] == 17)
            sym = r[3]
            if sym is not None and sym["type"] != 3 and not sym["name"].startswith(".L"):
                call(sym["name"])                                     # jal / tail-call j to a function
            continue
        if mn in ("jalr", "c.jalr") and not (ar and ar[0] in ("t1",) and off - 4 in insns):
            fn.indirect += 1
            for k in RV_CALLER:
                regs.pop(k, None)
            continue
        sref = None
        for r in rs:
            if r[0] in (26, 27, 28, 23, 24, 25):                      # HI20 / LO12 / PCREL
                ref = ref_at(elf, r[3], r[2])
                if ref:
                    sref = ref
                    if r[0] in (26, 23):                              # count each materialization once
                        fn.refs[ref[0]] += 1
        m = re.match(r"(-?\w+)\((\w+)\)", ar[-1]) if ar else None
        if rs and ar:
            if sref and (mn in RV_LOAD or mn in RV_STORE):
                loaded = fn.sym_access(("@sym", sref[0], sref[1]), 0, mn in RV_STORE)
                if mn in RV_LOAD:
                    regs[ar[0]] = loaded
            elif sref and mn in ("lui", "c.lui", "addi", "c.addi", "auipc", "mv", "c.mv"):
                regs[ar[0]] = ("@sym", sref[0], sref[1])
            elif mn in RV_LOAD or mn not in RV_NODEST:
                regs.pop(ar[0], None)
            continue
        if mn in ("lui", "c.lui") and len(ar) == 2:
            regs[ar[0]] = fn.mat(s32((parse_int(ar[1]) or 0) << 12))
            continue
        if mn in ("li", "c.li") and len(ar) == 2:
            v = parse_int(ar[1])
            if v is not None:
                regs[ar[0]] = fn.mat(v)
            else:
                regs.pop(ar[0], None)
            continue
        if mn in ("addi", "c.addi") and len(ar) == 3 and regs.get(ar[1]) is not None:
            base = regs[ar[1]]
            if len(base) == 3:
                regs[ar[0]] = (base[0], base[1], base[2] + (parse_int(ar[2]) or 0)) if base[0] == "@sym" else None
                continue
            fn.consume(base)
            regs[ar[0]] = fn.mat(s32(base[0] + (parse_int(ar[2]) or 0)))
            continue
        if mn in ("mv", "c.mv") and len(ar) == 2:
            if ar[1] in regs:
                regs[ar[0]] = regs[ar[1]]
            else:
                regs.pop(ar[0], None)
            continue
        if (mn in RV_LOAD or mn in RV_STORE) and m:
            base = regs.get(m.group(2))
            loaded = None
            if base is not None and len(base) == 3:
                loaded = fn.sym_access(base, parse_int(m.group(1)) or 0, mn in RV_STORE)
            elif base is not None:
                fn.consume(base)
                fn.access(base[0] + (parse_int(m.group(1)) or 0))
            if mn in RV_LOAD:
                regs[ar[0]] = loaded
            continue
        if mn in RV_BR:
            fn.branches += 1
            continue
        if mn in ("mulh", "mulhu", "mulhsu"):
            for r in ar[1:]:
                fn.consume(regs.get(r))
        if mn not in RV_NODEST and ar:
            regs.pop(ar[0], None)
    fn.flush()


def functions(elfs, dis, isa, known_funcs=frozenset()):
    out = {}
    for mi, elf in enumerate(elfs):
        for s in elf.secs:
            if not (s["flags"] & 4) or s["type"] != 1:
                continue
            fsyms = sorted((y for y in elf.syms if y["shndx"] == s["idx"] and y["type"] == 2), key=lambda y: y["value"])
            insns = dis.get((mi, s["name"]), {})
            for k, y in enumerate(fsyms):
                end = y["value"] + y["size"] if y["size"] else (fsyms[k + 1]["value"] if k + 1 < len(fsyms) else s["size"])
                fn = Fn(y["name"])
                fn.size = end - y["value"]
                fn.member, fn.section, fn.global_ = elf.name, s["name"], y["bind"] == 1
                if isa == "xtensa":
                    analyze_xtensa(elf, s["name"], insns, y["value"], end, fn)
                else:
                    analyze_riscv(elf, s["name"], insns, y["value"], end, fn, known_funcs)
                key = y["name"] if y["name"] not in out else f"{y['name']}@{elf.name}"
                out[key] = fn
    return out


# ---------------------------------------------------------------- comparison
def rom_names(idf, pattern):
    names = {}
    for p in glob.glob(os.path.join(idf, pattern)):
        for line in pathlib.Path(p).read_text(errors="replace").splitlines():
            m = re.match(r"^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)", line)
            if m:
                names[m.group(1)] = (m.group(2), os.path.basename(p))
    return names


ROMPFX = re.compile(r"^(?:rom|ram)\d*_")


ALIAS = {}   # C3 name -> S3 name for paired (renamed / version-suffix) functions, per archive


def logical(name):
    """ROM-patch naming differs by chip: C3 calls ram1_/rom1_/rom2_X where S3 calls ram_/rom_X."""
    name = ALIAS.get(name, name)
    return ROMPFX.sub("", re.sub(r"\.(?:part|constprop|isra)\.\d+$", "", name))


def is_mask(v):
    v &= 0xFFFFFFFF
    for x in (v, ~v & 0xFFFFFFFF):
        if x and ((x >> (x & -x).bit_length() - 1) + 1) & (x >> (x & -x).bit_length() - 1) == 0:
            return True
    return False


STRONG = ("callees", "call_order", "call_args", "refs", "consts", "fields")
# Runtime-filled ROM dispatch tables: slot layouts are chip-specific and not decoded here.
ROM_TABLES = ("g_phyFuns+", "rom_phyFuns+")


def compare(a, b):
    """a = S3 Fn, b = C3 Fn -> (class, modulo, differences).

    Strong differences: callees, call order, constant call arguments, referenced symbols or
    strings, constants that are not plausibly codegen. Weak: constants that are contiguous
    bit masks or differ by 1 from a partner (mask vs shift pair, < vs <=), branch counts
    outside tolerance. Modulo (still equivalent): ROM/RAM callee aliases, MMIO addresses."""
    diffs, modulo = [], []
    la, lb = [logical(c) for c in a.calls], [logical(c) for c in b.calls]
    if la != lb:
        ca, cb = collections.Counter(la), collections.Counter(lb)
        if ca == cb:
            diffs.append(dict(kind="call_order", s3=a.calls, c3=b.calls))
        else:
            diffs.append(dict(kind="callees", s3_only=sorted((ca - cb).elements()), c3_only=sorted((cb - ca).elements())))
    else:
        if a.calls != b.calls:
            modulo.append(dict(kind="rom_alias", pairs=sorted({(x, y) for x, y in zip(a.calls, b.calls) if x != y})))
        argd = []
        for x, y in zip(a.call_args, b.call_args):
            if any(p != q and p != "?" and q != "?" for p, q in zip(x[1:], y[1:])):
                argd.append(dict(callee=x[0], s3=list(x[1:]), c3=list(y[1:])))
        if argd:
            diffs.append(dict(kind="call_args", sites=argd))
    ra = {logical(r) for r in a.refs if r + "+" not in ROM_TABLES}
    rb = {logical(r) for r in b.refs if r + "+" not in ROM_TABLES}
    if ra != rb:
        diffs.append(dict(kind="refs", s3_only=sorted(ra - rb), c3_only=sorted(rb - ra)))
    for kind, pick in (("fields", lambda f: not f.startswith(ROM_TABLES)),
                       ("rom_table", lambda f: f.startswith(ROM_TABLES))):
        fa = {logical(f) for f in a.fields if pick(f)}
        fb = {logical(f) for f in b.fields if pick(f)}
        if fa != fb:
            diffs.append(dict(kind=kind, s3_only=sorted(fa - fb), c3_only=sorted(fb - fa)))
    sa, sb = set(a.consts), set(b.consts)
    xa, xb = sa - sb, sb - sa
    weak = {v for v in xa | xb if is_mask(v) or (v + 1) in (xa | xb) or (v - 1) in (xa | xb)}
    if xa - weak or xb - weak:
        diffs.append(dict(kind="consts", s3_only=[hex(v & 0xFFFFFFFF) for v in sorted(xa - weak)],
                          c3_only=[hex(v & 0xFFFFFFFF) for v in sorted(xb - weak)]))
    if weak:
        diffs.append(dict(kind="consts_weak", s3_only=[hex(v & 0xFFFFFFFF) for v in sorted(xa & weak)],
                          c3_only=[hex(v & 0xFFFFFFFF) for v in sorted(xb & weak)]))
    xbr = a.branches + a.selects + a.loops
    tol = max(1, b.branches // 5)
    if not (b.branches <= xbr + tol and a.branches <= b.branches + tol):
        diffs.append(dict(kind="branches", s3=dict(branches=a.branches, selects=a.selects, loops=a.loops), c3=b.branches))
    if a.mmio != b.mmio:
        modulo.append(dict(kind="mmio", s3_only=[hex(v) for v in sorted(a.mmio - b.mmio)],
                           c3_only=[hex(v) for v in sorted(b.mmio - a.mmio)]))
    if any(d["kind"] in STRONG for d in diffs):
        return "differs", modulo, diffs
    if diffs:
        return "differs_weak", modulo, diffs
    # how much the verdict rests on: items compared on the S3 side
    def evidence(f):
        return len(f.calls) + len(f.refs) + len(f.consts) + len(f.fields) + len(f.mmio)
    if evidence(a) + evidence(b) == 0:
        return "equivalent_trivial", modulo, []
    if any(m["kind"] == "mmio" for m in modulo):
        return "equivalent_mod_mmio", modulo, []
    return "equivalent", modulo, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idf", default=os.path.join(HOME, "esp/esp-idf"))
    ap.add_argument("--repo", default=str(pathlib.Path(__file__).resolve().parents[3]))
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent / "phy_map.json"))
    a = ap.parse_args()
    xobj = tool("xtensa-esp-elf/*/xtensa-esp-elf/bin/xtensa-esp32s3-elf-objdump")
    robj = tool("riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-objdump")
    ledger = json.loads((pathlib.Path(a.repo) / "ledger/esp32c3.json").read_text())["entries"]
    pinned = {}
    for line in (pathlib.Path(a.repo) / "sdk/c3-radio-archives.sha256").read_text().splitlines():
        if line.strip():
            h, p = line.split()
            pinned[p] = h
    rom = {k: rom_names(a.idf, v) for k, v in ROM_LD.items()}
    result = dict(method=__doc__.strip().split("\n\n")[1], archives={})
    import hashlib
    for arch, (s3p, c3p) in ARCHIVES.items():
        s3path, c3path = os.path.join(a.idf, s3p), os.path.join(a.idf, c3p)
        c3sha = hashlib.sha256(pathlib.Path(c3path).read_bytes()).hexdigest()
        if pinned.get(c3p) not in (None, c3sha):
            sys.exit(f"{c3p} does not match the pinned sha256")
        s3e, c3e = read_ar(s3path), read_ar(c3path)
        s3f = functions(s3e, disassemble(xobj, s3path), "xtensa")
        c3names = {y["name"] for e in c3e for y in e.syms if y["type"] == 2}
        c3f = functions(c3e, disassemble(robj, c3path), "riscv", frozenset(c3names))
        recon = {k.split("@")[0]: e.get("source") for k, e in ledger.items() if os.path.basename(e.get("archive") or "") == arch}
        syms, counts, modc = {}, collections.Counter(), collections.Counter()
        # pair S3-only and C3-only names that differ only by ROM/RAM patch prefix
        only3 = collections.defaultdict(list)
        for n in set(s3f) - set(c3f):
            only3[logical(n)].append(n)
        onlyc = collections.defaultdict(list)
        for n in set(c3f) - set(s3f):
            onlyc[logical(n)].append(n)
        renamed = {only3[k][0]: onlyc[k][0] for k in sorted(only3) if len(only3[k]) == 1 and len(onlyc.get(k, ())) == 1}
        # second pass: version-suffix twins (X_new / X1 / X) among what is still unpaired
        def ver(n):
            return re.sub(r"(?:_new|1)$", "", logical(n))
        left3 = collections.defaultdict(list)
        for n in set(s3f) - set(c3f) - set(renamed):
            left3[ver(n)].append(n)
        leftc = collections.defaultdict(list)
        for n in set(c3f) - set(s3f) - set(renamed.values()):
            leftc[ver(n)].append(n)
        versioned = {left3[k][0]: leftc[k][0] for k in sorted(left3) if len(left3[k]) == 1 and len(leftc.get(k, ())) == 1}
        ALIAS.clear()
        ALIAS.update({c: s_ for s_, c in [*renamed.items(), *versioned.items()]})
        for s3n, c3n in [*renamed.items(), *versioned.items()]:
            c3f[s3n] = c3f.pop(c3n)
            c3f[s3n].c3_name = c3n
        for name in sorted(set(s3f) | set(c3f)):
            a3, c3 = s3f.get(name), c3f.get(name)
            base = name.split("@")[0]
            c3base = getattr(c3, "c3_name", base) if c3 else base
            ent = dict(c3_source=recon.get(c3base) or recon.get(base))
            if c3 and getattr(c3, "c3_name", None):
                ent["c3_name"] = c3.c3_name
            if a3 and c3:
                cls, mod, d = compare(a3, c3)
                ent.update(cls=cls, modulo=mod, differences=d)
                for m in mod:
                    modc[f"{cls}+{m['kind']}"] += 1
            elif a3:
                cls = "s3_only"
                ent.update(cls=cls, in_c3_rom=base in rom["c3"])
            else:
                cls = "c3_only"
                ent.update(cls=cls, in_s3_rom=base in rom["s3"],
                           s3_rom_file=rom["s3"].get(base, (None, None))[1])
            if a3:
                ent["s3"] = dict(member=a3.member, section=a3.section, **a3.summary())
            if c3:
                ent["c3"] = dict(member=c3.member, section=c3.section, **c3.summary())
            counts[cls] += 1
            syms[name] = ent
        # discrimination control: pair each equivalent S3 body with a different C3 body
        # (the next equivalent name); count how many the method still calls equivalent
        eq = [n for n, e in syms.items() if e["cls"].startswith("equivalent")]
        res = [(eq[i], eq[(i + 1) % len(eq)], compare(s3f[eq[i]], c3f[eq[(i + 1) % len(eq)]])[0])
               for i in range(len(eq))] if len(eq) > 1 else []
        control = dict(pairs=len(res),
                       still_equivalent=sum(r[2] == "equivalent" for r in res),
                       still_equivalent_mod_mmio=sum(r[2] == "equivalent_mod_mmio" for r in res),
                       examples=[r for r in res if r[2].startswith("equivalent")][:12])
        diff_kinds = collections.Counter(d["kind"] for e in syms.values() if e["cls"].startswith("differs") for d in e["differences"])
        result["archives"][arch] = dict(
            s3=dict(path=s3p, sha256=hashlib.sha256(pathlib.Path(s3path).read_bytes()).hexdigest(), functions=len(s3f)),
            c3=dict(path=c3p, sha256=c3sha, functions=len(c3f)),
            counts=dict(counts), modulo_counts=dict(modc), differs_by_kind=dict(diff_kinds),
            renamed_pairs=renamed, version_pairs=versioned, shuffled_control=control, symbols=syms)
        print(arch, dict(counts), dict(modc), dict(diff_kinds), f"renamed={len(renamed)} versioned={len(versioned)}", "control", control["still_equivalent"], control["still_equivalent_mod_mmio"], "/", control["pairs"])
    pathlib.Path(a.out).write_text(json.dumps(result, indent=1, sort_keys=False) + "\n")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
