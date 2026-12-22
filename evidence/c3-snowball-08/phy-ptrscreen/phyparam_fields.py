#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Writer census of phy_param and chip7_phy_init_ctrl with stored values, and the fields the screened
libphy bodies read through their pointer arguments (phy-ptrscreen, 2026-12-22).

Step 1 of the libphy pointer-field screen (README.md). The writer census is the reviewed callee-summary
analysis (../libphy/desk/phyparam_summaries.py, review 64, PROOF-phyparam-summaries.md) with one
addition: each store row also records the value it stores. A value is exact when every abstract atom
of the stored register is a constant (li, the zero register, lui, constant addi chains); anything
else (a load, arithmetic on a load, a callee result, an incoming argument the analysis has as unknown)
is unconstrained. The PHY init-data and calibration loaders store loaded values, so the fields they
write are unconstrained, as the PHY-namespace ruling (2026-12-18) requires.

Per object and byte:
- the start value (phy_param: its .data bytes in phy_init.o, no relocations; chip7_phy_init_ctrl:
  .bss, zero);
- every store row that can cover the byte: exact range, a lower bound (P + non-negative index:
  every byte at or above it, any byte lane of the value), or unknown (every byte);
- memcpy/memset hand summaries with P as destination (the tool's EXTERNAL table): the copied
  bytes are unconstrained; memset's are its fill byte when the fill is a constant;
- any retain, open, stack, recursion or indirect-jump row makes every byte unconstrained (the
  object's address could reach memory or code the analysis does not follow).
A byte's set is exact when every covering writer stores a constant, else unconstrained (with the
writers named). Stores the reviewed file (../libphy/desk/phyparam_reviewed.json) puts outside the
domain (bodies with approved terminal dispositions, an arm the only caller never takes) are left
out; txcal_gain_check's reviewed rows keep their hand range (bytes 14..145), rfcal_pwrctrl's theirs
(bytes >= 370).

chip7_phy_init_ctrl is tracked by the same analysis with that object as the seed (OBJ), the
phy_param_rom channel switched off (it holds &phy_param only).

Step 1b: for every (body, address register) of ../phy-argscreen/ptr_fields.json, the body's own
loads through the incoming pointer (the same analysis, the register seeded as pointer + 0): offset
(exact, lower bound or unknown) and width.

    . $IDF_PATH/export.sh
    objdump -d esp32c3_rev{3,101}_rom.elf > revN.dis      (not committed)
    python3 -I phyparam_fields.py --rev 3 --rom-dis rev3.dis --rom-elf .../esp32c3_rev3_rom.elf \
        --ld .../esp32c3.rom.ld --ld .../esp32c3.rom.eco3.ld ... --json fields-rev3.json libphy.a libbtbb.a
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "libphy" / "desk"))
import phyparam_summaries as ps  # noqa: E402

OBJECTS = {"phy_param": 844, "chip7_phy_init_ctrl": 42}
# phyparam_reviewed.json rows whose stores are outside the domain (their "why" there): left out
REVIEWED_OUT = ("chan14_mic_enable+0x8", "phy_11p_set+0x1a", "phy_set_rate+0xde", "phy_set_rate_xiaomi+0x11a",
                "phy_rfcal_data_sub+0x68")
REVIEWED_RANGE = {k: (14, 145) for k in ("txcal_gain_check+0x94", "txcal_gain_check+0xa0", "txcal_gain_check+0xaa",
                                         "txcal_gain_check+0xb6", "txcal_gain_check+0xd8", "txcal_gain_check+0xe4",
                                         "txcal_gain_check+0xf0")}
# rfcal_pwrctrl: a4 + [0, 127] with a4 >= P+370 in every context (PROOF-phyparam-summaries.md §3; the
# reviewed rows' ctx_floor)
REVIEWED_RANGE.update({"rfcal_pwrctrl+0x190": ("ge", 370), "rfcal_pwrctrl+0x1e6": ("ge", 370)})
ESCAPES = ("retain", "open", "stack", "recursion", "indirect-jump")


def consts(val, width):
    """The exact values VAL (atoms) can store in WIDTH bytes, or None when one is not a constant."""
    if not val or any(x[0] != "K" for x in val):
        return None
    return sorted({x[1] & ((1 << (8 * width)) - 1) for x in val})


