# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Join step of btptr.py (bt-ptrscreen): classify the address arguments of the graded libbtdm_app bodies,
census the objects behind the ones the body loads through, refine escaped ROM-bound objects through the
callees' pointer uses, and write the screen tables.

usage (build host; IDF_PATH set):
  btptr_build.py build RUN SCREEN2_RUN FULL_CALLERS GRADED OUT_FULL
      RUN           btptr.py outputs: uses.json, frames.json, uses-rom-rev3.json, uses-rom-rev101.json
      SCREEN2_RUN   btscreen2.py scans (rom-rev{0,3,101}.json, flash.json)
      FULL_CALLERS  btscreen2.py build's btdm_caller_args_full.json (names held bodies: local/embargo)
      GRADED        JSON list of the graded libbtdm_app ledger keys
      OUT_FULL      full result (names held bodies: local/embargo)
  btptr_build.py sites FULL_CALLERS GRADED USES OUT_SITES   the call sites btptr.py frames must analyse
  btptr_build.py publish OUT_FULL ORACLE_DIR EVIDENCE_DIR   tracked tables, held bodies dropped (counted);
                                                            needs BTSLOTS_HELD (and BTSCREEN2_HELD_KEYS)
"""
import collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "slots"))
sys.path.insert(0, os.path.join(HERE, "..", "screen-2"))
sys.path.insert(0, HERE)
import btslots as B  # noqa: E402
import btscreen2_build as BB  # noqa: E402
import btptr  # noqa: E402

DEFAULT_REVS = ("rev3", "rev101")


def address_regs(name, uses, callers):
    """The incoming registers of NAME that are address arguments: some call site passes an address in it, or
    the body loads or stores through it."""
    u = uses.get(name, {}).get("regs", {})
    f = callers.get(name)
    regs = set()
    for k in range(8):
        r = u.get(f"a{k}")
        if r and (r["loads"] or r["stores"]):
            regs.add(k)
        if f and any(s["a"][k] and "addr" in s["a"][k] for s in f["sites"]):
            regs.add(k)
    return sorted(regs)


def census_status(name, k, callers):
    """For a register that needs a field census: None when every call site passes an address (the objects
    can be censused), else why its fields are unconstrained."""
    f = callers.get(name)
    if not f or f["unconstrained"] or not f["sites"]:
        return "callers unknown (screen (ii) unconstrained: handler tables, address taken, ESP-IDF-named, no site)"
    if not all(s["a"][k] and "addr" in s["a"][k] for s in f["sites"]):
        return "a call site passes a value that is not a known address (pass-through, loaded or returned pointer)"
    return None


def sites(full_callers, graded, uses_file, out):
    callers = json.load(open(full_callers))["bodies"]
    uses = json.load(open(uses_file))["bodies"]
    want = set()
    for n in json.load(open(graded)):
        for k in address_regs(n, uses, callers):
            if btptr.classify(uses.get(n, {}).get("regs", {}).get(f"a{k}")).startswith("needs") \
                    and census_status(n, k, callers) is None:
                for s in callers[n]["sites"]:
                    want.add((s["via"].split(":")[0], s["caller"], s["pc"]))
    json.dump(sorted(want), open(out, "w"))


def _rom_name_at(roms, rev, addr):
    inv = roms[rev].setdefault("_inv", {v: k for k, v in roms[rev]["func_addr"].items()})
    return inv.get(addr)


class Escapes:
    """Escape refinement (bt-ptrscreen): an object address passed in register r to a callee is harmless only
    if every copy of the callee that can run there never stores through r, never passes r on (call or tail
    call), never stores r to non-stack memory, never loses it on the stack, and never returns it (btptr.py body
    mode, flash and ROM rev3/rev101). Any other escape (stored, returned, a ROM or flash data word, an
    opaque or indexed call, an unresolved callee) is not refined."""

    def __init__(self, roms, flash, binds, uses_flash, uses_rom):
        self.roms, self.flash, self.binds = roms, flash, binds
        self.uf, self.ur = uses_flash, uses_rom
        self.occ, self.hazards = BB.slots_and_hazards(roms, flash)

    def copies(self, scan, kind, tgt):
        """[(where, uses-row or None)] of the functions a call can enter."""
        out = []

        def flash_body(n):
            out.append((f"flash:{n}", self.uf.get(n)))

        def rom_body(n, rev):
            out.append((f"{rev}:{n}", self.ur[rev].get(n)))

        revs = DEFAULT_REVS if scan == "flash" else (scan,)

        def by_name(n):
            if n in self.uf:
                flash_body(n)
            if n in self.binds and 0x40000000 <= self.binds[n][0] < 0x40060000:
                for rev in revs:
                    rom_body(n, rev)
            if n not in self.uf and n not in self.binds:
                out.append((f"?:{n}", None))

        if kind == "DIRECT":
            by_name(BB._strip(tgt.split("+")[0]))
        elif kind == "JAL":
            n = _rom_name_at(self.roms, scan, tgt) if scan != "flash" else None
            if n is None:
                out.append((f"{scan}:{tgt}", None))
            elif n.startswith("__call_"):
                by_name(n[len("__call_"):])
                out.append((f"{scan}:{n}", self.ur[scan].get(n)))
            else:
                rom_body(n, scan)
        elif kind == "CALL":
            slot = BB._slot(tgt)
            names = self.occ.get(slot, set())
            if not names or self.hazards.get(slot) or self.hazards.get((slot[0], None)):
                out.append((f"slot {tgt}", None))
            for n in sorted(names):
                by_name(n)
        else:
            out.append((f"{kind}", None))
        return out

    def harmless(self, scan, call, reg):
        why = []
        for where, row in self.copies(scan, call[0], call[1]):
            if row is None:
                why.append(f"callee {where} not resolved")
                continue
            r = row["regs"].get(reg)
            if r and (r["stores"] or r["passes"] or r["escapes"] or r["lost"] or r["returned"]):
                what = [x for x in ("stores", "passes", "escapes", "lost", "returned") if r[x]]
                why.append(f"{where} {'/'.join(what)} {reg}")
        return why


def object_escapes(roms, flash, binds, bases):
    """{base: [(scan, func, call, reg)] address-passing escapes, and a list of other escape reasons}."""
    O = BB.Objects(roms["rev3"], binds)

    def sym_addr(s):
        if s in binds and B.DRAM[0] <= binds[s][0] < B.DRAM[1]:
            return binds[s][0]
        return None

    def tag_base(t):
        p = t.split(":")
        a = None
        if p[0] in ("C", "G") and len(p) > 1:
            a = int(p[1], 0)
        elif p[0] in ("F", "FO", "FI"):
            s = sym_addr(p[1])
            a = None if s is None else s + (int(p[2]) if p[0] == "FO" else 0)
        if a is None or not (B.DRAM[0] <= a < B.DRAM[1]):
            return None
        hit = O.find(a)
        return hit[0] if hit and hit[0] in bases else None

    passes = collections.defaultdict(list)
    other = collections.defaultdict(set)
    for scan, fn in [(r, roms[r]["functions"]) for r in DEFAULT_REVS] + [("flash", flash["functions"])]:
        for f, d in fn.items():
            where = f"{scan}:{f.split('|')[-1]}"
            for call in d["calls"]:
                for reg, tags in call[3].items():
                    for t in tags:
                        b = tag_base(t)
                        if b is not None:
                            passes[b].append((scan, f, call, reg))
            for kind, tags, pc in d["esc"]:
                for t in tags:
                    b = tag_base(t)
                    if b is not None:
                        other[b].add(f"address returned ({where})")
            for op, w, tg, vals, nonconst, vt, pc in d["gw"]:
                if op == "W":
                    for t in vt:
                        b = tag_base(t)
                        if b is not None:
                            other[b].add(f"address stored ({where})")
    for v, s in roms["rev3"]["data_words"].items():
        hit = O.find(int(v, 16))
        if hit and hit[0] in bases and any(not x.startswith(".text") for x in s):
            other[hit[0]].add("address in a ROM data word")
    for member, sec, typ, sym, add in flash["relocs"]:
        if typ == "R_RISCV_32":
            a = sym_addr(sym)
            if a is not None:
                hit = O.find(a + add)
                if hit and hit[0] in bases:
                    other[hit[0]].add(f"address in a flash data word ({member}:{sec})")
    return passes, other


def refine(roms, flash, binds, esc, extra_need):
    """Screen (iii) refined: the census with escape poison off, kept only for objects whose every escape is a
    harmless address pass. Returns (census with refinement applied, per-object refinement record)."""
    real = BB.global_writers(roms, flash, binds, extra_need=extra_need)
    noesc = BB.global_writers(roms, flash, binds, escapes=False, extra_need=extra_need)
    cand = {}
    for k, row in real["objects"].items():
        for f, v in row["fields"].items():
            if "escapes" in v.get("unconstrained", "") and "values" in noesc["objects"][k]["fields"].get(f, {}):
                cand.setdefault(int(k, 16), set()).add(f)
    passes, other = object_escapes(roms, flash, binds, set(cand))
    record = {}
    for base in sorted(cand):
        why = sorted(other.get(base, ()))
        n = 0
        for scan, f, call, reg in passes.get(base, ()):
            n += 1
            for w in esc.harmless(scan, call, reg):
                why.append(f"{w} (passed from {scan}:{f.split('|')[-1]})")
        key = hex(base)
        record[key] = dict(names=real["objects"][key]["names"], fields=sorted(cand[base]), address_passes=n,
                           refined=not why, blockers=sorted(set(why))[:40], blocker_count=len(set(why)))
        if not why:
            for f in cand[base]:
                real["objects"][key]["fields"][f] = dict(noesc["objects"][key]["fields"][f], refined=True)
            real["objects"][key]["poison_refined"] = real["objects"][key].pop("poison", [])
    return real, record


def build(run, screen2_run, full_callers, graded_file, out_full):
    idf = os.environ["IDF_PATH"]
    callers = json.load(open(full_callers))["bodies"]
    uses = json.load(open(os.path.join(run, "uses.json")))["bodies"]
    uses_rom = {r: json.load(open(os.path.join(run, f"uses-rom-{r}.json")))["bodies"] for r in DEFAULT_REVS}
    frames = json.load(open(os.path.join(run, "frames.json")))["frames"]

    roms = {r: json.load(open(os.path.join(screen2_run, f"rom-{r}.json"))) for r in BB.ROM_REVS}
    flash = json.load(open(os.path.join(screen2_run, "flash.json")))
    flash["ro_words"] = BB.ro_words(os.path.join(idf, BB.BTDM))
    binds, _ = B.ld_bindings(idf)
    O = BB.Objects(roms["rev3"], binds)
    graded = json.load(open(graded_file))
    bodies, summary = {}, collections.Counter()
    extra_need = collections.defaultdict(set)
    globals_wanted = []
    for n in graded:
        regs = address_regs(n, uses, callers)
        if not regs:
            continue
        summary["bodies with address arguments"] += 1
        row = {}
        for k in regs:
            u = uses.get(n, {}).get("regs", {}).get(f"a{k}")
            st = btptr.classify(u)
            summary[f"registers: {st}"] += 1
            r = dict(status=st, body_loads=(u or {}).get("loads", []))
            row[f"a{k}"] = r
            if not st.startswith("needs"):
                continue
            why = census_status(n, k, callers)
            if why:
                r["census"] = "unconstrained: " + why
                summary["needs: " + why.split(" (")[0]] += 1
                continue
            summary["needs: every call site passes an address"] += 1
            offs = sorted({(o, w) for o, w in u["loads"] if o != "unknown"})
            r["unknown_offset_loads"] = any(o == "unknown" for o, _ in u["loads"])
            kinds, per_byte, bad, objects = collections.Counter(), collections.defaultdict(set), set(), []
            for s in callers[n]["sites"]:
                sc = s["via"].split(":")[0]
                c = frames.get(f"{sc}|{s['caller']}", {}).get("calls", {}).get(s["pc"])
                if c is None:
                    kinds["site not analysed"] += 1
                    bad.add("all")
                    continue
                tags = c["args"][f"a{k}"]
                if all(t.startswith("S:") for t in tags):
                    kinds["caller stack object"] += 1
                    for o, w in offs:
                        for i in range(w):
                            vals = set()
                            for t in tags:
                                v = c["frame"].get(str(int(t.split(":")[1], 0) + o + i))
                                if v is None:
                                    bad.add(o + i)
                                    break
                                vals |= set(v)
                            else:
                                per_byte[o + i] |= vals
                    continue
                # a ROM-bound global object: its fields come from the screen (iii) census (refined below)
                bases = set()
                for t in tags:
                    p = t.split(":")
                    a = None
                    if p[0] == "C":
                        a = int(p[1], 0)
                    elif p[0] == "F" and p[1] in binds:
                        a = binds[p[1]][0] + int(p[2])
                    hit = O.find(a) if a is not None and B.DRAM[0] <= a < B.DRAM[1] else None
                    if hit is None:
                        bases = None
                        break
                    bases.add(hit)
                if not bases:
                    kinds["other object (not a ROM-bound global: unconstrained)"] += 1
                    bad.add("all")
                    continue
                kinds["ROM-bound global object"] += 1
                for base, delta in bases:
                    objects.append((base, delta))
                    for o, w in offs:
                        extra_need[base].add((delta + o, w))
                globals_wanted.append((n, k, sorted(bases), offs))
            r["objects"] = dict(kinds)
            if objects:
                r["global_objects"] = sorted({(hex(b), d) for b, d in objects})
            if "all" in bad:
                r["exact"] = {}
            else:
                r["exact"] = {str(b): sorted(v) for b, v in sorted(per_byte.items()) if b not in bad}
            r["span"] = max((o + w for o, w in offs), default=0)
        bodies[n] = row
    esc = Escapes(roms, flash, binds, uses, uses_rom)
    gw, record = refine(roms, flash, binds, esc, extra_need)
    # pointed-to ROM-bound globals: a byte is exact only if every site's object field is exact (refined census)
    for n, k, bases, offs in globals_wanted:
        r = bodies[n][f"a{k}"]
        if "exact" in r and r["exact"] == {} and r["objects"].get("caller stack object"):
            continue
        ex = {} if r.get("objects", {}).get("caller stack object") else None
        for o, w in offs:
            vals_ok = True
            for base, delta in bases:
                fld = gw["objects"].get(hex(base), {}).get("fields", {}).get(f"{delta + o}:{w}", {})
                if "values" not in fld:
                    vals_ok = False
            r.setdefault("global_fields", {})[f"{o}:{w}"] = "exact (refined census)" if vals_ok else "unconstrained"
        r["exact"] = {}   # global pointees: no byte row unless every object field is exact (none here: see README)
    summary["escape refinement: candidate objects"] = len(record)
    summary["escape refinement: objects refined"] = sum(1 for v in record.values() if v["refined"])
    summary["analysis budget exceeded (failed closed): functions"] = sum(1 for b in uses.values() if b.get("budget")) + sum(
        1 for r in DEFAULT_REVS for b in uses_rom[r].values() if b.get("budget"))
    summary["analysis budget exceeded (failed closed): call sites"] = sum(1 for f in frames.values() if f.get("budget"))
    summary["exact rows"] = sum(1 for row in bodies.values() for r in row.values() if r.get("exact"))
    json.dump(dict(schema="bt-ptrscreen/1", bodies=bodies, refinement=record, globals_refined=gw,
                   summary=dict(summary)), open(out_full, "w"), indent=0, sort_keys=True)
    print(json.dumps(dict(summary), indent=1, sort_keys=True))


def publish(full, oracle_dir, evid_dir):
    is_held = BB.held_checker()
    d = json.load(open(full))
    held = 0
    table, census = {}, {}
    for n, row in sorted(d["bodies"].items()):
        if is_held(n):
            held += 1
            continue
        census[n] = row
        rows = {}
        for reg, r in row.items():
            if r.get("exact") and r["status"].startswith("needs"):
                rows[reg] = dict(span=r["span"], offsets={o: v for o, v in r["exact"].items()})
        if rows:
            table[n] = rows
    json.dump(dict(about="BT pointer-field screen (bt-ptrscreen; evidence/c3-snowball-08/libbtdm_app/ptrscreen). Per "
                         "libbtdm_app.a body and address register: the bytes behind the pointer whose entry value every "
                         "real call site fixes (caller stack objects at the call, ROM rev3/rev101 and flash), as "
                         "{offset: [byte values]}; span: the extent of the body's exact-offset loads. Held bodies are "
                         "not listed (counted).", held_bodies_omitted=held, bodies=table),
              open(os.path.join(oracle_dir, "btdm_ptr_fields.json"), "w"), indent=1, sort_keys=True)
    rec = {k: v for k, v in d["refinement"].items() if not any(is_held(x) for x in v["names"])}
    for v in rec.values():
        # every identifier token that is held becomes "(held)" (btscreen2_build._scrub stops at a held suffix)
        v["blockers"] = sorted({re.sub(r"[A-Za-z_][A-Za-z0-9_.]*", lambda x: "(held)" if is_held(x.group(0))
                                       else x.group(0), b) for b in v["blockers"]})
    held_o = len(d["refinement"]) - len(rec)
    # the summary over the listed (non-held) bodies; held bodies are counted only
    summary = collections.Counter()
    for n, row in census.items():
        summary["bodies with address arguments"] += 1
        for r in row.values():
            summary[f"registers: {r['status']}"] += 1
            if r["status"].startswith("needs"):
                c = r.get("census", "")
                summary["needs: " + (c.split(" (")[0].replace("unconstrained: ", "") if c
                                     else "every call site passes an address")] += 1
            if r.get("exact"):
                summary["exact rows"] += 1
    for k, v in d["summary"].items():
        if k.startswith(("escape refinement", "analysis budget")):
            summary[k] = v
    summary["escape refinement: candidate objects"] = len(rec)
    summary["escape refinement: objects refined"] = sum(1 for v in rec.values() if v["refined"])
    json.dump(dict(schema="bt-ptrscreen-census/1", held_bodies_omitted=held, held_objects_omitted=held_o,
                   summary=dict(summary), bodies=census, refinement=rec),
              open(os.path.join(evid_dir, "census.json"), "w"), indent=0, sort_keys=True)
    print(dict(held_bodies=held, held_objects=held_o, rows=len(table)))


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "build":
        build(*sys.argv[2:7])
    elif c == "sites":
        sites(*sys.argv[2:6])
    elif c == "publish":
        publish(*sys.argv[2:5])
    else:
        print(__doc__)
        sys.exit(2)
