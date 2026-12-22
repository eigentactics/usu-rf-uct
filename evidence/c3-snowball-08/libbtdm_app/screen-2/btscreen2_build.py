# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Join step of btscreen2.py (see its docstring): caller-argument sites and global writer sets."""
import bisect, collections, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "slots"))
sys.path.insert(0, HERE)
import btslots as B  # noqa: E402

ROM_REVS = ("rev0", "rev3", "rev101")
DEFAULT_REVS = ("rev3", "rev101")
ROTAB = {".rodata.r_plf_funcs_ro": "plf", ".rodata.r_modules_funcs_ro": "modules", ".rodata.r_ip_funcs_ro": "ip"}
# ESP-IDF source trees whose identifiers make a body "named in ESP-IDF" (callable with arguments the
# census does not see). Tokenized from .c/.h/.S only: the ROM linker scripts name every bound function.
IDF_DIRS = ("components",)
# Premise A-BTIFINIT (README): the ROM image bytes are the initial contents of these regions.
INIT_SECTIONS = (".data.interface.bluetooth", ".bss.interface.bluetooth", ".data_btdm", ".bss_btdm")
IMAGE = ((0x3ff00000, 0x40060000), (0x3c000000, 0x3c800000), (0x42000000, 0x42800000), (0x40380000, 0x403e0000))
BTDM = "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"


def is_addr(v):
    return B.DRAM[0] <= v < B.DRAM[1] or any(lo <= v < hi for lo, hi in IMAGE)


def arg_value(tags):
    """One argument register's may-tags -> sorted constants (with "addr"), or None (not constant)."""
    out = set()
    for t in tags:
        k, _, v = t.partition(":")
        if k == "C":
            c = int(v, 16)
            out.add("addr" if is_addr(c) else c)
        elif k in ("SP", "F", "FO"):
            out.add("addr")
        else:
            return None
    return sorted(out, key=lambda x: (isinstance(x, str), x)) or None


def idf_identifiers(idf):
    words = set()
    tok = re.compile(rb"[A-Za-z_][A-Za-z0-9_]*")
    for d in IDF_DIRS:
        for root, _, files in os.walk(os.path.join(idf, d)):
            for f in files:
                if f.endswith((".c", ".h", ".cpp", ".S")):
                    p = os.path.join(root, f)
                    try:
                        if os.path.getsize(p) > 4_000_000:
                            continue
                        words.update(tok.findall(open(p, "rb").read()))
                    except OSError:
                        pass
    return {w.decode() for w in words}


def ro_words(ar):
    """[member, section, offset, symbol, addend] for every R_RISCV_32 in the r_*_funcs_ro tables."""
    txt = subprocess.run([B.tool("readelf"), "-rW", ar], capture_output=True, text=True, check=True).stdout
    out, member, sec = [], None, None
    for line in txt.splitlines():
        m = re.match(r"^File: .*\((.*)\)$", line)
        if m:
            member = m.group(1)
            continue
        m = re.match(r"Relocation section '\.rela(\S+)'", line)
        if m:
            sec = m.group(1)
            continue
        f = line.split()
        if sec in ROTAB and len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and f[2] == "R_RISCV_32":
            add = int(f[6], 16) * (1 if f[5] == "+" else -1) if len(f) >= 7 and f[5] in "+-" else 0
            out.append([member, sec, int(f[0], 16), f[4], add])
    return out


def other_archive_refs(idf, names):
    """name -> {archive:relocation type} for every relocation naming a libbtdm_app.a body in the other pinned
    archives (libbtdm_app_flash.a, the RUN_IN_FLASH_ONLY alternative, excluded)."""
    pins = os.path.join(HERE, "..", "..", "..", "..", "tools", "c3-radio-archives.sha256")
    out = collections.defaultdict(set)
    for line in open(pins):
        if not line.strip() or "libbtdm_app" in line:
            continue
        ar = os.path.join(idf, line.split()[1])
        txt = subprocess.run([B.tool("readelf"), "-rW", ar], capture_output=True, text=True, check=True).stdout
        for l in txt.splitlines():
            f = l.split()
            if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and _strip(f[4]) in names:
                out[_strip(f[4])].add(f"{os.path.basename(ar)}:{f[2]}")
    return out