class Census(ps.Program):
    """phyparam_summaries.Program recording each store row's value and each P load (loads mode)."""

    def __init__(self, a, obj, loads_of=None):
        ps.OBJ = obj
        super().__init__(a)
        self.obj = obj
        if obj != "phy_param":
            self.slot = None     # the ROM word phy_param_rom holds &phy_param, never this object
            for f in self.funcs.values():
                for i in f["ins"]:
                    i["rel"] = [(t, nm + "@off" if nm == "phy_param_rom" else nm, ad) for t, nm, ad in i["rel"]]
        self.writes = []         # (function key, address, op, range, values or None, kind)
        self.loads = []          # (function key, address, range, width)
        self.loads_of = loads_of

    def store(self, key, rows, i, op, addrs, val, pval, stk, regs, base, d, lo12=None):
        for x in addrs:
            if x[0] == "P":
                k = x[1]
                rng = "unknown" if k is None else (("ge", k[1]) if isinstance(k, tuple) else (k, k + ps.W[op] - 1))
                self.writes.append((key, i["ad"], op, rng, consts(val, ps.W[op]), "store"))
        return super().store(key, rows, i, op, addrs, val, pval, stk, regs, base, d, lo12)

    def apply_external(self, ext, regs, stk, spd, argp):
        if ext["writes"] is not None:
            n = regs.get("a2", frozenset())
            nk = [x[1] for x in n] if n and all(x[0] == "K" for x in n) else None
            fill = None
            if ext["copies_from"] is None:      # memset(dst, c, n): the fill byte
                fill = consts(regs.get("a1", frozenset()), 1)
            for x in regs.get(ext["writes"], frozenset()):
                if x[0] != "P":
                    continue
                k = x[1]
                if k is None:
                    rng = "unknown"
                elif isinstance(k, tuple) or nk is None:
                    rng = ("ge", k[1] if isinstance(k, tuple) else k)
                else:
                    rng = (k, k + max(nk) - 1) if max(nk) else None
                if rng is not None:
                    self.writes.append((self._cur, -1, "memset" if ext["copies_from"] is None else "memcpy",
                                        rng, fill, "external"))
        return super().apply_external(ext, regs, stk, spd, argp)

    def do_call(self, key, rows, i, targets, why, regs, stk):
        self._cur = (key, i["ad"])
        f = self.funcs[key]
        if f["kind"] == "ram" and getattr(self, "want", None):
            off = i["ad"] - f["ins"][0]["ad"]
            for o in (off, off - 4):
                if (f["name"], o) in self.want:
                    for r in ps.ARGS:
                        for x in regs.get(r, frozenset()):
                            if x[0] == "P":
                                self.captured.setdefault((f["name"], o, r), set()).add(x[1])
        return super().do_call(key, rows, i, targets, why, regs, stk)

    def transfer(self, i, regs, stk, rows, lo12, key):
        if self.loads_of is not None and key == self.loads_of and i["op"] in ps.LOADS:
            import re
            a = i["a"]
            mem = re.match(r"(-?\d+)\((\w+)\)$", a[1]) if len(a) == 2 else None
            if mem and not lo12:
                for x in self.addr_atoms(regs.get(mem.group(2), frozenset()), int(mem.group(1)), None):
                    if x[0] == "P":
                        k = x[1]
                        rng = "unknown" if k is None else (("ge", k[1]) if isinstance(k, tuple) else (k, k))
                        self.loads.append((key, i["ad"], rng, ps.LOADS[i["op"]]))
        return super().transfer(i, regs, stk, rows, lo12, key)


def run_census(a, obj, want=()):
    pg = Census(a, obj)
    pg.want, pg.captured = set(want), {}
    roots = []
    for key in list(pg.funcs):
        pg.analyse(key, ())
        if key in pg.seeded:
            roots.append(key)
    pg.mode = "summary"
    pg.memo.clear(); pg.partial.clear(); pg.rows.clear(); pg.trows = []
    for key in roots:
        pg.analyse(key, ())
    escapes = sorted({(ps.fname(mk[0]), r[0], r[1], r[2]) for mk, rows in pg.rows.items() for r in rows
                      if r[0] in ESCAPES})
    return pg, roots, escapes


def runs(table):
    """Byte table as runs of equal entries: [{"bytes": [first, last], "values" | "unconstrained": ...}]."""
    out = []
    for b, e in enumerate(table):
        if out and out[-1]["bytes"][1] == b - 1 and {k: v for k, v in out[-1].items() if k != "bytes"} == e:
            out[-1]["bytes"][1] = b
        else:
            out.append({"bytes": [b, b], **e})
    return out


