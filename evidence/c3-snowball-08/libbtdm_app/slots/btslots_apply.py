# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Apply the BT slot-reader census to bt-strength's `debt-rom-callers` sites.

usage: btslots.py apply CENSUS_JSON RUN_DIR OUT_JSON
  CENSUS_JSON  evidence/c3-snowball-08/libbtdm_app/strength/census.json
  RUN_DIR      holds rom-rev0.json, rom-rev3.json, rom-rev101.json and flash.json (btslots.py rom/flash)
  needs IDF_PATH (pinned archives) and the cross binutils on PATH.

Per site:
 1. The tested value, re-derived with the same engine on the body itself: the may-tags of each
    register the branch at the site reads. A site is caller-dependent in the sense used here only
    if every tag is ('E', aK), an entry argument (`pure-arg`).
 2. The body's entry paths, from every relocation naming it (or its own section symbol) in the 16
    archives a default BT image may link (libbtdm_app_flash.a is the alternative to libbtdm_app.a
    and is excluded): R_RISCV_CALL (direct flash callers), HI20/LO12 address formation (installers:
    accepted only when the flash census shows the address stored into a funcs slot), and
    R_RISCV_32 data words (the r_*_funcs_ro initial values; any other table is a dispatch path
    this census does not model).
 3. The slot readers: every CALL event of each (table, slot) the body occupies, in flash and in
    each ROM revision, with reachability, plus the table-wide hazards: indexed reads, slot reads
    whose value is not called, lo12-only reads, and escapes of the table pointer.
 4. Verdict. `provable` needs: pure-arg; no unmodelled entry path; no table-wide hazard that can
    reach the slot; and every direct caller and every reachable ROM or flash reader passing a
    non-zero value in the tested register (must-NZ facts). Anything else is `debt` with the reason.