def _strip(sym):
    for p in (".text.", ".iram1."):
        if sym.startswith(p) and len(sym) > len(p):
            return sym[len(p):]
    return sym


def build(run_dir, full_dir):
    idf = os.environ["IDF_PATH"]
    roms = {r: json.load(open(os.path.join(run_dir, f"rom-{r}.json"))) for r in ROM_REVS}
    flash = json.load(open(os.path.join(run_dir, "flash.json")))
    flash["ro_words"] = ro_words(os.path.join(idf, BTDM))
    binds, _ = B.ld_bindings(idf)
    os.makedirs(full_dir, exist_ok=True)
    args = caller_args(roms, flash, binds, idf)
    json.dump(args, open(os.path.join(full_dir, "btdm_caller_args_full.json"), "w"), indent=0, sort_keys=True)
    gw = global_writers(roms, flash, binds)
    json.dump(gw, open(os.path.join(full_dir, "btdm_global_writers_full.json"), "w"), indent=0, sort_keys=True)
    print(json.dumps(dict(args=args["summary"], globals=gw["summary"]), indent=1))


# ------------------------------------------------------------------ screen (ii)

def _slot(tgt):
    t, _, s = tgt.partition("+")
    return (t, int(s)) if s.lstrip("-").isdigit() else None


def slots_and_hazards(roms, flash):
    funcs = flash["functions"]
    occ = collections.defaultdict(set)
    for member, sec, off, sym, add in flash["ro_words"]:
        if add == 0:
            occ[(ROTAB[sec], off)].add(_strip(sym))
    hazards = collections.defaultdict(list)
    for f, d in funcs.items():
        for k, t, s, vals, pc in d.get("slots", []):
            if k == "SLOT-WRITE":
                for v in vals:
                    p = v.split(":")
                    if p[0] in ("F", "FO") and (p[0] == "F" or p[2] == "0"):
                        occ[(t, s)].add(_strip(p[1]))
                    else:
                        hazards[(t, s)].append(f"flash slot write of a value other than a function ({f})")
            elif k == "SLOT-WRITE-INDEXED":
                hazards[(t, None)].append(f"flash indexed slot write ({f})")
    for r in DEFAULT_REVS:
        for f, d in roms[r]["functions"].items():
            for k, t, s, vals, pc in d.get("slots", []):
                if k == "SLOT-WRITE":
                    hazards[(t, s)].append(f"{r} ROM slot write ({f})")
                elif k == "SLOT-WRITE-INDEXED":
                    hazards[(t, None)].append(f"{r} ROM indexed slot write ({f})")
    for scan, fn in [("flash", funcs)] + [(r, roms[r]["functions"]) for r in DEFAULT_REVS]:
        for f, d in fn.items():
            called = set()
            for k, tgt, tail, a, pc in d["calls"]:
                if k == "CALL":
                    called.add(_slot(tgt))
                elif k == "CALL-INDEXED":
                    for t in tgt.split(","):
                        called.add((t, None))
            for k, t, s, vals, pc in d.get("slots", []):
                if k == "SLOT-READ" and (t, s) not in called:
                    hazards[(t, s)].append(f"{scan} slot read without a call ({f.split('|')[-1]})")
                elif k == "SLOT-READ-INDEXED" and (t, None) not in called:
                    hazards[(t, None)].append(f"{scan} indexed slot read without a call ({f.split('|')[-1]})")
    return occ, hazards