def unrun(rs):
    return [{k: v for k, v in r.items() if k != "bytes"} for r in rs for _ in range(r["bytes"][0], r["bytes"][1] + 1)]


def site_key(fkey, ad):
    return f"{fkey[2]}+{hex(ad)}" if fkey[0] == "ram" else f"rom {fkey[2]}@{hex(ad)}"


def byte_table(pg, escapes, obj, init):
    """Per byte: {"values": [...]} exact, or {"unconstrained": [writer, ...]}."""
    size = OBJECTS[obj]
    writes = {}
    for fkey, ad, op, rng, vals, kind in pg.writes:
        sk = site_key(fkey, ad) if ad >= 0 else f"{ps.fname(fkey[0])}@{hex(fkey[1])} {op}"
        if obj == "phy_param" and sk in REVIEWED_OUT:
            continue
        if obj == "phy_param" and sk in REVIEWED_RANGE:
            rng = REVIEWED_RANGE[sk]
        writes.setdefault((sk, op, str(rng)), (sk, op, rng, tuple(vals) if vals is not None else None, ps.fname(fkey)))
    out = []
    for b in range(size):
        vals, why = {init[b]}, []
        if escapes:
            why = [f"escape row {escapes[0]}"]
        for sk, op, rng, v, fn in writes.values():
            w = {"sb": 1, "sh": 2, "sw": 4}.get(op, 1)
            if rng == "unknown":
                lanes = range(w)
            elif rng[0] == "ge":
                if b < rng[1]:
                    continue
                lanes = range(w)
            else:
                if not rng[0] <= b <= rng[1]:
                    continue
                lanes = [b - rng[0]] if op in ("sb", "sh", "sw") else [0]
            if v is None:
                why.append(f"{sk} ({op}, {'non-constant value' if op in ('sb', 'sh', 'sw') else 'copied bytes'})")
                continue
            for c in v:
                for lane in lanes:
                    vals.add((c >> (8 * lane)) & 0xFF)
        out.append({"unconstrained": sorted(set(why))} if why else {"values": sorted(vals)})
    return out, sorted(writes.values(), key=lambda w: (w[0], w[1], str(w[2])))


def body_loads(a, rows):
    """{body: {aK: [(range, width), ...]}} from the body's own loads through its incoming aK."""
    out = {}
    pg = None
    for body, regs in sorted(rows.items()):
        for reg in sorted(regs):
            pg = Census(a, "__ptrarg__", loads_of=None) if pg is None else pg
            keys = [k for k in pg.funcs if k[0] == "ram" and k[2] == body]
            if not keys:
                out.setdefault(body, {})[reg] = {"error": "no body"}
                continue
            pg.loads_of = keys[0]
            pg.loads = []
            pg.memo.clear(); pg.partial.clear(); pg.rows.clear()
            pg.mode = "summary"
            pg.analyse(keys[0], ((reg, frozenset({("P", 0)})),))
            got = sorted({(str(r) if not isinstance(r, tuple) else (f"ge {r[1]}" if r[0] == "ge" else f"{r[0]}"), w)
                          for _, _, r, w in pg.loads})
            out.setdefault(body, {})[reg] = [{"offset": o, "width": w} for o, w in got]
    return out


class Frames(ps.Program):
    """Step 2: the caller's frame at a call site that passes a stack address. The tool's stack-slot model
    (word stores keep their atoms) with two additions that only widen: a byte or halfword store makes the
    words it overlaps unknown, and a call that receives a stack address makes every slot at or above that
    address unknown afterwards (the callee may write the caller's object)."""

    def __init__(self, a, want):
        ps.OBJ = "__none__"
        super().__init__(a)
        self.slot = None
        for f in self.funcs.values():
            for i in f["ins"]:
                i["rel"] = [(t, nm + "@off" if nm == "phy_param_rom" else nm, ad) for t, nm, ad in i["rel"]]
        self.want = want         # {(function name, function-relative call offset)}
        self.seen = {}           # (name, offset) -> [(regs, stk), ...]

    def store(self, key, rows, i, op, addrs, val, pval, stk, regs, base, d, lo12=None):
        out = super().store(key, rows, i, op, addrs, val, pval, stk, regs, base, d, lo12)
        for x in addrs:
            if x[0] == "SP" and op != "sw":
                for s_ in range(x[1] - 3, x[1] + ps.W[op]):
                    if s_ in stk:
                        stk[s_] = ps.UNK
                stk[x[1] - (x[1] % 4)] = ps.UNK
            elif x[0] == "SP" and len(addrs) > 1:
                stk[x[1]] = ps.UNK
            elif x[0] not in ("SP", "P", "S", "K", "TS"):
                # a store through an unknown address could land in this frame: every slot unknown
                for s_ in list(stk):
                    stk[s_] = ps.UNK
        return out

    def do_call(self, key, rows, i, targets, why, regs, stk):
        f = self.funcs[key]
        off = i["ad"] - f["ins"][0]["ad"]
        for o in (off, off - 4):
            if (f["name"], o) in self.want:
                self.seen.setdefault((f["name"], o), []).append(({r: v for r, v in regs.items()}, dict(stk)))
        ret = super().do_call(key, rows, i, targets, why, regs, stk)
        low = [x[1] for r in ps.ARGS for x in regs.get(r, frozenset()) if x[0] == "SP"]
        if low:
            for s_ in list(stk):
                if s_ >= min(low) - 3:
                    stk[s_] = ps.UNK
        return ret


