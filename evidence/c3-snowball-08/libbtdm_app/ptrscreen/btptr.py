#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libbtdm_app pointer-argument census (bt-ptrscreen, 2026-12-22): how each body uses its incoming
argument registers, and what the callers' stack objects hold at the call.

The BT counterpart of ../../phy-ptrscreen/phyparam_fields.py. One forward dataflow over a function's CFG
(instruction lists from ../slots/btslots.py's parsers: flash `objdump -dr` with relocations, ROM
`objdump -d`), with
  registers  may-sets of tags: ('C', v) constant; ('E', k, o) entry a<k> plus o; ('EI', k) entry a<k> plus
             an unknown amount; ('S', o) the stack address entry-sp + o; ('SI',) a stack address at an unknown
             offset; ('F', sym, add) a flash symbol address (HI20/LO12 or PCREL relocations); ('X',) other.
             More than CAP constants fold into X.
  stack      per byte offset from the entry sp, a may-set of byte descriptors: ('b', v) a constant byte, or
             ('w', tags, i) byte i of a stored word with non-constant tags (so a spilled pointer reloads with
             its tags). A missing offset is unknown (never written on some path, or widened).
The stack model widens, never guesses:
  - a store through a base that may be a stack address at an unknown offset (SI), or through any
    non-stack base once a stack address has escaped (stored to non-stack memory), forgets the whole frame;
  - a call that receives a stack address in a0..a7 forgets every byte at or above the lowest such address
    (the callee may write the object and anything above it); once a stack address has escaped, any call
    forgets the whole frame;
  - joins keep a byte only where both paths know it (union of the may-sets), and a register's sets are
    unioned.
Calls clobber ra, t0..t6 and a0..a7 (ABI); s0..s11 and the frame survive (subject to the rules above).

Two uses:
  body mode    per incoming a<k>: the loads through it (offset or 'unknown', width), the stores through it,
               whether it is passed to a callee (a0..a7 at a call or tail call), returned, stored to non-stack
               memory (escape), or lost (stored to a stack location the model cannot name). Copies through
               register moves, addi, and stack spills are followed.
  caller mode  at each call instruction: every argument register's tags and, for each stack address among
               them, the frame bytes from it upwards (the object the callee sees).

usage (build host; IDF_PATH set, cross binutils on PATH):
  btptr.py uses ARCHIVE OUT_JSON                  body mode over every libbtdm_app.a function
  btptr.py frames ARCHIVE ROM3 ROM101 SITES OUT   caller mode at the listed sites (SITES: [[scan, caller, pc]])
  btptr.py selftest
