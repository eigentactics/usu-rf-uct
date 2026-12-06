#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Link function-pointer-table stub labels to the retail routine in that slot (calleeargs).

calleeargs compares, at every recorded call, the registers the callee provably reads, looked up
by the record's LABEL in calleeargs_live.json. A case file that stores a stub in a table slot
(`case_families/wave25.py`: `net_funcs_tbl + 132` <- `net80211_hostap_input_cb`) records the
call under the stub's own name, which has no entry, so the call was never compared
(verifier-audit-02/arity). This tool finds, for each such label, the routine retail keeps in
that slot, and writes calleeargs_links.json; calleeargs.linked_table() adds the links to the
family's table.

Input: calleeargs_label_sites.json, every (family, body, label) whose label has no
calleeargs entry, with the retail return addresses it was reached from and the call counts
(from the arity sweep's retail trace, verifier-audit-02/arity/tracehook; `196592` is a tail
call). `--add-trace DIR...` merges a new trace into it.

Per call site, in the pinned retail object of the body (retail_arity.parse):
  1. The jump target is evaluated symbolically over the control-flow graph (a may-analysis
     with joins; two different values widen to unknown): a value is BASE + offset, BASE being
     `&sym`, `*(value)` (a load) or an entry argument. A call through a table is
     `jalr *(A)` for an address A such as `*(&net80211_funcs) + 132`.
     A direct call (R_RISCV_CALL) is not a table stub and is left alone.
  2. The slot A is resolved, in this order:
     - "store": some function of the pinned archives stores `&F` at A (same symbolic
       evaluation; ieee80211_api.o net80211_softap_funcs_init stores hostap_input at
       *(&net80211_funcs) + 0x84);
     - "data": A is `&T + k` or `*(&P) + k` with P statically initialised to `&T`, and
       an R_RISCV_32 relocation of T at k names F;
     - "idf": A is `*(&G + g) + k` where some pinned function stores its entry argument j
       at &G + g (esp_wifi_register_wpa_cb_internal: g_ic+436 <- a0), the IDF prototype
       of that function gives argument j a `struct S *` type, member k/4 of S (a table of
       function pointers) is named M, and the IDF sources assign `->M = F` / `.M = F`.
     Several different F for one slot (configurations, or a slot rewritten at run time) are
     kept only when they agree on reads; otherwise the slot is ambiguous.
  3. F's registers: calleeargs_live.json for a pinned body; for an IDF function, its body in
     the diagnostic image (--diag-elf, as calleeargs_live does for wifi_osi_funcs_t), cut to
     its declared parameters; committed with the image's SHA-256 so --check needs no image.
  4. A (family, label) whose sites all resolve to one F is linked for the family; one that
     resolves to different F in different bodies is linked per body; one with sites that
     disagree inside a body (one stub stored in several slots) is listed as shared, not linked.

    source ~/esp/esp-idf/export.sh
    python3 -B oracle/rv32/table_links.py [--check] [--diag-elf ELF]
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE.parents[1] / "tools"), str(HERE)]  # analysis/ in the development layout
import retail_arity as ra  # noqa: E402

IDF = Path.home() / "esp/esp-idf"
SITES = HERE / "calleeargs_label_sites.json"
OUT = HERE / "calleeargs_links.json"
LIVE = HERE / "calleeargs_live.json"
TAIL_RA = "196592"
Q = "?"
IDF_C = ("components/esp_wifi/src/*.c", "components/esp_wifi/esp32c3/*.c", "components/esp_phy/src/*.c",
         "components/esp_coex/src/*.c", "components/esp_coex/esp32c3/*.c",
         "components/wpa_supplicant/esp_supplicant/src/**/*.c", "components/wpa_supplicant/src/**/*.c",
         "components/bt/controller/esp32c3/*.c")
IDF_H = ("components/esp_wifi/include/**/*.h", "components/wpa_supplicant/esp_supplicant/src/*.h",
         "components/wpa_supplicant/esp_supplicant/include/**/*.h", "components/esp_coex/include/**/*.h",
         "components/esp_phy/include/**/*.h")