def caller_args(roms, flash, binds, idf):
    funcs = flash["functions"]
    bodies = {}
    for member, syms in flash["defined"].items():
        for n, (typ, _, _) in syms.items():
            if typ == "FUNC":
                bodies.setdefault(n, member)
    occ, hazards = slots_and_hazards(roms, flash)
    slots_of = collections.defaultdict(set)
    for (t, s), names in occ.items():
        for n in names:
            slots_of[n].add((t, s))
    installed = {n for names in occ.values() for n in names}
    refs = collections.defaultdict(list)
    for member, sec, typ, sym, add in flash["relocs"]:
        n = _strip(sym)
        if n in bodies:
            refs[n].append((member, sec, typ, add))
    idwords = idf_identifiers(idf)
    others = other_archive_refs(idf, set(bodies))
    # call index: ROM (per revision, by target address), flash (by callee name), slots (by table, slot)
    rom_jal = {r: collections.defaultdict(list) for r in ROM_REVS}
    rom_slot = {r: collections.defaultdict(list) for r in ROM_REVS}
    for r in ROM_REVS:
        for f, d in roms[r]["functions"].items():
            if f.startswith("__call_"):
                continue   # a trampoline passes its callers' registers on: its callers are the sites
            for c in d["calls"]:
                k, tgt = c[0], c[1]
                if k == "JAL":
                    rom_jal[r][tgt].append((f, c))
                elif k == "CALL":
                    rom_slot[r][_slot(tgt)].append((f, c))
                elif k == "CALL-INDEXED":
                    for t in tgt.split(","):
                        rom_slot[r][(t, None)].append((f, c))
    fl_direct, fl_slot = collections.defaultdict(list), collections.defaultdict(list)
    for f, d in funcs.items():
        for c in d["calls"]:
            k, tgt = c[0], c[1]
            if k == "DIRECT" and "+" not in tgt:
                fl_direct[_strip(tgt)].append((f.split("|", 1)[1], c))
            elif k == "DIRECT":
                fl_direct[_strip(tgt.split("+")[0]) + "+off"].append((f.split("|", 1)[1], c))
            elif k == "CALL":
                fl_slot[_slot(tgt)].append((f.split("|", 1)[1], c))
            elif k == "CALL-INDEXED":
                for t in tgt.split(","):
                    fl_slot[(t, None)].append((f.split("|", 1)[1], c))

    def site(f, c, via):
        a = c[3]
        return dict(a=[arg_value(a.get(f"a{i}", ["X"])) for i in range(8)], via=via, caller=f, pc=c[4])

    out, summary = {}, collections.Counter()
    for name, member in sorted(bodies.items()):
        un = []
        if name in idwords:
            un.append("named in ESP-IDF sources (.c/.h/.S)")
        for where in sorted(others.get(name, ())):
            un.append(f"referenced by another default archive ({where})")
        for m, sec, typ, add in refs.get(name, []):
            if typ in ("R_RISCV_CALL", "R_RISCV_CALL_PLT"):
                if add:
                    un.append(f"call relocation with an addend ({m}:{sec})")
                continue
            if typ == "R_RISCV_32" and sec in ROTAB:
                continue
            if typ in ("R_RISCV_HI20", "R_RISCV_LO12_I", "R_RISCV_LO12_S") and name in installed:
                continue
            un.append(f"address taken: {typ} in {m}:{sec}")
        sites, rev0 = [], []
        for r in ROM_REVS:
            fa = roms[r]["func_addr"]
            addrs = set()
            if name in binds and binds[name][0]:
                addrs.add(binds[name][0])
            for n2 in (name, "__call_" + name):
                if n2 in fa:
                    addrs.add(int(fa[n2], 16))
            for a in sorted(addrs):
                if r in DEFAULT_REVS and hex(a) in roms[r]["code_words"]:
                    un.append(f"{r}: its ROM address appears as a ROM word")
                if r in DEFAULT_REVS and hex(a) in roms[r]["formed"]:
                    un.append(f"{r}: its ROM address is formed in ROM code")
            found = [(f, c) for a in sorted(addrs) for f, c in rom_jal[r].get(hex(a), [])]
            for ts in sorted(slots_of[name], key=str):
                found += rom_slot[r].get(ts, []) + rom_slot[r].get((ts[0], None), [])
            for f, c in found:
                (sites if r in DEFAULT_REVS else rev0).append(site(f, c, f"{r}:{c[0]}"))
        found = list(fl_direct.get(name, []))
        if fl_direct.get(name + "+off"):
            un.append("flash call with an addend")
        for ts in sorted(slots_of[name], key=str):
            found += fl_slot.get(ts, []) + fl_slot.get((ts[0], None), [])
        for f, c in found:
            sites.append(site(f, c, f"flash:{c[0]}"))
        for t, s in sorted(slots_of[name], key=str):
            for h in hazards.get((t, s), []) + hazards.get((t, None), []):
                un.append(f"slot {t}+{s}: {h}")
        if not sites:
            un.append("no call site")
        un = sorted(set(un))
        open_site = any(all(x is None for x in s["a"]) for s in sites)
        summary["bodies"] += 1
        if un:
            summary["unconstrained"] += 1
        elif open_site:
            summary["open_site"] += 1
        else:
            summary["constrained"] += 1
        r3 = sorted({json.dumps(s["a"]) for s in sites if s["via"].startswith("rev3")})
        r0 = sorted({json.dumps(s["a"]) for s in rev0})
        out[name] = dict(member=member, sites=sites, unconstrained=un, rev0_sites=len(rev0), rev0_same=r0 == r3,
                         slots=sorted(f"{t}+{s}" for t, s in slots_of[name]))
    return dict(schema="bt-screen2-callers/1", bodies=out, summary=dict(summary))