"""
import bisect, collections, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "slots"))
sys.path.insert(0, HERE)
import btslots as B  # noqa: E402

CAP = 16
BUDGET = int(os.environ.get("BTPTR_BUDGET", "400000"))   # worklist steps per function; past it the result fails closed
X = ("X",)
ARGS = [f"a{i}" for i in range(8)]
CLOBBER = ["ra"] + [f"t{i}" for i in range(7)] + ARGS
LOADS = {"lw": (4, False), "lh": (2, True), "lhu": (2, False), "lb": (1, True), "lbu": (1, False), "flw": (4, False)}
STORES = {"sw": 4, "sh": 2, "sb": 1, "fsw": 4}
BR1 = {"beqz", "bnez", "blez", "bgez", "bltz", "bgtz"}
BR2 = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "bgt", "ble", "bgtu", "bleu"}
NOWRITE = {"fence", "fence.i", "ecall", "ebreak", "nop", "wfi", "mret", "unimp", "c.nop", ".insn", ".short", "csrw",
           "csrs", "csrc", "csrwi", "csrsi", "csrci", "section", "format"}
# A-MASK (accepted 2026-12-21): a value masked to 16 bits or fewer is no longer a pointer
SCALAR_OPS = {"slt", "sltu", "slti", "sltiu", "seqz", "snez", "sltz", "sgtz", "zext.b", "zext.h", "sext.b", "sext.h"}
MEM = B.MEM
imm = B.imm


def fold(s):
    s = frozenset(s) if s else frozenset([X])
    consts = [t for t in s if t[0] == "C"]
    if len(consts) > CAP:
        s = frozenset(t for t in s if t[0] != "C") | {X}
    eo = collections.Counter(t[1] for t in s if t[0] == "E")
    for k, n in eo.items():
        if n > CAP:
            s = frozenset(t for t in s if not (t[0] == "E" and t[1] == k)) | {("EI", k)}
    fo = collections.Counter(t[1] for t in s if t[0] == "F")
    for sym, n in fo.items():
        if n > CAP:
            s = frozenset(t for t in s if not (t[0] == "F" and t[1] == sym)) | {X}
    so = [t for t in s if t[0] == "S"]
    if len(so) > CAP:
        s = frozenset(t for t in s if t[0] != "S") | {("SI",)}
    return frozenset(s)


class St:
    __slots__ = ("r", "m", "esc")

    def __init__(self, r, m, esc):
        self.r, self.m, self.esc = r, m, esc

    def copy(self):
        return St(dict(self.r), dict(self.m), self.esc)

    def key(self):
        return (tuple(sorted((k, tuple(sorted(v, key=str))) for k, v in self.r.items())),
                tuple(sorted((k, tuple(sorted(v, key=str))) for k, v in self.m.items())), self.esc)


def entry_state():
    r = {a: frozenset([("E", i, 0)]) for i, a in enumerate(ARGS)}
    r["sp"] = frozenset([("S", 0)])
    r["zero"] = frozenset([("C", 0)])
    return St(r, {}, False)


U = frozenset([("u",)])   # an unknown byte (never written on some path, or forgotten)


def cap(v):
    if len(v) > CAP:
        return frozenset(x for x in v if x[0] == "w") | U
    return v


def join(a, b):
    r = {}
    for k in set(a.r) | set(b.r):
        r[k] = fold(a.r.get(k, frozenset([X])) | b.r.get(k, frozenset([X])))
    m = {}
    for k in set(a.m) | set(b.m):
        v = cap(a.m.get(k, U) | b.m.get(k, U))
        if v != U:
            m[k] = v
    return St(r, m, a.esc or b.esc)


def const_bytes(v, w):
    return [(v >> (8 * i)) & 0xff for i in range(w)]


def is_stack(tags):
    return any(t[0] in ("S", "SI") for t in tags)


def analyse(ins, entries, mode, jt=None, want=None):
    """Run the dataflow over one function's instruction list. mode 'flash' or 'rom'. Returns events:
    dict(loads, stores, passes, returns, escapes, lost: per entry register) and calls {pc: (arg tags, frame)}
    for the pcs in WANT (caller mode; frame: {offset: byte may-set} from the lowest stack argument up)."""
    if not ins:
        return None
    idx = {x[0]: i for i, x in enumerate(ins)}
    pcs = [x[0] for x in ins]
    ev = dict(loads=collections.defaultdict(set), stores=collections.defaultdict(set), passes=collections.defaultdict(set),
              returns=set(), escapes=collections.defaultdict(set), lost=collections.defaultdict(set), calls={},
              unknown_jumps=0, incoming_stack=set(), incoming_end=[0])
    state, work = {}, []
    for e in sorted(entries) or [pcs[0]]:
        if e in idx:
            state[e] = entry_state()
            work.append(e)

    def step(pc, st, record):
        i = idx[pc]
        _, mn, o, rels = ins[i]
        st = st.copy()

        def val(r):
            if r in ("zero", "x0"):
                return frozenset([("C", 0)])
            return st.r.get(r, frozenset([X]))

        def setr(d, v):
            if d and d not in ("zero", "x0"):
                st.r[d] = fold(v)

        def entry_regs(tags):
            return {t[1] for t in tags if t[0] in ("E", "EI")}

        def forget(keep):
            """Forget the frame bytes for which keep(offset) is false; a spilled entry pointer among them is
            lost (body mode fails closed on it)."""
            for off, v in list(st.m.items()):
                if keep(off):
                    continue
                if record:
                    for x in v:
                        if x[0] == "w":
                            for e in entry_regs(x[1]):
                                ev["lost"][e].add(hex(pc))
                del st.m[off]

        def call(pc_, tail, link):
            if record:
                for k, a in enumerate(ARGS):
                    for e in entry_regs(val(a)):
                        ev["passes"][e].add(hex(pc_))
                if want is not None and pc_ in want:
                    args = {a: sorted(map(_ts, val(a))) for a in ARGS}
                    lows = [t[1] for a in ARGS for t in val(a) if t[0] == "S"]
                    frame = {}
                    if lows:
                        lo = min(lows)
                        frame = {str(off): sorted(x[1] for x in v) for off, v in st.m.items()
                                 if off >= lo and all(x[0] == "b" for x in v)}
                    ev["calls"][pc_] = dict(args=args, frame=frame, esc=st.esc, sp=sorted(map(_ts, val("sp"))))
            # caller mode: any call forgets the whole frame (a callee may write its incoming stack-argument words,
            # and the census does not bound how many a callee reads), so a byte is exact only if it is stored
            # after the last call before the analysed one on every path. Body mode keeps spills across calls:
            # a callee overwriting one could only make a load look attributed to the pointer (fails closed).
            if want is not None:
                forget(lambda off: False)
            sa = [t for a in ARGS for t in val(a) if t[0] in ("S", "SI")]
            if st.esc or any(t[0] == "SI" for t in sa):
                forget(lambda off: False)
            elif sa:
                lo = min(t[1] for t in sa)
                forget(lambda off: off < lo)
            if link:
                for r in CLOBBER:
                    st.r[r] = frozenset([X])

        # ---- calls, jumps, returns
        callrel = [r for r in rels if r[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")]
        if callrel and mn == "auipc":
            st.r[o[0]] = frozenset([("CP", pc)])
            return st, None
        if mn in ("jalr", "jr", "ret", "jal", "j"):
            is_ret = mn == "ret" or (mn == "jr" and o and o[0] == "ra") or \
                (mn == "jalr" and len(o) == 2 and o[0] in ("zero", "x0") and o[1] in ("ra", "0(ra)"))
            if is_ret:
                if record:
                    for a in ("a0", "a1"):
                        ev["returns"] |= entry_regs(val(a))
                return st, []
            if mn in ("jalr", "jr"):
                if mn == "jr":
                    link, src = False, o[0]
                elif len(o) == 1:
                    link, src = True, o[0]
                else:
                    link, src = o[0] not in ("zero", "x0"), o[1]
                m = MEM.match(src)
                src = m.group(2) if m else src
                cps = [t for t in val(src) if t[0] == "CP"]
                at = cps[0][1] if cps else pc
                if not link and not cps and jt is not None:
                    tg = sorted(t for t in jt if t in idx)
                    if tg:
                        return st, tg      # a switch through a jump table
                    if record:
                        ev["unknown_jumps"] += 0
                call(at, not link, link)
                if not link:
                    return st, []
                if want is not None and pc in want and at != pc:
                    pass
                return st, None
            if mn == "jal":
                link = not (len(o) >= 2 and o[0] in ("zero", "x0"))
                tgt = imm("0x" + o[-1]) if o and re.fullmatch(r"[0-9a-f]+", o[-1]) else None
                if not link and tgt in idx:
                    return st, [tgt]
                call(pc, not link, link)
                return st, ([] if not link else None)
            if mn == "j":
                tgt = imm("0x" + o[-1]) if o and re.fullmatch(r"[0-9a-f]+", o[-1]) else None
                if tgt in idx:
                    return st, [tgt]
                call(pc, True, False)
                return st, []
        if mn in BR1 or mn in BR2:
            tgt = imm("0x" + o[-1]) if re.fullmatch(r"[0-9a-f]+", o[-1] or "") else None
            nxt = ins[i + 1][0] if i + 1 < len(ins) else None
            return st, [s for s in (nxt, tgt) if s is not None and s in idx]
        # ---- data
        hirel = [r for r in rels if r[0] in ("R_RISCV_HI20", "R_RISCV_PCREL_HI20")]
        lorel = [r for r in rels if r[0] in ("R_RISCV_LO12_I", "R_RISCV_LO12_S", "R_RISCV_PCREL_LO12_I",
                                             "R_RISCV_PCREL_LO12_S")]
        dst = o[0] if o else None
        if mn in ("lui", "auipc") and len(o) == 2:
            if hirel:
                setr(dst, {("H", hirel[0][1], hirel[0][2])})
            elif mn == "lui" and imm(o[1]) is not None:
                setr(dst, {("C", (imm(o[1]) << 12) & 0xffffffff)})
            elif mn == "auipc" and mode == "rom" and imm(o[1]) is not None:
                setr(dst, {("C", (pc + (imm(o[1]) << 12)) & 0xffffffff)})
            else:
                setr(dst, {X})
            return st, None
        if mn == "li" and len(o) == 2 and imm(o[1]) is not None:
            setr(dst, {("C", imm(o[1]) & 0xffffffff)})
            return st, None
        if mn == "mv" and len(o) == 2:
            # objdump prints `addi rd, rs, %lo(sym)` with a zero addend field as `mv`
            setr(dst, {("F", lorel[0][1], lorel[0][2])} if lorel else val(o[1]))
            return st, None
        if mn == "addi" and len(o) == 3:
            if lorel:
                setr(dst, {("F", lorel[0][1], lorel[0][2])})
                return st, None
            k = imm(o[2])
            out = set()
            for t in val(o[1]):
                out.add(_add(t, k))
            setr(dst, out)
            return st, None
        if mn in ("add", "sub") and len(o) == 3:
            va, vb = val(o[1]), val(o[2])
            out = set()
            for ta in va:
                for tb in vb:
                    if mn == "add":
                        if tb[0] == "C":
                            out.add(_add(ta, tb[1]))
                        elif ta[0] == "C":
                            out.add(_add(tb, ta[1]))
                        else:
                            out |= {_wide(ta), _wide(tb)}
                    else:
                        if tb[0] == "C":
                            out.add(_add(ta, -tb[1]))
                        else:
                            out |= {_wide(ta), _wide(tb)}
            setr(dst, out)
            return st, None
        if mn in LOADS and len(o) == 2:
            w, sx = LOADS[mn]
            m = MEM.match(o[1])
            d = imm(m.group(1) or "0") if m else None
            bv = val(m.group(2)) if m else frozenset([X])
            out = set()
            for t in bv:
                if t[0] == "E" and d is not None:
                    if record:
                        ev["loads"][t[1]].add((t[2] + d, w))
                    out.add(X)
                elif t[0] == "EI":
                    if record:
                        ev["loads"][t[1]].add(("unknown", w))
                    out.add(X)
                elif t[0] == "S" and d is not None and not lorel:
                    out |= _stack_load(st.m, t[1] + d, w, sx)
                    if t[1] + d >= 0 and record:
                        ev["incoming_stack"].add(hex(pc))
                        ev["incoming_end"][0] = max(ev["incoming_end"][0], t[1] + d + w)
                else:
                    out.add(X)
            setr(dst, out)
            return st, None
        if mn in STORES and len(o) == 2:
            w = STORES[mn]
            m = MEM.match(o[1])
            d = imm(m.group(1) or "0") if m else None
            bv = val(m.group(2)) if m else frozenset([X])
            sv = val(o[0])
            stack_bases = [t for t in bv if t[0] == "S"]
            other = [t for t in bv if t[0] not in ("S",)]
            if any(t[0] == "SI" for t in bv) or (st.esc and other) or (stack_bases and d is None):
                forget(lambda off: False)
                if record:
                    for e in entry_regs(sv):
                        ev["lost"][e].add(hex(pc))
            elif stack_bases:
                if record and any(t[1] + d >= 0 for t in stack_bases):
                    ev["incoming_stack"].add(hex(pc))
                    ev["incoming_end"][0] = max([ev["incoming_end"][0]] + [t[1] + d + w for t in stack_bases])
                strong = len(stack_bases) == 1 and not other
                for t in stack_bases:
                    _stack_store(st.m, t[1] + d, w, sv, strong)
            if other and not lorel:
                for t in other:
                    if t[0] == "E" and d is not None and record:
                        ev["stores"][t[1]].add((t[2] + d, w))
                    elif t[0] == "EI" and record:
                        ev["stores"][t[1]].add(("unknown", w))
            if other or lorel:
                # a value stored to non-stack memory: an entry pointer escapes; a stack address escapes
                if record:
                    for e in entry_regs(sv):
                        ev["escapes"][e].add(hex(pc))
                if is_stack(sv):
                    st.esc = True
                    forget(lambda off: False)
            return st, None
        if mn.startswith("amo") or mn.startswith("lr.") or mn.startswith("sc."):
            if st.esc or is_stack(val((o[-1] or "").strip("()"))):
                forget(lambda off: False)
            setr(dst, {X})
            return st, None
        # ---- other ALU: constants fold for common ops; an entry pointer widens unless masked (A-MASK)
        if dst and mn not in NOWRITE and mn not in STORES:
            srcs = [x for x in o[1:] if not re.fullmatch(r"-?(0x)?[0-9a-f]+", x or "")]
            vs = [val(x) for x in srcs]
            out = set()
            c = _const_op(mn, o, vs)
            if c is not None:
                out |= c
            elif mn in SCALAR_OPS or (mn == "andi" and 0 <= (imm(o[2]) or -1) <= 0xffff) or \
                    (mn in ("srli", "srai") and (imm(o[2]) or 0) >= 16):
                out.add(X)
            else:
                for v in vs:
                    for t in v:
                        out.add(_wide(t) if t[0] in ("E", "EI", "S", "SI") else X)
                out = out or {X}
            setr(dst, out)
        return st, None

    q = list(work)
    steps = 0
    while q:
        steps += 1
        if steps > BUDGET:
            # fail closed: no call snapshot, and every entry register counts as lost
            ev["budget"] = True
            for k in range(8):
                ev["lost"][k].add("budget")
            return ev
        pc = q.pop()
        st_out, succ = step(pc, state[pc], False)
        if succ is None:
            i = idx[pc]
            succ = [ins[i + 1][0]] if i + 1 < len(ins) else []
            outs = [(s, st_out) for s in succ]
        else:
            outs = [(s, st_out if st_out is not None else state[pc]) for s in succ]
        for s, sst in outs:
            if s not in idx:
                continue
            old = state.get(s)
            if old is None:
                state[s] = sst.copy()
                q.append(s)
            else:
                nj = join(old, sst)
                if nj.key() != old.key():
                    state[s] = nj
                    q.append(s)
    unreached = [p for p in pcs if p not in state]
    ev["unreached"] = len(unreached)
    for pc in pcs:
        if pc in state:
            step(pc, state[pc], True)
    return ev


def _ts(t):
    return ":".join(hex(x) if (t[0] == "C" and isinstance(x, int)) else str(x) for x in t)


def _add(t, k):
    if k is None:
        return _wide(t)
    if t[0] == "C":
        return ("C", (t[1] + k) & 0xffffffff)
    if t[0] == "E":
        return ("E", t[1], _s32(t[2] + k))
    if t[0] == "S":
        return ("S", _s32(t[1] + k))
    if t[0] == "F":
        return ("F", t[1], t[2] + k)
    if t[0] == "H":
        return X
    return t if t[0] in ("EI", "SI") else X


def _s32(v):
    v &= 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v


def _wide(t):
    if t[0] in ("E", "EI"):
        return ("EI", t[1])
    if t[0] in ("S", "SI"):
        return ("SI",)
    return X


def _const_op(mn, o, vs):
    try:
        if mn in ("andi", "ori", "xori", "slli", "srli", "srai") and len(o) == 3 and vs and all(t[0] == "C" for t in vs[0]):
            k = imm(o[2])
            f = {"andi": lambda a: a & k, "ori": lambda a: a | k, "xori": lambda a: a ^ k,
                 "slli": lambda a: a << (k & 31), "srli": lambda a: a >> (k & 31),
                 "srai": lambda a: (a - (1 << 32) if a & 0x80000000 else a) >> (k & 31)}[mn]
            return {("C", f(t[1]) & 0xffffffff) for t in vs[0]}
        if mn in ("and", "or", "xor", "sll", "srl") and len(vs) == 2 and all(t[0] == "C" for v in vs for t in v) \
                and len(vs[0]) * len(vs[1]) <= CAP:
            f = {"and": lambda a, b: a & b, "or": lambda a, b: a | b, "xor": lambda a, b: a ^ b,
                 "sll": lambda a, b: a << (b & 31), "srl": lambda a, b: a >> (b & 31)}[mn]
            return {("C", f(a[1], b[1]) & 0xffffffff) for a in vs[0] for b in vs[1]}
        if mn in ("neg",) and vs and all(t[0] == "C" for t in vs[0]):
            return {("C", (-t[1]) & 0xffffffff) for t in vs[0]}
        if mn in ("not",) and vs and all(t[0] == "C" for t in vs[0]):
            return {("C", (~t[1]) & 0xffffffff) for t in vs[0]}
    except (TypeError, KeyError):
        return None
    return None


def _stack_store(m, off, w, sv, strong):
    consts = [t for t in sv if t[0] == "C"]
    other = frozenset(t for t in sv if t[0] != "C")
    for i in range(w):
        new = {("b", (c[1] >> (8 * i)) & 0xff) for c in consts}
        if other:
            new.add(("w", tuple(sorted(other, key=str)), i) if w == 4 else ("b?",))
        if strong:
            m[off + i] = frozenset(new)
        else:
            m[off + i] = cap(m.get(off + i, U) | frozenset(new))


def _stack_load(m, off, w, sx):
    cells = [m.get(off + i, U) for i in range(w)]
    if all(all(x[0] == "b" for x in c) for c in cells):
        vals = {0}
        for i, c in enumerate(cells):
            vals = {v | (x[1] << (8 * i)) for v in vals for x in c}
            if len(vals) > CAP:
                return {X}
        out = set()
        for v in vals:
            if sx and v & (1 << (8 * w - 1)):
                v -= 1 << (8 * w)
            out.add(("C", v & 0xffffffff))
        return out
    if w == 4 and all(len(c) == 1 for c in cells):
        ws = [next(iter(c)) for c in cells]
        if all(x[0] == "w" for x in ws) and len({x[1] for x in ws}) == 1 and [x[2] for x in ws] == [0, 1, 2, 3]:
            return set(ws[0][1])
    if w == 4:
        # several stored words may reach this slot: keep every tag set whose four bytes all appear
        tagsets = {x[1] for x in cells[0] if x[0] == "w" and x[2] == 0}
        out = set()
        for ts in tagsets:
            if all(("w", ts, i) in cells[i] for i in range(4)):
                out |= set(ts)
        if out:
            return out | ({X} if any(any(x[0] != "w" for x in c) for c in cells) else set())
    return {X}


# ------------------------------------------------------------------ drivers

def flash_streams(ar):
    txt = subprocess.run([B.tool("objdump"), "-dr", ar], capture_output=True, text=True, check=True).stdout
    jts = B.flash_jumptargets(ar)
    out = {}
    for s in B.parse_listing(txt, "flash"):
        if "text" not in s["section"] and "iram" not in s["section"]:
            continue
        for e, n in (s["entries"] or {}).items():
            out.setdefault(n, (s, jts.get((s["member"], s["section"]), set())))
    return out


def rom_uses(elf, out):
    """body mode over every ROM function of one revision (escape refinement: what a ROM callee does with
    the pointer it receives)."""
    streams, _, _ = B.rom_streams(elf)
    _ROMWORDS[:] = [sorted(B.rom_words(elf))]
    res = {}
    for s in streams:
        ev = analyse(s["ins"], {s["start"]: s["name"]}, "rom", jt=_rom_jt(s))
        if ev is not None:
            res[s["name"]] = dict(addr=hex(s["start"]), regs=_regs(ev), unreached=ev.get("unreached", 0),
                                  budget=ev.get("budget", False),
                                  incoming_stack=len(ev["incoming_stack"]), incoming_stack_end=ev["incoming_end"][0])
    json.dump(dict(schema="bt-ptrscreen-uses/1", elf=os.path.basename(elf), bodies=res), open(out, "w"), indent=0,
              sort_keys=True)


def _regs(ev):
    row = {}
    for k in range(8):
        r = dict(loads=sorted([list(x) for x in ev["loads"].get(k, ())], key=str),
                 stores=sorted([list(x) for x in ev["stores"].get(k, ())], key=str),
                 passes=len(ev["passes"].get(k, ())), escapes=len(ev["escapes"].get(k, ())),
                 lost=len(ev["lost"].get(k, ())), returned=k in ev["returns"])
        if any(r[x] for x in ("loads", "stores", "passes", "escapes", "lost", "returned")):
            row[f"a{k}"] = r
    return row


def body_uses(ar, out):
    res = {}
    for name, (s, jt) in sorted(flash_streams(ar).items()):
        ents = {e: n for e, n in s["entries"].items() if n == name}
        ev = analyse(s["ins"], ents, "flash", jt=jt)
        if ev is None:
            continue
        row = {}
        for k in range(8):
            r = dict(loads=sorted([list(x) for x in ev["loads"].get(k, ())], key=str),
                     stores=sorted([list(x) for x in ev["stores"].get(k, ())], key=str),
                     passes=len(ev["passes"].get(k, ())), escapes=len(ev["escapes"].get(k, ())),
                     lost=len(ev["lost"].get(k, ())), returned=k in ev["returns"])
            if any(r[x] for x in ("loads", "stores", "passes", "escapes", "lost", "returned")):
                row[f"a{k}"] = r
        res[name] = dict(member=s["member"], regs=row, unreached=ev.get("unreached", 0), budget=ev.get("budget", False),
                         incoming_stack=len(ev["incoming_stack"]), incoming_stack_end=ev["incoming_end"][0])
    json.dump(dict(schema="bt-ptrscreen-uses/1", archive=os.path.basename(ar), bodies=res), open(out, "w"),
              indent=0, sort_keys=True)


def classify(r):
    """One register's body use -> field-screen status (coordinator rulings 2026-12-22)."""
    if r is None:
        return "unused"
    if r["loads"] or r["escapes"] or r["lost"]:
        return "needs field census"
    if r["passes"] and r["stores"]:
        return "free (stores and passes to stubs only)"
    if r["passes"]:
        return "free (stub-only)"
    if r["stores"]:
        return "free (out-parameter only)"
    return "free (no load, store or pass)"