LOADS = {"lw", "lh", "lhu", "lb", "lbu"}
# Tables calleeargs already knows by slot (calleeargs_live.py, btdm_live_args.py): a stub stored
# in one of them is linked to the slot's own entry.
SLOT_TABLES = {
    "g_osi_funcs_p": ("osi_slot_", "wifi_osi_funcs_t; calleeargs_live osi provenance"),
    "g_phyFuns": ("phyfun_slot_", "calleeargs_live phyfun provenance"),
    "r_ip_funcs_p": ("ip_slot_", "calleeargs_btdm"),
    "r_modules_funcs_p": ("mod_slot_", "calleeargs_btdm"),
    "r_plf_funcs_p": ("plf_slot_", "calleeargs_btdm"),
    "r_hli_funcs_p": ("hli_slot_", "calleeargs_btdm"),
    "bt_rf_coex_hooks_p": ("coex_slot_", "calleeargs_btdm"),
}
STORES = {"sw"}


def _sym(text):
    """'g_ic+0x1b4' -> ('g_ic', 0x1b4)."""
    m = re.match(r"^([^+\-]+)(?:([+\-])0x([0-9a-f]+))?$", text)
    if not m:
        return text, 0
    return m[1], (int(m[3], 16) * (-1 if m[2] == "-" else 1)) if m[3] else 0


# --- per object: code, data relocations, symbols ----------------------------------------------

def load_archive(archive):
    """[Function], {(member, section): {offset: (symbol, addend)}}, {member: {symbol: (section, value, type)}}."""
    funcs, relocs, syms = [], {}, {}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["riscv32-esp-elf-ar", "x", str(archive)], cwd=d, check=True)
        for obj in sorted(Path(d).glob("*.o")):
            m = obj.name
            dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
            rel = subprocess.run(["riscv32-esp-elf-objdump", "-r", str(obj)], capture_output=True, text=True, check=True).stdout
            sym = subprocess.run(["riscv32-esp-elf-readelf", "-sW", "-SW", str(obj)], capture_output=True, text=True, check=True).stdout
            fs = ra.parse(dis, m)
            labels = {lb for f in fs for lb in f.labels}
            tables = ra.jump_tables(rel, sym)
            for f in fs:
                f.text_labels, f.jump_tables = labels, tables
            funcs += fs
            sec = None
            for line in rel.splitlines():
                h = re.match(r"^RELOCATION RECORDS FOR \[(\S+)\]:", line)
                if h:
                    sec = h[1]
                    continue
                r = re.match(r"^([0-9a-f]+)\s+R_RISCV_32\s+(\S+)", line)
                if r and sec and not sec.startswith((".text", ".iram", ".wifi", ".debug", ".rela")):
                    relocs.setdefault((m, sec), {})[int(r[1], 16)] = _sym(r[2])
            secs, table = {}, {}
            for line in sym.splitlines():
                s = re.match(r"^\s*\[\s*(\d+)\]\s+(\S+)", line)
                if s:
                    secs[s[1]] = s[2]
                    continue
                s = re.match(r"^\s*\d+:\s+([0-9a-f]+)\s+\d+\s+(\w+)\s+(\w+)\s+\w+\s+(\d+)\s+(\S+)$", line)
                if s:
                    table[s[5]] = (secs.get(s[4], ""), int(s[1], 16), s[2], s[3])
            for name, sname in secs.items():
                table.setdefault(sname, (sname, 0, "SECTION", "LOCAL"))
            syms[m] = table
    return funcs, relocs, syms


# --- symbolic evaluation ------------------------------------------------------------------------

def _q(v):
    return v is None or v == Q


