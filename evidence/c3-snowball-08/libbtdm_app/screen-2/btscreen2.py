#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT domain screens (ii) caller arguments and (iii) global writers: ROM and flash censuses (bt-screen2).

Coordinator ruling 2026-12-21 "BT hook/value audit" (1) asks for the libmesh three-screen model for
libbtdm_app; screen (i) (stub results) landed in bt-audit-2/3. This builds the inputs of the other two
with bt-slots' dataflow engine (../slots/btslots.py, RWMODE plus GWMODE: offset-exact global tags and a
hook on every non-stack load and store).

usage (build host; IDF_PATH set, cross binutils on PATH):
  btscreen2.py scan-rom ELF OUT_JSON          one ROM revision (rev0, rev3, rev101)
  btscreen2.py scan-flash OUT_JSON ARCHIVE    libbtdm_app.a
  btscreen2.py build RUN_DIR FULL_DIR         join the scans: caller arguments and global writers, full
                                              (names every body; FULL_DIR is local/embargo)
  btscreen2.py publish FULL_DIR ORACLE_DIR    the tracked tables, held bodies and held objects dropped
                                              (counted only); needs BTSLOTS_HELD
  btscreen2.py selftest

Screen (ii) census, per libbtdm_app.a body (the ledger unit; a ROM-bound body's callers are the same
whichever copy runs):
  sites  every call that can enter it: flash R_RISCV_CALL (any default archive: libbtdm_app.a is the only
         one whose relocations name its internal symbols; checked by `refs`), ROM jal/j to its ROM
         address or its __call_ trampoline (rev3 and rev101; rev0 reported), and every call of a funcs
         slot it occupies (r_*_funcs_ro words and installer stores), plus indexed calls of that table.
         The __call_ trampolines themselves are not sites (they pass their callers' registers on).
         Each site lists, per a0..a7, the constants the engine proves (may-set of constants), "addr" for
         an address (stack, DRAM/ROM/flash symbol: the fixture relocates these), or null (anything else).
  unconstrained (no screen) when the body is public or named in ESP-IDF's sources, its address is taken
         anywhere but a funcs table or a slot installer (handler tables, callbacks, ROM data words,
         addresses formed in ROM code), a slot it occupies is read without being called, its table is
         read indexed, or no site exists.
Screen (iii) census, per ROM-bound object (ld-bound DRAM addresses in the BT interface regions and the
ROM's own data symbols), per field (offset, width):
  values the constants every store that covers the field writes, plus its initial value (premise
         A-BTIFINIT: the ROM image bytes of .data/.bss.interface.bluetooth, .data_btdm/.bss_btdm);
  unconstrained when any store into the object has an unknown offset (indexed), a store covering the
         field differs in offset or width, a store writes a non-constant, or the object's address escapes
         (an argument register at any call, a stored value, a returned value, a ROM data word, a flash
         R_RISCV_32 word): an escaped address can be written through by anyone.
  Pointee objects (*p_llm_env, *btdm_env_p, ...) are heap blocks: unconstrained (points-to debt).
  loads: per flash body, the (object, offset, width) it loads directly, for the conditions.
"""
import bisect, collections, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "slots"))
sys.path.insert(0, HERE)  # siblings under python3 -I
import btslots as B  # noqa: E402

DRAM = B.DRAM
IMAGE = ((0x3ff00000, 0x40060000), (0x3c000000, 0x3c800000), (0x42000000, 0x42800000), (0x40380000, 0x403e0000))
WIDTH = {"lb": 1, "lbu": 1, "lh": 2, "lhu": 2, "lw": 4, "flw": 4, "sb": 1, "sh": 2, "sw": 4, "fsw": 4}
ADDR_TAGS = ("F", "FO", "FI", "G")
ROM_REVS = ("rev0", "rev3", "rev101")
DEFAULT_REVS = ("rev3", "rev101")   # CONFIG_ESP32C3_REV_MIN default 3: the default image runs on these


def _is_addr_const(v):
    return DRAM[0] <= v < DRAM[1] or any(lo <= v < hi for lo, hi in IMAGE)


def _resolve(bv, d, lorel):
    """Base tags of one access -> resolved targets: ('abs', addr) | ('absI', addr) | ('sym', s, off) |
    ('symI', s) | ('ptee', g, off) | ('pteeI', g) | ('unk', kind)."""
    if lorel and lorel[0][1] not in B.TNAME:
        return [("sym", lorel[0][1], lorel[0][2] + (d or 0))]
    out = set()
    for t in bv:
        k = t[0]
        if k == "C" and d is not None:
            a = (t[1] + d) & 0xffffffff
            out.add(("abs", a) if DRAM[0] <= a < DRAM[1] else ("unk", "const"))
        elif k == "G":
            out.add(("absI", t[1]))
        elif k == "FO" and d is not None:
            out.add(("sym", t[1], t[2] + d))
        elif k in ("FI", "F"):
            out.add(("symI", t[1]))
        elif k == "GP" and d is not None:
            out.add(("ptee", str(t[1]), d))
        elif k == "GPO" and d is not None:
            out.add(("ptee", str(t[1]), t[2] + d))
        elif k == "GPI":
            out.add(("pteeI", str(t[1])))
        elif k in ("SP", "A", "AK", "P", "PI", "S", "SI", "LK", "CP", "H"):
            continue
        else:
            out.add(("unk", k))
    return sorted(out, key=str)


def gw_hook(emit, pc, op, mn, bv, d, lorel, sv):
    w = WIDTH.get(mn)
    if w is None or emit is None:
        return
    tg = _resolve(bv, d, lorel)
    if not tg:
        return
    kw = dict(op=op, w=w, tgt=[list(map(lambda x: x if not isinstance(x, int) else x, t)) for t in tg])
    if op == "W":
        mask = (1 << (8 * w)) - 1
        vals = sorted({t[1] & mask for t in sv if t[0] == "C"})
        kw["vals"] = vals
        kw["nonconst"] = any(t[0] != "C" for t in sv)
        kw["vt"] = sorted(B._tagstr(t) for t in sv if t[0] in ADDR_TAGS or (t[0] == "C" and _is_addr_const(t[1])))
    emit("GW", pc, **kw)


def _enable():
    B.RWMODE = True
    B.GWMODE = True
    B.GW_HOOK = gw_hook


def _compact(ev, mode):
    """Keep only what the screens need, per function."""
    F = collections.defaultdict(lambda: dict(calls=[], gw=[], esc=[]))
    for e in ev:
        f = e["func"] if mode == "rom" else f"{e['member']}|{e['func']}"
        k = e["kind"]
        if k == "GW":
            F[f]["gw"].append([e["op"], e["w"], e["tgt"], e.get("vals"), e.get("nonconst", False), e.get("vt", []),
                               e["pc"]])
        elif k in ("JAL", "CALL", "DIRECT", "RW-OPAQUE", "CALL-INDEXED"):
            args = {r: [t for t in a["tags"] if not t.startswith("LK:")] for r, a in e["args"].items()}
            tgt = (e.get("target") if k == "JAL" else f"{e['table']}+{e['slot']}" if k == "CALL"
                   else e["callee"] + (f"+{e['addend']}" if e.get("addend") else "") if k == "DIRECT"
                   else ",".join(e.get("tables", [])) if k == "CALL-INDEXED" else "opaque")
            F[f]["calls"].append([k, tgt, bool(e.get("tail")), args, e["pc"]])
        elif k == "RET":
            F[f]["esc"].append(["ret", e.get("a0", []), e["pc"]])
        elif k in ("SLOT-READ", "SLOT-READ-INDEXED", "SLOT-WRITE", "SLOT-WRITE-INDEXED"):
            F[f].setdefault("slots", []).append([k, e.get("table"), e.get("slot"), e.get("value", []), e["pc"]])
        elif k == "UNREACHED":
            F[f]["unreached"] = e["count"]
    return F


def scan_rom(elf, out):
    _enable()
    streams, starts, names = B.rom_streams(elf)
    words = B.rom_words(elf)
    wl = sorted(words)
    ev = []
    for s in streams:
        lo, hi = s["ins"][0][0], s["ins"][-1][0] + 4
        jt = set(wl[bisect.bisect_left(wl, lo):bisect.bisect_left(wl, hi)]) | B.code_consts(s["ins"], lo, hi)
        B.run_stream(s["name"], s["ins"], {s["start"]: s["name"]}, ev, "rom", jt=jt)
    # code-formed addresses (any function) and data words, for address-taken and escape checks
    formed = collections.defaultdict(list)
    for s in streams:
        for a in B.code_consts(s["ins"], 0x40000000, 0x40060000):
            formed[hex(a)].append(s["name"])
        for a in B.code_consts(s["ins"], DRAM[0], DRAM[1]):
            formed[hex(a)].append(s["name"])
    dwords = data_words(elf)
    json.dump(dict(schema="bt-screen2-rom/1", elf=os.path.basename(elf), elf_sha256=_sha(elf),
                   functions=_compact(ev, "rom"), func_addr={n: hex(a) for a, n in names.items()},
                   code_words={hex(v): w for v, w in words.items()}, data_words=dwords,
                   formed={k: sorted(set(v)) for k, v in formed.items()}, sections=sections(elf),
                   data_symbols=data_symbols(elf)), open(out, "w"), sort_keys=True)


def _sha(p):
    return subprocess.run(["sha256sum", p], capture_output=True, text=True).stdout.split()[0]


def data_words(elf):
    """DRAM-range 32-bit words (any byte offset) in every ROM section with contents: hex value -> sites."""
    seg = subprocess.run([B.tool("objdump"), "-s", elf], capture_output=True, text=True, check=True).stdout
    sec, runs = None, collections.defaultdict(list)
    for line in seg.splitlines():
        if line.startswith("Contents of section"):
            sec = line.split()[-1].rstrip(":")
            continue
        p = line.split()
        if len(p) >= 2 and re.fullmatch(r"[0-9a-f]{8}", p[0]):
            runs[sec].append((int(p[0], 16), bytes.fromhex("".join(w for w in p[1:5] if re.fullmatch(r"[0-9a-f]+", w)))))
    out = collections.defaultdict(list)
    for s, parts in runs.items():
        parts.sort()
        blob, base = b"", None
        chunks = []
        for a, b in parts:
            if base is not None and a == base + len(blob):
                blob += b
            else:
                if blob:
                    chunks.append((base, blob))
                base, blob = a, b
        if blob:
            chunks.append((base, blob))
        for base, blob in chunks:
            for k in range(0, len(blob) - 3):
                v = int.from_bytes(blob[k:k + 4], "little")
                if DRAM[0] <= v < DRAM[1]:
                    out[hex(v)].append(f"{s}@{hex(base + k)}")
    return dict(out)


def sections(elf):
    """name -> [addr, size, type, contents hex or None] for every DRAM section."""
    txt = subprocess.run([B.tool("readelf"), "-SW", elf], capture_output=True, text=True, check=True).stdout
    out = {}
    for line in txt.splitlines():
        m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]{8})\s+[0-9a-f]+\s+([0-9a-f]+)", line)
        if m and DRAM[0] <= int(m.group(3), 16) < DRAM[1] and int(m.group(4), 16):
            name, typ, a, size = m.group(1), m.group(2), int(m.group(3), 16), int(m.group(4), 16)
            data = None
            if typ == "PROGBITS":
                dump = subprocess.run([B.tool("objcopy"), "-O", "binary", f"--only-section={name}", elf, "/dev/stdout"],
                                      capture_output=True, check=True).stdout
                data = dump[:size].hex()
            out[name] = [hex(a), size, typ, data]
    return out


def data_symbols(elf):
    nm = subprocess.run([B.tool("nm"), "-S", "-n", elf], capture_output=True, text=True, check=True).stdout
    out = []
    for l in nm.splitlines():
        p = l.split()
        if len(p) >= 3 and re.fullmatch(r"[0-9a-f]{8}", p[0]) and DRAM[0] <= int(p[0], 16) < DRAM[1]:
            size = int(p[1], 16) if len(p) == 4 else None
            out.append([p[0], size, p[-1]])
    return out


def scan_flash(out, ar):
    _enable()
    txt = subprocess.run([B.tool("objdump"), "-dr", ar], capture_output=True, text=True, check=True).stdout
    jts = B.flash_jumptargets(ar)
    ev = []
    for s in B.parse_listing(txt, "flash"):
        if "text" not in s["section"] and "iram" not in s["section"]:
            continue
        e0 = len(ev)
        B.run_stream(s["name"], s["ins"], s["entries"] or {0: s["section"]}, ev, "flash",
                     faddr=B._flash_faddr(s), jt=jts.get((s["member"], s["section"]), set()))
        for e in ev[e0:]:
            e["member"] = s["member"]
    json.dump(dict(schema="bt-screen2-flash/1", archive=os.path.basename(ar), sha256=_sha(ar),
                   functions=_compact(ev, "flash"), relocs=relocs(ar), defined=defined(ar)),
              open(out, "w"), sort_keys=True)


def relocs(ar):
    """Every relocation of the archive: [member, section, type, symbol, addend]."""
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
        if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and f[2].startswith("R_RISCV_") \
                and f[2] not in ("R_RISCV_RELAX", "R_RISCV_ALIGN"):
            add = int(f[6], 16) * (1 if f[5] == "+" else -1) if len(f) >= 7 and f[5] in "+-" else 0
            out.append([member, sec, f[2], f[4], add])
    return out


def defined(ar):
    """member -> {symbol: [type, section index or UND]} (functions and objects)."""
    txt = subprocess.run([B.tool("readelf"), "-sW", ar], capture_output=True, text=True, check=True).stdout
    out, member = collections.defaultdict(dict), None
    for line in txt.splitlines():
        m = re.match(r"^File: .*\((.*)\)$", line)
        if m:
            member = m.group(1)
            continue
        f = line.split()
        if len(f) >= 8 and f[0].endswith(":") and f[3] in ("FUNC", "OBJECT") and f[6] != "UND":
            out[member][f[7]] = [f[3], f[4], int(f[2], 0)]
    return out


if __name__ == "__main__":
    import btscreen2_build as BB  # noqa: E402
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "scan-rom":
        scan_rom(sys.argv[2], sys.argv[3])
    elif c == "scan-flash":
        scan_flash(sys.argv[2], sys.argv[3])
    elif c == "build":
        BB.build(sys.argv[2], sys.argv[3])
    elif c == "publish":
        BB.publish(sys.argv[2], sys.argv[3])
    elif c == "selftest":
        BB.selftest()
    else:
        print(__doc__)
        sys.exit(2)