def frames(ar, rom3, rom101, sites_file, out):
    sites = json.load(open(sites_file))
    want = collections.defaultdict(set)
    for scan, caller, pc in sites:
        want[(scan, caller)].add(int(pc, 16))
    res = {}
    fl = flash_streams(ar)
    for scan, elf in (("rev3", rom3), ("rev101", rom101)):
        streams, _, _ = B.rom_streams(elf)
        _ROMWORDS[:] = [sorted(B.rom_words(elf))]
        by = {s["name"]: s for s in streams}
        for (sc, caller), pcs in want.items():
            if sc != scan:
                continue
            s = by.get(caller)
            if s is None:
                res[f"{scan}|{caller}"] = dict(error="caller not found")
                continue
            ev = analyse(s["ins"], {s["start"]: caller}, "rom", jt=_rom_jt(s), want=pcs)
            res[f"{scan}|{caller}"] = dict(calls={hex(p): v for p, v in ev["calls"].items()},
                                           unreached=ev.get("unreached", 0), budget=ev.get("budget", False))
    for (sc, caller), pcs in want.items():
        if sc != "flash":
            continue
        if caller not in fl:
            res[f"flash|{caller}"] = dict(error="caller not found")
            continue
        s, jt = fl[caller]
        ents = {e: n for e, n in s["entries"].items() if n == caller}
        ev = analyse(s["ins"], ents, "flash", jt=jt, want=pcs)
        res[f"flash|{caller}"] = dict(calls={hex(p): v for p, v in ev["calls"].items()},
                                      unreached=ev.get("unreached", 0), budget=ev.get("budget", False))
    json.dump(dict(schema="bt-ptrscreen-frames/1", frames=res), open(out, "w"), indent=0, sort_keys=True)


def _rom_jt(s):
    # ROM switch targets: jump-table words and code-formed addresses inside the function (as btslots.py)
    lo, hi = s["ins"][0][0], s["ins"][-1][0] + 4
    return B.code_consts(s["ins"], lo, hi) | _ROMWORDS_IN(lo, hi)


_ROMWORDS = []


def _ROMWORDS_IN(lo, hi):
    if not _ROMWORDS:
        return set()
    wl = _ROMWORDS[0]
    return set(wl[bisect.bisect_left(wl, lo):bisect.bisect_left(wl, hi)])


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "uses":
        body_uses(sys.argv[2], sys.argv[3])
    elif c == "uses-rom":
        rom_uses(sys.argv[2], sys.argv[3])
    elif c == "frames":
        frames(*sys.argv[2:7])
    elif c == "selftest":
        import btptr_selftest
        btptr_selftest.main()
    else:
        print(__doc__)
        sys.exit(2)