# ------------------------------------------------------------------ screen (iii)

MARKER = re.compile(r"^_(bss|data|rodata|stack|heap|dram|iram)_|_(start|end)$")


class Objects:
    """ROM-bound DRAM objects: ld-bound names and ROM data symbols, each extending to the next start."""

    def __init__(self, rom, binds):
        names = collections.defaultdict(set)
        sizes = {}
        for n, (a, f) in binds.items():
            if B.DRAM[0] <= a < B.DRAM[1] and not MARKER.search(n):
                names[a].add(n)
        for a, size, n in rom["data_symbols"]:
            a = int(a, 16)
            if MARKER.search(n):
                continue
            names[a].add(n)
            if size:
                sizes[a] = max(sizes.get(a, 0), size)
        self.starts = sorted(names)
        self.names = names
        self.sizes = sizes
        self.secs = [(int(v[0], 16), v[1], k, v[3]) for k, v in rom["sections"].items()]

    def _end(self, i):
        base = self.starts[i]
        end = self.starts[i + 1] if i + 1 < len(self.starts) else base + 4
        if self.sizes.get(base):
            end = min(end, base + self.sizes[base])
        return end

    def find(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        if i < 0:
            return None
        return (self.starts[i], a - self.starts[i]) if a < self._end(i) else None

    def extent(self, base):
        return self._end(self.starts.index(base)) - base

    def init(self, a, w):
        for sa, size, name, data in self.secs:
            if sa <= a and a + w <= sa + size and name in INIT_SECTIONS:
                if data is None:
                    return 0
                return int.from_bytes(bytes.fromhex(data)[a - sa:a - sa + w], "little")
        return None


def global_writers(roms, flash, binds, escapes=True, extra_need=None):
    """escapes=False and extra_need: used by ../ptrscreen/btptr_build.py (bt-ptrscreen) to refine escaped objects:
    the census without escape poison (every other rule kept), over extra (object base, offset, width) fields."""
    objs = {r: Objects(roms[r], binds) for r in ROM_REVS}
    O = objs["rev3"]
    poison = collections.defaultdict(set)
    stores = collections.defaultdict(list)   # base -> [(off, w, vals, nonconst, where)]

    def sym_addr(s):
        if s in binds and B.DRAM[0] <= binds[s][0] < B.DRAM[1]:
            return binds[s][0]
        return None

    def tag_addr(t):
        p = t.split(":")
        k = p[0]
        if k in ("C", "G") and len(p) > 1:
            try:
                return int(p[1], 0)
            except ValueError:
                return None
        if k in ("F", "FO", "FI"):
            a = sym_addr(p[1])
            if a is None:
                return None
            return a + (int(p[2]) if k == "FO" else 0)
        return None

    def escape(t, why):
        if not escapes:
            return
        a = tag_addr(t)
        if a is not None and B.DRAM[0] <= a < B.DRAM[1]:
            hit = O.find(a)
            if hit:
                poison[hit[0]].add(why)

    def store_at(a, w, vals, nonconst, where):
        hit = O.find(a)
        if hit:
            stores[hit[0]].append((hit[1], w, vals, nonconst, where))

    scans = [(r, roms[r]["functions"]) for r in DEFAULT_REVS] + [("flash", flash["functions"])]
    for scan, fn in scans:
        for f, d in fn.items():
            where = f"{scan}:{f.split('|')[-1]}"
            for k, tgt, tail, a, pc in d["calls"]:
                for r, tags in a.items():
                    for t in tags:
                        escape(t, f"address passed in {r} ({where})")
            for kind, tags, pc in d["esc"]:
                for t in tags:
                    escape(t, f"address returned ({where})")
            for op, w, tg, vals, nonconst, vt, pc in d["gw"]:
                if op != "W":
                    continue
                for t in vt:
                    escape(t, f"address stored ({where})")
                multi = len(tg) > 1   # a store whose base may be either of two places: no exact value claim
                for x in tg:
                    if x[0] == "abs":
                        store_at(x[1], w, vals, nonconst or multi, where)
                    elif x[0] == "absI":
                        hit = O.find(x[1])
                        if hit:
                            poison[hit[0]].add(f"indexed store ({where})")
                    elif x[0] == "sym":
                        a = sym_addr(x[1])
                        if a is not None:
                            store_at(a + x[2], w, vals, nonconst or multi, where)
                    elif x[0] == "symI":
                        a = sym_addr(x[1])
                        if a is not None:
                            hit = O.find(a)
                            if hit:
                                poison[hit[0]].add(f"store at an unknown offset ({where})")
    for v, sites in roms["rev3"]["data_words"].items():
        hit = O.find(int(v, 16))
        if hit and any(not s.startswith(".text") for s in sites) and escapes:
            poison[hit[0]].add("address in a ROM data word")
    for member, sec, typ, sym, add in flash["relocs"]:
        if typ == "R_RISCV_32":
            a = sym_addr(sym)
            if a is not None:
                hit = O.find(a + add)
                if hit and escapes:
                    poison[hit[0]].add(f"address in a flash data word ({member}:{sec})")
    loads = collections.defaultdict(set)
    for f, d in flash["functions"].items():
        body = f.split("|", 1)[1]
        for op, w, tg, vals, nonconst, vt, pc in d["gw"]:
            if op != "R":
                continue
            for x in tg:
                a = None
                if x[0] == "sym":
                    s = sym_addr(x[1])
                    a = None if s is None else s + x[2]
                elif x[0] == "abs":
                    a = x[1]
                if a is not None:
                    hit = O.find(a)
                    if hit:
                        loads[body].add((hit[0], hit[1], w))
    objects, summary = {}, collections.Counter()
    need = collections.defaultdict(set)
    for base, fs in (extra_need or {}).items():
        need[base] |= set(fs)
    for body, ls in loads.items():
        for base, off, w in ls:
            need[base].add((off, w))
    for base, fs in sorted(need.items()):
        row = dict(addr=hex(base), names=sorted(O.names[base]), extent=O.extent(base), fields={})
        if poison.get(base):
            row["poison"] = sorted(poison[base])[:20]
            row["poison_count"] = len(poison[base])
        for off, w in sorted(fs):
            key = f"{off}:{w}"
            if poison.get(base):
                row["fields"][key] = dict(unconstrained="the object's address escapes or it is written at an unknown offset")
                summary["fields_unconstrained"] += 1
                continue
            cover = [s for s in stores[base] if s[0] < off + w and s[0] + s[1] > off]
            init = O.init(base + off, w)
            why = None
            if init is None:
                why = "outside the A-BTIFINIT regions (initial value not established)"
            elif any((s[0], s[1]) != (off, w) for s in cover):
                why = "stores of another offset or width overlap the field"
            elif any(s[3] for s in cover):
                why = "a store writes a non-constant"
            if why:
                row["fields"][key] = dict(unconstrained=why, writers=len(cover))
                summary["fields_unconstrained"] += 1
            else:
                vals = sorted({init} | {v for s in cover for v in s[2]})
                row["fields"][key] = dict(values=vals, writers=sorted({s[4] for s in cover}), init=init)
                summary["fields_constrained"] += 1
        objects[hex(base)] = row
    # Object addresses come from the shared C3 ROM linker scripts (the eco7 scripts bind no data), so they are
    # the same in every revision; the ROM's own data symbols differ by revision and only refine extents.
    for r in ("rev0", "rev101"):
        bt = [a for a in O.starts if 0x3fcdf96c <= a < 0x3fcdffd0]
        summary[f"{r}_bt_objects_same"] = int(bt == [a for a in objs[r].starts if 0x3fcdf96c <= a < 0x3fcdffd0])
    return dict(schema="bt-screen2-globals/1", objects=objects,
                loads={b: sorted([hex(x[0]), x[1], x[2]] for x in v) for b, v in sorted(loads.items())},
                summary=dict(summary))


def publish(full_dir, oracle_dir):
    """Tracked tables: held bodies dropped (counted), held object names never written."""
    import btslots_apply as BA
    is_held = held_checker()
    a = json.load(open(os.path.join(full_dir, "btdm_caller_args_full.json")))
    g = json.load(open(os.path.join(full_dir, "btdm_global_writers_full.json")))
    held, bodies = 0, {}
    for n, row in a["bodies"].items():
        if is_held(n):
            held += 1
            continue
        uniq = sorted({json.dumps(s["a"]) for s in row["sites"]})
        # a held caller is never named; the argument vectors carry no names
        bodies[n] = dict(sites=[json.loads(u) for u in uniq], n_sites=len(row["sites"]),
                         unconstrained=sorted({_scrub(u, is_held) for u in row["unconstrained"]}))
    json.dump(dict(about="BT screen (ii) caller arguments (bt-screen2; evidence/c3-snowball-08/libbtdm_app/screen-2). "
                         "Per libbtdm_app.a body: the distinct argument vectors (a0..a7: constants, 'addr', or null) "
                         "of its call sites in flash and ROM rev3/rev101, or why it is unconstrained. Held bodies are "
                         "not listed (counted).", held_bodies_omitted=held, bodies=bodies),
              open(os.path.join(oracle_dir, "btdm_caller_args.json"), "w"), indent=0, sort_keys=True)
    objs, held_o = {}, 0
    for k, row in g["objects"].items():
        if any(is_held(n) for n in row["names"]):
            held_o += 1
            continue
        objs[k] = dict(names=row["names"], fields={f: {x: y for x, y in v.items() if x in ("values", "unconstrained", "init")}
                                                   for f, v in row["fields"].items()})
    loads = {b: [x for x in v if x[0] in objs] for b, v in g["loads"].items() if not is_held(b)}
    json.dump(dict(about="BT screen (iii) global writers (bt-screen2). Per ROM-bound object (rev3 address): each "
                         "field a libbtdm_app.a body loads directly, with the values every writer in ROM rev3/rev101 "
                         "and libbtdm_app.a can store (plus the A-BTIFINIT initial value), or why it is unconstrained; "
                         "loads: per body, those fields. Held objects and bodies are not listed (counted).",
                   held_objects_omitted=held_o, objects=objs, loads={b: v for b, v in sorted(loads.items()) if v}),
              open(os.path.join(oracle_dir, "btdm_global_writers.json"), "w"), indent=0, sort_keys=True)
    print(dict(held_bodies=held, held_objects=held_o, bodies=len(bodies), objects=len(objs)))


def held_checker():
    """BTSLOTS_HELD (the Claude-only held list, as bt-slots) plus BTSCREEN2_HELD_KEYS (held ledger keys, one
    per line; bt-audit's local/embargo list), when given."""
    import btslots_apply as BA
    base = BA.held_checker(os.environ["IDF_PATH"])
    keys = set()
    if os.environ.get("BTSCREEN2_HELD_KEYS"):
        keys = {l.strip() for l in open(os.environ["BTSCREEN2_HELD_KEYS"]) if l.strip()}
    return lambda n: n in keys or base(n)


def _scrub(text, is_held):
    m = re.search(r"\(([^()]*)\)$", text)
    if m and is_held(m.group(1)):
        return text[:m.start()] + "(held)"
    return re.sub(r"[A-Za-z_][A-Za-z0-9_.]*", lambda x: "(held)" if is_held(x.group(0)) else x.group(0), text)


def selftest():
    ok = 0
    for got, want in ((arg_value(["C:0x5"]), [5]), (arg_value(["C:0x5", "C:0x3fcdff98"]), [5, "addr"]),
                      (arg_value(["SP"]), ["addr"]), (arg_value(["C:0x1", "E:a0"]), None),
                      (arg_value(["R:123"]), None), (arg_value(["FO:p_llm_env:0"]), ["addr"])):
        assert got == want, (got, want)
        ok += 1
    print(f"selftest: {ok}/6 pass")