def frame_bytes(regs, stk, reg, offsets):
    """For the stack address in REG at the call: {byte offset from the pointer: value set or None}.
    None: unknown, a slot never written on some path (an uninitialised out-buffer: unconstrained fill,
    ruling 2026-12-22) or a non-constant word."""
    sps = {x[1] for x in regs.get(reg, frozenset()) if x[0] == "SP"}
    if len(sps) != 1 or len(regs.get(reg, ())) != 1:
        return None
    d = sps.pop()
    out = {}
    for o in offsets:
        b = d + o
        if b >= 0:
            out[o] = None        # the caller's incoming stack arguments: not this frame
            continue
        slots = [s_ for s_ in stk if s_ <= b < s_ + 4]
        if len(slots) != 1:
            out[o] = None
            continue
        v = stk[slots[0]]
        if not v or any(x[0] != "K" for x in v):
            out[o] = None
            continue
        out[o] = sorted({(x[1] >> (8 * (b - slots[0]))) & 0xFF for x in v})
    return out, d


def read_offsets(loads, d):
    """The byte offsets (from the pointer) a body's loads can touch; indexed or unknown loads reach to the
    top of the caller's frame (entry sp), which bounds a stack object."""
    offs = set()
    for ld in loads:
        o, w = ld["offset"], ld["width"]
        if o.startswith("ge") or o == "unknown":
            lo = int(o.split()[1]) if o.startswith("ge") else 0
            offs |= set(range(lo, max(lo, -d)))
            if o == "unknown":
                return None
        else:
            offs |= set(range(int(o), int(o) + w))
    return sorted(offs)


def caller_slots(a, loads, ptr_fields, table):
    """{body: {aK: [site rows]}} for every stack target of a body that loads through the pointer."""
    want, rows = set(), []
    for body, regs in ptr_fields.items():
        for reg, v in regs.items():
            if "stack" not in v["passed"] or not loads.get(body, {}).get(reg):
                continue
            k = int(reg[1:])
            for s_ in table[body]["sites"]:
                if any(str(t[k]) == "addr:stack" for t in s_["tuples"]):
                    rows.append((body, reg, s_))
                    if not s_.get("via"):
                        want.add((s_["caller"], s_["offset"]))
    pg = Frames(a, want)
    for key, f in list(pg.funcs.items()):
        if key[0] == "ram" and any(f["name"] == w[0] for w in want):
            pg.analyse(key, ())
    out = {}
    for body, reg, s_ in rows:
        row = {"caller": s_["caller"], "offset": s_["offset"]}
        if s_.get("via"):
            row["bytes"] = "unconstrained"
            row["why"] = (f"pass-through ({s_['via']}): the intermediate body's own stores and callees are not "
                          "followed")
        else:
            states = pg.seen.get((s_["caller"], s_["offset"]))
            if not states:
                row["bytes"], row["why"] = "unconstrained", "call site not reached by the frame analysis"
            else:
                merged, why = {}, None
                for regs, stk in states:
                    got = frame_bytes(regs, stk, reg, [0])
                    if got is None:
                        why = "the register holds more than one stack address"
                        break
                    offs = read_offsets(loads[body][reg], got[1])
                    if offs is None:
                        why = "the body loads at an unknown offset"
                        break
                    fb, d = frame_bytes(regs, stk, reg, offs)
                    row["frame_offset"] = d
                    for o, v in fb.items():
                        merged[o] = None if v is None or merged.get(o, []) is None else sorted(set(merged.get(o, [])) | set(v))
                if why:
                    row["bytes"], row["why"] = "unconstrained", why
                else:
                    exact = {str(o): v for o, v in sorted(merged.items()) if v is not None}
                    row["bytes"] = exact or "unconstrained"
                    row["unconstrained_offsets"] = [o for o, v in sorted(merged.items()) if v is None]
                    if not exact:
                        row["why"] = ("every byte the body reads is written by a callee, non-constant, or "
                                      "never written before the call (uninitialised out-buffer)")
        out.setdefault(body, {}).setdefault(reg, []).append(row)
    return out