def evaluate(fn, local=frozenset()):
    """(sites, stores): sites = [(kind, index, next offset, target value)] for icall/itail,
    stores = [(address value, stored value)] for every `sw`. A value is (BASE, offset) with BASE
    ('sym', S) | ('load', value) | ('arg', k) | ('sp',), or Q."""
    init = {f"a{k}": frozenset({(("arg", k), 0)}) for k in range(8)}
    init["sp"] = frozenset({(("sp",), 0)})
    sites, stores = [], []

    def get(st, r):
        v = st.get(r)
        if not v or len(v) != 1:
            return Q
        return next(iter(v))

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        rel = {}
        for t, s in ins.relocs:
            name, add = _sym(s)
            rel[t] = (f"{fn.member}:{name}" if name in local else name, add)
        if record and kind in ("icall", "itail") and uses:
            sites.append((kind, i, fn.insns[i + 1].off if kind == "icall" and i + 1 < len(fn.insns) else None,
                          get(st, uses[0])))
        if record and ins.op in STORES and len(ins.ops) == 2:
            b = ra.base_of(ins.ops)
            m = ra.MEM.match(ins.ops[1])
            off = int(m[1] or "0", 0) if m else 0
            bv = get(st, b)
            if "LO12_S" in rel and not _q(bv) and bv[0][0] == "hi":
                addr = (("sym", bv[0][1]), bv[1] + rel["LO12_S"][1])
            elif not _q(bv) and bv[0][0] != "hi" and "LO12_S" not in rel:
                addr = (bv[0], bv[1] + off)
            else:
                addr = Q
            stores.append((addr, get(st, ins.ops[0])))
        out = dict(st)
        if kind in ("call", "icall"):
            for r in ra.CLOBBER:
                out.pop(r, None)
        if rd:
            out[rd] = frozenset({_value(ins, rel, st, get)})
        return out

    ra._flow(fn, init, lambda st, i, info, rec: step(_widen(st), i, info, rec), fn.text_labels)
    return sites, stores


def _widen(st):
    return {r: (v if len(v) <= 1 else frozenset({Q})) for r, v in st.items()}


def _value(ins, rel, st, get):
    op, ops = ins.op, ins.ops
    if op == "lui":
        if "HI20" in rel:
            return (("hi", *rel["HI20"]), 0)
        try:  # a constant upper part: `lui a4,0x1; add a5,a5,a4; lw a5,-1820(a5)` reaches +2276
            return (("const",), (int(ops[1], 0) << 12) & 0xffffffff)
        except (IndexError, ValueError):
            return Q
    if op == "li" and len(ops) == 2 and not rel:
        try:
            return (("const",), int(ops[1], 0))
        except ValueError:
            return Q
    if op == "add" and len(ops) == 3:
        x, y = get(st, ops[1]), get(st, ops[2])
        if _q(x) or _q(y):
            return Q
        if x[0][0] == "const" and y[0][0] not in ("const", "hi"):
            x, y = y, x
        if y[0][0] == "const" and x[0][0] not in ("const", "hi"):
            off = x[1] + y[1]
            return (x[0], off - (1 << 32) if off >= 1 << 31 else off)
        return Q
    if op in ("addi", "mv") and len(ops) >= 2:
        src = get(st, ops[1])
        imm = int(ops[2], 0) if op == "addi" and len(ops) > 2 else 0
        if "LO12_I" in rel:
            if not _q(src) and src[0][0] == "hi":
                # %hi(sym+k) and %lo(sym+k) carry the same addend k: count it once
                return (("sym", src[0][1]), rel["LO12_I"][1])
            return Q
        if _q(src) or src[0][0] == "hi":
            return Q
        if src[0][0] == "const":
            return (src[0], (src[1] + imm) & 0xffffffff)
        return (src[0], src[1] + imm)
    if op in LOADS and op == "lw" and len(ops) == 2:
        m = ra.MEM.match(ops[1])
        b = get(st, m[2]) if m else Q
        off = int(m[1] or "0", 0) if m else 0
        if "LO12_I" in rel:
            if not _q(b) and b[0][0] == "hi":
                return (("load", (("sym", b[0][1]), rel["LO12_I"][1])), 0)
            return Q
        if _q(b) or b[0][0] in ("hi", "const"):
            return Q
        return (("load", (b[0], b[1] + off)), 0)
    return Q


def slot_of(target):
    """The table slot a call target was loaded from, or None."""
    if _q(target) or target[0][0] != "load" or target[1] != 0:
        return None
    return target[0][1]