"""
import collections, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # siblings under python3 -I
import btslots as B

ARCHS = [l.split()[1] for l in open(os.path.join(os.path.dirname(__file__), "../../../../tools/c3-radio-archives.sha256"))
         if l.strip()]
DEFAULT_ARCHS = [a for a in ARCHS if not a.endswith("libbtdm_app_flash.a")]
BTDM = "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"


def zero_bound():
    binds, _ = B.ld_bindings(os.environ["IDF_PATH"])
    return {n for n, (a, f) in binds.items() if a == 0}


def arg_nz(a, zb):
    if a["nz"]:
        return True
    ok = True
    for t in a["tags"]:
        if t.startswith("C:"):
            ok &= int(t[2:], 16) != 0
        elif t.startswith("F:"):
            ok &= t[2:] not in zb
        elif t in ("SP",) or t.startswith("A:"):
            pass
        else:
            ok = False
    return ok


def refs_by_symbol(idf, names):
    """name -> list of (archive, member, section, offset, type)."""
    out = collections.defaultdict(list)
    want = set(names) | {f".text.{n}" for n in names} | {f".iram1.{n}" for n in names}
    for a in DEFAULT_ARCHS:
        txt = subprocess.run([B.tool("readelf"), "-rW", os.path.join(idf, a)], capture_output=True, text=True).stdout
        member = sec = None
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
            if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and f[4] in want:
                n = f[4]
                for p in (".text.", ".iram1."):
                    if n.startswith(p):
                        n = n[len(p):]
                add = int(f[6], 16) * (1 if f[5] == "+" else -1) if len(f) >= 7 and f[5] in "+-" else 0
                if f[2] in ("R_RISCV_RELAX", "R_RISCV_ALIGN"):
                    continue
                out[n].append(dict(archive=os.path.basename(a), member=member, section=sec, offset=int(f[0], 16),
                                   type=f[2], addend=add))
    return out


def body_probe(idf, census):
    """For each body: listing of its section from libbtdm_app.a, engine states at the site pcs."""
    txt = subprocess.run([B.tool("objdump"), "-dr", os.path.join(idf, BTDM)], capture_output=True, text=True,
                         check=True).stdout
    streams = B.parse_listing(txt, "flash")
    byname = {}
    for s in streams:
        for a, n in s["entries"].items():
            if a == 0:
                byname.setdefault(n, s)
    out = {}
    for body, v in census["bodies"].items():
        sites = [int(a, 16) for a, x in v["sites"].items() if x["class"] == "debt-rom-callers"]
        if not sites:
            continue
        s = byname.get(body)
        if s is None:
            out[body] = None
            continue
        probe = {p: None for p in sites}
        B.run_stream(s["name"], s["ins"], {0: body}, [], "flash", probe=probe)
        idx = {x[0]: x for x in s["ins"]}
        res = {}
        for p in sites:
            ins = idx.get(p)
            st = probe.get(p)
            if ins is None or st is None:
                res[hex(p)] = dict(error="no instruction or state at site")
                continue
            _, mn, o, _ = ins
            regs = [r for r in o[:2] if re.fullmatch(r"[as]\d+|t\d|ra", r)] if (mn in B.BR1 or mn in B.BR2) else []
            tags = {r: sorted(B._tagstr(t) for t in st.may.get(r, frozenset([B.X]))) for r in regs}
            zero_test = mn in B.BR1 or (mn in ("beq", "bne") and "zero" in o[:2])
            res[hex(p)] = dict(mnemonic_class="zero-test" if zero_test else ("branch" if regs else "other"),
                               regs=regs, tags=tags, size=len(s["ins"]))
        out[body] = res
    return out


def held_checker(idf):
    """is_held(name) from the Claude-only held list (BTSLOTS_HELD); refuses to run without it."""
    path = os.environ.get("BTSLOTS_HELD")
    if not path:
        raise SystemExit("BTSLOTS_HELD is not set: refusing to write output that may name held bodies")
    held = json.load(open(path))
    nm = subprocess.run([B.tool("nm"), "-A", os.path.join(idf, BTDM)], capture_output=True, text=True).stdout
    member = {}
    for line in nm.splitlines():
        m = re.match(r"^[^:]+:([^:]+):([0-9a-f]+)\s+[A-TV-Za-z]\s+(\S+)$", line)
        if m:
            member.setdefault(m.group(3), m.group(1))

    def is_held(n):
        return (n in held["bodies"] or n in held["members"] or member.get(n) in held["members"]
                or any(x in n for x in held["substrings"]))
    return is_held


def scrub(obj, idf):
    """Held bodies (BT embargo): any held name in the output becomes "(held)"; load-site tags (LK)
    are dropped. Needs BTSLOTS_HELD (the Claude-only held list); without it nothing is written."""
    is_held = held_checker(idf)
    word = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")

    def fix(x):
        if isinstance(x, dict):
            return {fix(k): fix(v) for k, v in x.items()}
        if isinstance(x, list):
            return [fix(v) for v in x if not (isinstance(v, str) and v.startswith("LK:"))]
        if isinstance(x, str):
            return word.sub(lambda m: "(held)" if is_held(m.group(0)) else m.group(0), x)
        return x
    return fix(obj)


def main(argv):
    census_path, run_dir, out_path = argv
    idf = os.environ["IDF_PATH"]
    census = json.load(open(census_path))
    zb = zero_bound()
    roms = {r: json.load(open(os.path.join(run_dir, f"rom-{r}.json"))) for r in ("rev0", "rev3", "rev101")}
    flash = json.load(open(os.path.join(run_dir, "flash.json")))
    fev = [e for e in flash["events"] if e["archive"] != "libbtdm_app_flash.a"]
    flash_funcs = {e["func"] for e in fev} | {k.split(":", 1)[1] for k in flash["livein"]}
    # slot map: initial (ro) values and installer writes
    slots = collections.defaultdict(set)
    for key, tab in flash["ro_tables"].items():
        an, t = key.split(":")
        if an != "libbtdm_app.a":
            continue
        for off, d in tab.items():
            slots[d["sym"]].add((t, int(off) + d["addend"], "ro"))
    installers = collections.defaultdict(list)
    for e in fev:
        if e["kind"] == "SLOT-WRITE":
            for v in e["value"]:
                if v.startswith("F:"):
                    slots[v[2:]].add((e["table"], e["slot"], "installer:" + e["func"]))
                    installers[(e["table"], e["slot"])].append(dict(func=e["func"], value=v[2:], pc=e["pc"]))
    occupants = collections.defaultdict(set)
    for n, ss in slots.items():
        for t, k, how in ss:
            occupants[(t, k)].add(n)
    bodies = {b: v for b, v in census["bodies"].items()
              if any(x["class"] == "debt-rom-callers" for x in v["sites"].values())}
    refs = refs_by_symbol(idf, list(bodies))
    probes = body_probe(idf, census)

    def readers(t, k):
        r = dict(flash=[], rom={})
        for e in fev:
            if e["kind"] == "CALL" and e["table"] == t and e["slot"] == k:
                r["flash"].append(e)
        for rev, d in roms.items():
            r["rom"][rev] = [e for e in d["events"] if e["kind"] == "CALL" and e["table"] == t and e["slot"] == k]
        return r

    binds, _ = B.ld_bindings(idf)
    rom_by_addr = {r: {int(a, 16): n for n, a in d["func_addr"].items()} for r, d in roms.items()}

    def callee_livein(rev, tag):
        """-> (resolved, set of registers read) for one callee tag of an ESC-ARG event."""
        names = []
        if tag.startswith("S:"):
            _, t, k = tag.split(":")
            names = sorted(occupants.get((t, int(k)), ()))
            if not names:
                return False, set()
        elif tag.startswith("F:"):
            names = [tag[2:]]
        elif tag.startswith(("jal:", "C:")):
            a = int(tag.split(":")[1], 16)
            if rev == "flash" or a not in rom_by_addr[rev]:
                return False, set()
            names = ["@rom:" + rom_by_addr[rev][a]]
        else:
            return False, set()
        regs = set()
        for n in names:
            if n.startswith("@rom:"):
                f = n[5:]
            elif n in binds and rev != "flash":
                a = binds[n][0]
                f = rom_by_addr[rev].get(a)
                if f is None:
                    return False, set()
            elif n in binds and rev == "flash":
                # a flash call to a ROM-bound name: check the ROM body in every revision
                for r2 in roms:
                    f2 = rom_by_addr[r2].get(binds[n][0])
                    if f2 is None:
                        return False, set()
                    if f2.startswith("__call_"):
                        f2 = f2[len("__call_"):]
                    if f2 not in roms[r2]["func_addr"]:
                        return False, set()
                    regs |= set(roms[r2]["livein"].get(f2, []))
                continue
            else:
                key = f"libbtdm_app.a:{n}"
                if key not in flash["livein"] and not any(e["func"] == n for e in fev[:0]):
                    # a flash function with no entry reads is absent from livein: require that it exists
                    if n not in flash_funcs:
                        return False, set()
                regs |= set(flash["livein"].get(key, []))
                continue
            if f.startswith("__call_"):
                f = f[len("__call_"):]
            if f not in roms[rev]["func_addr"]:
                return False, set()
            regs |= set(roms[rev]["livein"].get(f, []))
        return True, regs

    def esc_verdict(rev, e):
        if e["kind"] != "ESC-ARG":
            return "unresolved"
        reads = False
        for tag in e.get("callee", ["opaque"]):
            ok, regs = callee_livein(rev, tag)
            if not ok:
                return "unresolved"
            reads |= e["reg"] in regs
        return "callee-reads" if reads else "callee-ignores"

    def hazards(t, k):
        h = collections.Counter()
        notes = []
        srcs = [(rev, d["events"], True) for rev, d in roms.items()] + [("flash", fev, False)]
        for rev, evs, isrom in srcs:
            for e in evs:
                reach = e.get("reachable", True)
                if not (e.get("table") == t or t in e.get("tables", []) or any(f":{t}:" in x or x.endswith(f":{t}") for x in e.get("tags", []))):
                    continue
                if e["kind"] in ("SLOT-READ-INDEXED", "CALL-INDEXED", "SLOT-WRITE-INDEXED") and reach:
                    h[f"{rev}:{e['kind']}"] += 1
                    notes.append(dict(rev=rev, kind=e["kind"], func=e["func"], pc=e["pc"]))
                elif e["kind"] == "SLOT-WRITE" and e["slot"] == k and reach and isrom:
                    h[f"{rev}:rom-slot-write"] += 1
                    notes.append(dict(rev=rev, kind="SLOT-WRITE", func=e["func"], pc=e["pc"]))
                elif e["kind"] in ("ESC-ARG", "ESC-STORE", "ESC-RET") and reach:
                    v = esc_verdict(rev, e)
                    if v != "callee-ignores":
                        h[f"{rev}:{e['kind']}:{v}"] += 1
                        notes.append(dict(rev=rev, kind=e["kind"], verdict=v, func=e["func"], pc=e["pc"],
                                          reg=e.get("reg"), callee=e.get("callee")))
                    else:
                        h[f"{rev}:escape-resolved"] += 0
            if isrom:
                for e in roms[rev]["lo12_only_events"]:
                    if e.get("table") == t and e["kind"] == "CALL" and e.get("slot") == k:
                        h[f"{rev}:lo12-only-call"] += 1
                        notes.append(dict(rev=rev, kind="lo12-only CALL", func=e["func"], pc=e["pc"]))
            calls = {(e["func"]) for e in evs if e["kind"] == "CALL" and e.get("table") == t and e.get("slot") == k}
            for e in evs:
                if e["kind"] == "SLOT-READ" and e["table"] == t and e["slot"] == k and e["func"] not in calls and e.get("reachable", True):
                    h[f"{rev}:read-not-called"] += 1
                    notes.append(dict(rev=rev, kind="SLOT-READ (no call)", func=e["func"], pc=e["pc"]))
        return +h, notes

    out = dict(schema="bt-slots-apply/1", census=os.path.relpath(census_path), sites={}, summary={}, slot_hazard_notes={})
    hz_cache = {}
    verdicts = collections.Counter()
    for body, v in sorted(bodies.items()):
        brefs = refs.get(body, [])
        direct = [r for r in brefs if r["type"] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT") and r["addend"] == 0]
        data = [r for r in brefs if r["type"] == "R_RISCV_32"]
        addrform = [r for r in brefs if r["type"] in ("R_RISCV_HI20", "R_RISCV_LO12_I", "R_RISCV_LO12_S")]
        other = [r for r in brefs if r not in direct and r not in data and r not in addrform]
        mid = [r for r in brefs if r["addend"] != 0 and r["section"] != f".text.{body}"]
        my_slots = sorted({(t, k) for t, k, how in slots.get(body, ())})
        ro_tables = {f".rodata.r_{t}_funcs_ro" for t in ("plf", "modules", "ip", "cca")}
        unmodelled = [r for r in data if r["section"] not in ro_tables]
        installer_funcs = {how.split(":", 1)[1] for t, k, how in slots.get(body, ()) if how.startswith("installer")}
        stray_addr = [r for r in addrform if r["section"] not in {f".text.{f}" for f in installer_funcs}
                      and r["section"] != f".text.{body}"]
        # direct-call arg facts
        dcalls = [e for e in fev if e["kind"] == "DIRECT" and e["callee"] == body]
        rd = {f"{t}+{k}": readers(t, k) for t, k in my_slots}
        for t, k in my_slots:
            if (t, k) not in hz_cache:
                hz_cache[(t, k)] = hazards(t, k)
        for site, sx in sorted(v["sites"].items(), key=lambda x: int(x[0], 16)):
            if sx["class"] != "debt-rom-callers":
                continue
            pr = (probes.get(body) or {}).get(site, {})
            reasons = []
            regs = pr.get("regs", [])
            pure = bool(regs) and all(all(t.startswith("E:") for t in pr["tags"][r]) for r in regs)
            argregs = sorted({t[2:] for r in regs for t in pr.get("tags", {}).get(r, []) if t.startswith("E:")})
            if not pr or "error" in pr:
                reasons.append("site not analysed")
            elif not pure:
                reasons.append("tested value is not only an entry argument (" + "; ".join(
                    f"{r}: {','.join(pr['tags'][r][:6])}" for r in regs) + ")")
            if pr.get("mnemonic_class") != "zero-test":
                reasons.append("the test is not a zero test: NZ facts do not decide it")
            if unmodelled:
                reasons.append(f"{len(unmodelled)} data-table reference(s) outside the funcs tables (handler-table dispatch)")
            if stray_addr:
                reasons.append(f"{len(stray_addr)} address formation(s) outside the slot installers")
            if other or mid:
                reasons.append("other or mid-body references")
            caller_rows = []
            nz_ok = True
            for e in dcalls:
                for r in argregs:
                    ok = arg_nz(e["args"][r], zb)
                    nz_ok &= ok
                    caller_rows.append(dict(kind="direct", where=f"{e['archive']}:{e['member']}:{e['func']}+{e['pc']}",
                                            reg=r, nz=ok, tags=e["args"][r]["tags"][:6]))
            for sk, r_ in rd.items():
                for e in r_["flash"]:
                    for r in argregs:
                        ok = arg_nz(e["args"][r], zb)
                        nz_ok &= ok
                        caller_rows.append(dict(kind="flash-slot", slot=sk, where=f"{e['archive']}:{e['func']}+{e['pc']}",
                                                reg=r, nz=ok, tags=e["args"][r]["tags"][:6]))
                for rev, evs in r_["rom"].items():
                    for e in evs:
                        for r in argregs:
                            ok = arg_nz(e["args"][r], zb)
                            if e["reachable"]:
                                nz_ok &= ok
                            caller_rows.append(dict(kind="rom-slot", rev=rev, slot=sk, where=f"{e['func']}@{e['pc']}",
                                                    reachable=e["reachable"], reg=r, nz=ok,
                                                    tags=e["args"][r]["tags"][:6]))
            hz = collections.Counter()
            hz_notes = []
            for tk in my_slots:
                h, n = hz_cache[tk]
                hz.update(h)
                hz_notes += n
            if hz:
                reasons.append("table hazards: " + ", ".join(f"{k}={c}" for k, c in sorted(hz.items())))
            if not my_slots and not dcalls:
                reasons.append("no funcs slot and no direct caller found (entered another way)")
            if pure and argregs and not nz_ok:
                bad = [c for c in caller_rows if not c["nz"] and c.get("reachable", True)]
                reasons.append(f"{len(bad)} reachable caller/reader call(s) pass a possibly-zero {','.join(argregs)}")
            verdict = "provable" if not reasons else "debt"
            verdicts[verdict] += 1
            out["sites"][f"{body} {site}"] = dict(
                body=body, site=site, runs_from=v["runs_from"], coverage=v["coverage"], missing_arms=sx["missing_arms"],
                bt_strength_tested=sx["tested"], probe=pr, pure_arg=pure, arg_regs=argregs, slots=[f"{t}+{k}" for t, k in my_slots],
                slot_occupants={f"{t}+{k}": sorted(occupants[(t, k)]) for t, k in my_slots},
                direct_callers=len(dcalls), data_refs=[f"{r['archive']}:{r['member']}:{r['section']}+{hex(r['offset'])}" for r in data],
                addr_refs=[f"{r['archive']}:{r['member']}:{r['section']}+{hex(r['offset'])}" for r in addrform],
                readers={sk: dict(flash=len(r_["flash"]), **{rev: dict(calls=len(e), reachable=sum(1 for x in e if x["reachable"]))
                                                           for rev, e in r_["rom"].items()}) for sk, r_ in rd.items()},
                caller_counts=dict(collections.Counter(
                    f"{c['kind']}:{'nz' if c['nz'] else 'possibly-zero'}{'' if c.get('reachable', True) else ':unreachable'}"
                    for c in caller_rows)),
                possibly_zero=[c for c in caller_rows if not c["nz"] and c.get("reachable", True)][:12],
                hazards=dict(hz), verdict=verdict, reasons=reasons)
            for tk in my_slots:
                out["slot_hazard_notes"][f"{tk[0]}+{tk[1]}"] = dict(total=len(hz_cache[tk][1]), first=hz_cache[tk][1][:30])
    out["summary"] = dict(verdicts)
    out["by_reason"] = dict(collections.Counter(r.split(" (")[0].split(":")[0] for x in out["sites"].values() for r in x["reasons"]))
    out["inputs"] = dict(rom={r: dict(elf=d["elf"], sha256=d["elf_sha256"], counts=d["counts"], counts_lo12_only=d["counts_lo12_only"],
                                      stats=d["stats"], folded_near_table=d.get("folded_near_table"), functions=d["functions"],
                                      reachable_functions=d["reachable_functions"]) for r, d in roms.items()},
                         flash=dict(archives=flash["archives"], counts=flash["counts"], stats=flash["stats"], ro_sizes=flash["ro_sizes"]))
    json.dump(scrub(out, idf), open(out_path, "w"), indent=1, sort_keys=True)
    print(json.dumps(out["summary"]))
    for k, s in out["sites"].items():
        print(f"{s['verdict']:9s} {k:55s} {'; '.join(s['reasons'])[:200]}")