def object_target(obj_table, size, k, loads):
    """{offset from the pointer: exact byte set or None} for a pointer at object byte K (an int, ("ge", m)
    or None), over the bytes the body's LOADS can touch."""
    out = {}
    for ld in loads:
        o, w = ld["offset"], ld["width"]
        if not isinstance(k, int) or o == "unknown":
            return None          # an unknown pointer or offset: any byte of the object
        if o.startswith("ge"):
            offs = range(int(o.split()[1]), size - k)
        else:
            offs = range(int(o), int(o) + w)
        for x in offs:
            b = k + x
            v = obj_table[b].get("values") if 0 <= b < size else None
            out[x] = None if v is None or out.get(x, []) is None else sorted(set(out.get(x, [])) | set(v))
    return out


def screen_rows(result, pf, table, captured):
    """Per (body, register): every target the call sites pass with the byte sets the body's loads read,
    and the merged condition (per offset: the union over targets; None when any target leaves it open)."""
    objs = result["objects"]
    rows = {}
    for body, regs in sorted(pf.items()):
        for reg, v in sorted(regs.items()):
            loads = result["body_loads"].get(body, {}).get(reg) or []
            k = int(reg[1:])
            targets = []
            if not loads:
                rows.setdefault(body, {})[reg] = {"targets": [], "merged": {}, "why": "the body never loads through it"}
                continue
            for s_ in table[body]["sites"]:
                for t in s_["tuples"]:
                    ident = str(t[k])
                    if not ident.startswith("addr:") or ident == "addr:stack":
                        continue
                    name = ident[5:].split("+")[0]
                    obj = "chip7_phy_init_ctrl" if name == "chip7_phy_init_ctrl" else "phy_param"
                    ks = captured.get(obj, {}).get((s_["caller"], s_["offset"], reg))
                    if not ks:
                        targets.append({"site": f"{s_['caller']}+{s_['offset']}", "label": ident, "object": obj,
                                        "at": None, "bytes": None, "why": "address not resolved at the call"})
                        continue
                    for kk in sorted(ks, key=str):
                        got = object_target(unrun(objs[obj]["bytes"]), OBJECTS[obj], kk, loads)
                        targets.append({"site": f"{s_['caller']}+{s_['offset']}", "label": ident, "object": obj,
                                        "at": kk if isinstance(kk, int) else str(kk),
                                        "bytes": None if got is None or all(x is None for x in got.values())
                                        else {str(o): x for o, x in sorted(got.items())}})
            for row in result["stack_slots"].get(body, {}).get(reg, []):
                b = row["bytes"]
                targets.append({"site": f"{row['caller']}+{row['offset']}", "label": "addr:stack", "object": "stack",
                                "at": row.get("frame_offset"),
                                "bytes": None if isinstance(b, str) else
                                {**b, **{str(o): None for o in row.get("unconstrained_offsets", [])}}})
            merged = {}
            if targets and all(t["bytes"] is not None for t in targets):
                offs = set.intersection(*[set(t["bytes"]) for t in targets])
                for o in sorted(offs, key=int):
                    sets = [t["bytes"][o] for t in targets]
                    if all(x is not None for x in sets):
                        merged[o] = sorted(set().union(*map(set, sets)))
            rows.setdefault(body, {})[reg] = {"targets": targets, "merged": merged}
    return rows