def fmt(v):
    if _q(v):
        return "?"
    base, off = v
    k = base[0]
    s = {"sym": lambda: "&" + base[1], "load": lambda: "*(" + fmt(base[1]) + ")", "const": lambda: "#",
         "arg": lambda: f"a{base[1]}", "sp": lambda: "sp", "hi": lambda: "%hi(" + base[1] + ")"}[k]()
    return s + (f"+{off:#x}" if off else "")


# --- IDF tables --------------------------------------------------------------------------------

def _strip(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


class Idf:
    def __init__(self):
        self.c = {p: _strip(p.read_text(errors="replace")) for pat in IDF_C for p in IDF.glob(pat) if p.is_file()}
        self.h = {p: _strip(p.read_text(errors="replace")) for pat in IDF_H for p in IDF.glob(pat) if p.is_file()}

    def param_struct(self, fn, k):
        """The struct NAME that argument K of IDF-declared FN points to, with the declaring file."""
        for p, text in {**self.h, **self.c}.items():
            m = re.search(r"\b" + re.escape(fn) + r"\s*\(([^;{)]*)\)\s*[;{]", text)
            if not m:
                continue
            params = [x.strip() for x in m[1].split(",")]
            if k < len(params):
                s = re.match(r"^(?:const\s+)?struct\s+(\w+)\s*\*", params[k]) or \
                    re.match(r"^(?:const\s+)?(\w+_t)\s*\*", params[k])
                if s:
                    return s[1], f"{p.relative_to(IDF)}"
        return None

    def struct_member(self, name, offset):
        """Member at OFFSET of a struct of one-word members (function pointers), or None."""
        for p, text in self.h.items():
            m = re.search(r"\bstruct\s+" + re.escape(name) + r"\s*\{(.*?)\}\s*;", text, re.S) or \
                re.search(r"\btypedef\s+struct\s*\w*\s*\{([^{}]*?)\}\s*" + re.escape(name) + r"\s*;", text, re.S)
            if not m:
                continue
            members = [x.strip() for x in m[1].split(";") if x.strip()]
            if any(re.search(r"^#", x, re.M) for x in members):
                return None  # conditional members: the layout is not certain
            k = offset // 4
            if offset % 4 or k >= len(members):
                return None
            for x in members[:k + 1]:
                # one word each: function pointers, pointers, or 32-bit scalars
                if not (re.search(r"\(\s*\*\s*\w+\s*\)\s*\(", x) or "*" in x or
                        re.match(r"^(?:const\s+)?(?:u?int32_t|int|unsigned|size_t|uint32_t)\s+\w+$", " ".join(x.split()))) \
                        or "[" in x:
                    return None
            if not re.search(r"\(\s*\*\s*\w+\s*\)\s*\(", members[k]):
                # a typedef'd function-pointer member: `esp_aes_wrap_t aes_wrap`
                tm = re.match(r"^(?:const\s+)?(\w+)\s+(\w+)$", " ".join(members[k].split()))
                if not tm:
                    return None
                proto = self.fn_typedef(tm[1])
                return (tm[2], proto, f"{p.relative_to(IDF)}") if proto is not None else None
            fm = re.search(r"\(\s*\*\s*(\w+)\s*\)\s*\((.*)\)\s*$", " ".join(members[k].split()))
            return (fm[1], fm[2], f"{p.relative_to(IDF)}") if fm else None
        return None

    def fn_typedef(self, name):
        """The parameter list of `typedef R (*NAME)(params);`, or None."""
        for text in self.h.values():
            m = re.search(r"\btypedef\s+[^;{}]*?\(\s*\*\s*" + re.escape(name) + r"\s*\)\s*\(([^;]*)\)\s*;", text)
            if m:
                return " ".join(m[1].split())
        return None

    def assigned(self, member):
        """{F: 'file'} for `->member = F;` / `.member = F` in the IDF sources."""
        out = {}
        pat = re.compile(r"(?:->|\.)\s*" + re.escape(member) + r"\s*=\s*(?:\([^()]*\)\s*)?&?\s*([A-Za-z_]\w*)\s*[;,}]")
        for p, text in self.c.items():
            for m in pat.finditer(text):
                if m[1] not in ("NULL", "0"):
                    out.setdefault(m[1], str(p.relative_to(IDF)))
        return out


def declared_regs(params):
    params = [x.strip() for x in params.split(",") if x.strip() not in ("", "void")]
    if any("..." in x for x in params):
        return None
    n = 0
    for x in params:
        if re.search(r"\b(u?int64_t|long\s+long|double)\b", x) and "*" not in x:
            n += n & 1
            n += 2
        else:
            n += 1
    return min(n, 8)


# --- resolution --------------------------------------------------------------------------------

class World:
    def __init__(self, archives):
        self.funcs, self.relocs, self.syms = [], {}, {}
        for a in archives:
            f, r, s = load_archive(a)
            self.funcs += f
            self.relocs.update(r)
            for m, t in s.items():
                self.syms.setdefault(m, {}).update(t)
        self.by_name = collections.defaultdict(list)
        for f in self.funcs:
            self.by_name[f.name].append(f)
            self.by_name[re.sub(r"(\.(constprop|isra|part|cold)\.\d+)+$", "", f.name)].append(f)
        self.func_names = set(self.by_name)
        import flash_iram_equiv
        self.shim = flash_iram_equiv.shim_slots()  # {(table pointer, byte offset): function}
        self._eval = {}
        self.defs = {}  # global symbol -> (member, section, value)
        for m, t in self.syms.items():
            for name, (sec, val, typ, bind) in t.items():
                if bind in ("GLOBAL", "WEAK") and sec and typ in ("OBJECT", "NOTYPE"):
                    self.defs.setdefault(name, (m, sec, val))
        self.stored, self.param_stores = collections.defaultdict(set), collections.defaultdict(set)
        for f in self.funcs:
            _sites, stores = self.eval(f)
            for addr, val in stores:
                if _q(addr) or _q(val):
                    continue
                if val[0][0] == "sym" and val[1] == 0 and val[0][1] in self.func_names:
                    self.stored[addr].add((val[0][1], f"store: {f.member} {f.name}"))
                elif val[0][0] == "arg" and val[1] == 0:
                    self.param_stores[addr].add((f.name, val[0][1], f.member))

    def eval(self, f):
        key = (f.member, f.name, f.section)
        if key not in self._eval:
            local = frozenset(n for n, (_s, _v, _t, b) in self.syms.get(f.member, {}).items() if b == "LOCAL")
            self._eval[key] = evaluate(f, local)
        return self._eval[key]

    def _locate(self, sym, member=None):
        """(member, section, value) of a data symbol: local to MEMBER first, then global.
        A member-local name arrives qualified as 'member.o:name'."""
        if ":" in sym:
            member, sym = sym.split(":", 1)
        if member and sym in self.syms.get(member, {}):
            sec, val, typ, bind = self.syms[member][sym]
            if sec:
                return member, sec, val
        return self.defs.get(sym)

    def data_word(self, sym, add, member=None):
        loc = self._locate(sym, member)
        if not loc:
            return None
        m, sec, val = loc
        r = self.relocs.get((m, sec), {}).get(val + add)
        return (r, m) if r else None

    def resolve(self, slot, member, idf):
        """{F: source} for the table slot."""
        out = {}
        base, off = slot
        if base[0] == "load" and not _q(base[1]) and base[1][0][0] == "sym" and base[1][1] == 0 \
                and base[1][0][1] in SLOT_TABLES:
            ptr = base[1][0][1]
            prefix, why = SLOT_TABLES[ptr]
            if (ptr, off) in self.shim:
                F = self.shim[(ptr, off)]
                return {F: f"shim: targets/esp32c3/baseline/main/btdm_flash_rom_tables.c {ptr}[{off // 4}] = {F} "
                           f"(flash_iram_equiv.shim_slots; slot label {prefix}{off})"}
            return {f"{prefix}{off}": f"slot table: *(&{ptr})+{off:#x} is {prefix}{off} ({why})"}
        for F, src in self.stored.get(slot, ()):
            out.setdefault(F, src)
        base, off = slot
        if base[0] == "sym":
            got = self.data_word(base[1], off, member)
            if got and got[0][0] in self.func_names:
                out.setdefault(got[0][0], f"data: {got[1]} &{base[1]}+{off:#x}")
        if base[0] == "load":
            inner = base[1]
            if not _q(inner) and inner[0][0] == "sym":
                ptr = self.data_word(inner[0][1], inner[1], member)
                if ptr:
                    (T, add), m2 = ptr
                    got = self.data_word(T, add + off, m2)
                    if got and got[0][0] in self.func_names:
                        out.setdefault(got[0][0], f"data: {got[1]} *(&{inner[0][1]})={T}+{add:#x}, slot +{off:#x}")
            for fname, k, m in sorted(self.param_stores.get(inner, ())):
                ps = idf.param_struct(fname, k)
                if not ps:
                    continue
                mem = idf.struct_member(ps[0], off)
                if not mem:
                    continue
                for F, where in sorted(idf.assigned(mem[0]).items()):
                    out.setdefault(F, f"idf: {m} {fname} stores a{k} at {fmt(inner)}; {ps[1]} struct {ps[0]} "
                                      f"+{off:#x} .{mem[0]}({mem[1]}) [{mem[2]}]; {where} assigns {F}")
        return out


def idf_decl(idf, name):
    for p, text in {**idf.h, **idf.c}.items():
        m = re.search(r"\b" + re.escape(name) + r"\s*\(([^;{)]*)\)\s*[;{]", text)
        if m:
            return declared_regs(m[1])
    return None


def image_reads(elf, names):
    """{name: sorted reads} of IDF functions in a linked image (calleeargs_live's analysis)."""
    import calleeargs_live as cl
    text = subprocess.run(["riscv32-esp-elf-objdump", "-d", str(elf)], capture_output=True, text=True, check=True).stdout
    funcs = cl._parsed(ra, text, "image")
    want = [f for f in funcs if f.name in names]
    reads = cl._reads(ra, want)
    return {k: sorted(v) for k, v in reads.items() if v is not None}


def c_definitions():
    """{name: registers up to the last used parameter} of the reconstruction's C definitions
    (extern_arity_audit), for a shim routine with no pinned body: a declared upper bound, the
    one kind calleeargs_live also takes for wifi_osi_funcs_t members with no routine."""
    import extern_arity_audit as eaa
    out = {}
    for d in sorted((ROOT / "targets/esp32c3/baseline/main").glob("*_helpers")):
        for path in sorted(d.glob("*.c")):
            for name, n, is_def, params, body in eaa.prototypes(path):
                if is_def and name == path.stem and n is not None:
                    got = eaa.definition(params, body)
                    if got:
                        names = [x for x in eaa.param_names(params) if x]
                        if names and all(re.match(r"^a[0-7]$", x) for x in names):
                            continue  # a register pass-through placeholder, not a declaration
                        # count up to the last used parameter, never past the declared count
                        # (a `(void)` list parses as one "parameter" named void)
                        out.setdefault(name, min(n, max((k + 1 for k, u in enumerate(got[1]) if u), default=0)))
    return out


def generate(diag_elf=None, previous=None):
    import catalog
    sites = json.loads(SITES.read_text())
    live = json.loads(LIVE.read_text())
    btdm = json.loads((HERE / "calleeargs_btdm.json").read_text())
    archives = [IDF / rel for rel, _sha in catalog.PINNED_ARCHIVES.values() if (IDF / rel).exists()]
    world, idf = World(archives), Idf()
    per = collections.defaultdict(dict)  # (family, label) -> {body: {"callees": {F: src}, "sites": [...]}}
    unresolved = []
    for fam, bodies in sorted(sites.items()):
        for body, labels in sorted(bodies.items()):
            t = catalog.TARGETS.get(body)
            fns = [f for f in world.by_name.get(body, []) if t and f.member == t[0]] or world.by_name.get(body, [])
            if not fns:
                continue
            fn = fns[0]
            fsites, _ = world.eval(fn)
            for label, ras in sorted(labels.items()):
                found, notes = {}, []
                for r in ras:
                    m = re.fullmatch(r"(.+?)(?:\+(\d+))?", r)
                    if r == TAIL_RA:
                        cand = [s for s in fsites if s[0] == "itail"]
                    elif m[1] in (body, fn.name, re.sub(r"(\.(constprop|isra|part)\.\d+)+$", "", fn.name)):
                        cand = [s for s in fsites if s[2] == int(m[2] or 0)]
                    else:
                        cand = []
                    slots = {slot_of(s[3]) for s in cand}
                    if not cand:
                        notes.append(f"{r}: not an indirect call")
                        continue
                    if None in slots or len(slots) != 1:
                        notes.append(f"{r}: target " + ",".join(sorted(fmt(s[3]) for s in cand)))
                        continue
                    slot = slots.pop()
                    res = world.resolve(slot, fn.member, idf)
                    if set(res) == {label} or (len(res) == 1 and next(iter(res.values())).startswith("slot table")
                                               and next(iter(res)) == label):
                        notes.append(f"{r}: the label is the slot's own name")
                        continue
                    if not res:
                        notes.append(f"{r}: slot {fmt(slot)} unresolved")
                        continue
                    found[r] = dict(slot=fmt(slot), callees=dict(sorted(res.items())))
                if found and not notes:
                    per[(fam, label)][body] = found
                else:
                    unresolved.append(dict(family=fam, body=body, label=label, resolved=found, notes=notes))
    # registers per callee
    idf_names = set()
    for v in per.values():
        for found in v.values():
            for s in found.values():
                idf_names |= {F for F in s["callees"] if F not in live and F not in world.func_names}
    snapshot = (previous or {}).get("idf_image", {})
    if diag_elf:
        snapshot = {"elf": str(diag_elf), "elf_sha256": hashlib.sha256(Path(diag_elf).read_bytes()).hexdigest(),
                    "reads": image_reads(diag_elf, idf_names)}
    reads_of = {}
    shim_names = set(world.shim.values())
    prefix = {p: SLOT_TABLES[p][0] for p in SLOT_TABLES}
    shim_slot = {F: f"{prefix[p]}{o}" for (p, o), F in world.shim.items()}
    cdefs = c_definitions()

    prov = {}

    def reads(F):
        """F's registers: provably read (calleeargs_live / calleeargs_btdm, or the IDF routine
        in the image cut to its declaration), else declared (a C definition's used parameters,
        an IDF declaration when the image has no such routine). prov[F] says which."""
        if F in reads_of:
            return reads_of[F]
        r, how = None, None
        if re.match(r"^(osi|phyfun)_slot_\d+$", F):
            r, how = live.get(F), "calleeargs_live slot"
        elif re.match(r"^(ip|mod|plf|hli|coex)_slot_\d+$", F):
            r, how = btdm.get(F), "calleeargs_btdm slot"
        elif F in world.func_names or F in shim_names:
            r, how = live.get(F), "calleeargs_live (retail reads)"
            if r is None and F in shim_slot:
                r, how = btdm.get(shim_slot[F]), f"calleeargs_btdm {shim_slot[F]}"
            if r is None and F in cdefs:
                r, how = list(range(cdefs[F])), "declared: C definition's used parameters"
            if r is None and F in world.func_names:
                r, how = [], "calleeargs_live (no register read)"
        else:
            r = snapshot.get("reads", {}).get(F)
            n = idf_decl(idf, F)
            how = "IDF routine in the diagnostic image"
            if r is not None and n is not None:
                r = [k for k in r if k < n]
            elif r is None and n is not None:
                r, how = list(range(n)), "declared: IDF prototype (no such routine in the image)"
        reads_of[F], prov[F] = r, how
        return r

    families, bodies, shared = {}, {}, []
    for (fam, label), per_body in sorted(per.items()):
        body_callee = {}
        for body, found in per_body.items():
            sets = {tuple(sorted(s["callees"])) for s in found.values()}
            regsets = {tuple(sorted(set.intersection(*(set(reads(F) or ()) for F in s["callees"]))))
                       if all(reads(F) is not None for F in s["callees"]) else None for s in found.values()}
            if regsets == {None} and all(re.match(r"^\w+_slot_\d+$", F) for s in found.values() for F in s["callees"]):
                unresolved.append(dict(family=fam, body=body, label=label, resolved=found,
                                       notes=["the slot has no calleeargs entry"]))
                continue
            if None in regsets:
                unresolved.append(dict(family=fam, body=body, label=label, resolved=found,
                                       notes=["a callee's registers are unknown (not a pinned body, not in the image)"]))
                continue
            if len(regsets) != 1:
                shared.append(dict(family=fam, body=body, label=label, sites={r: s for r, s in found.items()},
                                   why="call sites of one stub reach slots whose callees read different registers"))
                continue
            s0 = next(iter(found.values()))
            body_callee[body] = dict(callees=sorted(set().union(*sets)), reads=list(next(iter(regsets))),
                                     reads_from=sorted({prov.get(F) or "?" for s in found.values() for F in s["callees"]}),
                                     slot=sorted({s["slot"] for s in found.values()}),
                                     source=sorted({src for s in found.values() for src in s["callees"].values()}),
                                     sites=sorted(found))
        if not body_callee:
            continue
        kinds = {json.dumps([v["callees"], v["reads"]]) for v in body_callee.values()}
        if len(kinds) == 1:
            v = next(iter(body_callee.values()))
            families.setdefault(fam, {})[label] = dict(v, bodies=sorted(body_callee))
            del families[fam][label]["sites"]
        else:
            for body, v in body_callee.items():
                bodies.setdefault(fam, {}).setdefault(body, {})[label] = v
    return dict(families=families, bodies=bodies, shared=shared, unresolved=unresolved, idf_image=snapshot)


def add_trace(trace_dirs):
    """Merge retail rows of arity-sweep trace directories into calleeargs_label_sites.json:
    every (family, body, label) whose label has no calleeargs entry, with the return addresses
    and call counts the trace saw. A body traced again replaces its earlier rows."""
    import glob
    import catalog
    live = json.loads(LIVE.read_text())
    btdm = json.loads((HERE / "calleeargs_btdm.json").read_text())
    sites = json.loads(SITES.read_text()) if SITES.exists() else {}
    fresh = {}
    for d in trace_dirs:
        for f in sorted(glob.glob(str(Path(d) / "*.json"))):
            data = json.loads(Path(f).read_text())
            t = catalog.TARGETS.get(data["body"])
            if not t:
                continue
            for path, label, r, _where, v in data["rows"]:
                if path != "retail.elf" or label == "mmio_w" or label in live or label in btdm:
                    continue
                c = fresh.setdefault((t[3], data["body"]), {}).setdefault(label, {})
                c[r] = c.get(r, 0) + v["n"]
    for (fam, body), labels in fresh.items():
        sites.setdefault(fam, {})[body] = {k: dict(sorted(v.items())) for k, v in sorted(labels.items())}
    SITES.write_text(json.dumps(sites, indent=0, sort_keys=True) + "\n")
    return len(fresh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--diag-elf", type=Path)
    ap.add_argument("--add-trace", nargs="+", type=Path,
                    help="merge these trace directories into calleeargs_label_sites.json first")
    args = ap.parse_args()
    if args.add_trace:
        print(f"sites: {add_trace(args.add_trace)} bodies merged")
    previous = json.loads(OUT.read_text()) if OUT.exists() else None
    data = generate(args.diag_elf, previous)
    text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    if args.check:
        if previous is None or json.loads(text) != previous:
            print("calleeargs_links.json is stale: rerun table_links.py")
            return 1
        return 0
    OUT.write_text(text)
    n = sum(len(v) for v in data["families"].values()) + sum(len(l) for b in data["bodies"].values() for l in b.values())
    print(f"linked {n} labels ({len(data['families'])} families), {len(data['shared'])} shared, "
          f"{len(data['unresolved'])} unresolved (body, label)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