def screen_table(screen, free):
    """The tracked screen table: the (body, register) rows with at least one exact byte. A register the
    out-parameter ruling frees (ptr_fields.json "free") is never screened, whatever the census says."""
    bodies = {}
    for body, regs in sorted(screen.items()):
        for reg, r in sorted(regs.items()):
            if not r["merged"] or (body, reg) in free:
                continue
            ext = [(-t["at"] if t["object"] == "stack" else OBJECTS[t["object"]] - t["at"]) for t in r["targets"]
                   if isinstance(t["at"], int)]
            bodies.setdefault(body, {})[reg] = {
                "offsets": r["merged"],
                "span": max(min(ext) if ext else 0, max(int(o) for o in r["merged"]) + 1),
                "sites": sorted({t["site"] for t in r["targets"]}),
                "why": "every call site's object holds these byte values at entry (phyparam_fields.py; "
                       "evidence/c3-snowball-08/phy-ptrscreen)"}
    return {"about": "libphy pointer-field screen (phy-ptrscreen, 2026-12-22): per screened body and address "
                     "register, the byte offsets from the pointer whose entry value every default-build call site "
                     "fixes, with the values. targets._phy_stub_domain attaches label_realize 'ptrfield' conditions; "
                     "span bounds the object (an address in [p, p+span) handed to a callee ends the check). "
                     "Generated by evidence/c3-snowball-08/phy-ptrscreen/phyparam_fields.py --table.",
            "bodies": bodies}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="-")
    ap.add_argument("--rom-dis"); ap.add_argument("--rom-elf")
    ap.add_argument("--ld", action="append")
    ap.add_argument("--targets", default="230,239")
    ap.add_argument("--ptr-fields", default=str(HERE.parent / "phy-argscreen" / "ptr_fields.json"))
    ap.add_argument("--json", required=True)
    ap.add_argument("--table", help="write the screen table (oracle/rv32/phy_ptr_fields.json)")
    ap.add_argument("objs", nargs="+")
    a = ap.parse_args()
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        lib = next(p for p in a.objs if p.endswith("libphy.a"))
        subprocess.run(["riscv32-esp-elf-ar", "x", lib, "phy_init.o"], cwd=d, check=True)
        subprocess.run(["riscv32-esp-elf-objcopy", "-O", "binary", "--only-section=.data.phy_param",
                               f"{d}/phy_init.o", f"{d}/pp.bin"], check=True)
        init_pp = Path(d, "pp.bin").read_bytes()
    assert len(init_pp) == 844, len(init_pp)
    inits = {"phy_param": init_pp, "chip7_phy_init_ctrl": bytes(42)}
    result = {"rev": a.rev, "objects": {}}
    rows = {b: [k for k, v in r.items() if v["field_screen"].startswith("needs")]
            for b, r in json.loads(Path(a.ptr_fields).read_text()).items()}
    table = json.loads((HERE.parents[2] / "oracle/rv32/phy_caller_args.json").read_text())["bodies"]
    want = {(s_["caller"], s_["offset"]) for b, regs in rows.items() for s_ in table[b]["sites"] if regs}
    captured = {}
    for obj in OBJECTS:
        pg, roots, escapes = run_census(a, obj, want)
        captured[obj] = pg.captured
        btab, writes = byte_table(pg, escapes, obj, inits[obj])
        result["objects"][obj] = {
            "roots": len(roots), "escape_rows": [list(map(str, e)) for e in escapes],
            "writers": [{"site": w[0], "op": w[1], "range": w[2] if isinstance(w[2], str) else list(w[2]),
                         "values": list(w[3]) if w[3] is not None else None, "function": w[4]} for w in writes],
            "bytes": runs(btab),
        }
        exact = sum(1 for b in btab if "values" in b)
        print(f"{obj}: {len(roots)} roots, {len(writes)} writer rows, {len(escapes)} escape rows; "
              f"{exact} of {len(btab)} bytes exact", file=sys.stderr)
    result["body_loads"] = body_loads(a, {b: r for b, r in rows.items() if r})
    pf = {b: {k: v for k, v in r.items() if k in rows.get(b, [])} for b, r in
          json.loads(Path(a.ptr_fields).read_text()).items()}
    result["stack_slots"] = caller_slots(a, result["body_loads"], pf, table)
    result["screen"] = screen_rows(result, pf, table, captured)
    for body, regs in sorted(result["screen"].items()):
        for reg, r in sorted(regs.items()):
            if r["merged"]:
                print(f"constrained: {body} {reg} {r['merged']}", file=sys.stderr)
    Path(a.json).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    if a.table:
        free = {(b, k) for b, r in json.loads(Path(a.ptr_fields).read_text()).items() for k, v in r.items()
                if v["field_screen"].startswith("free")}
        Path(a.table).write_text(json.dumps(screen_table(result["screen"], free), indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
