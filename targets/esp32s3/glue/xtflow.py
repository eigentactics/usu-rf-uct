# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Register-flow facts for Xtensa (windowed ABI) functions of a linked ELF, from `objdump -d --no-show-raw-insn`.

Adapted from the S3 port-glue audit (2026-12-06, coordinator lane, tools/xt_flow2.py). It runs on a linked
image because objdump mis-decodes unrelaxed Xtensa objects.

Per function:
  livein     : which of a2..a7 are read before written on some path from entry (= argument words consumed)
  ret_def    : True when a2 is written on every path to every retw (a result is produced), None if no return
  calls      : per call site: callee symbol (or <indirect>), the argument registers a10.. written on every
               path since entry/the previous call (supplied), and whether a10 / a11 are read afterwards
"""
import bisect
import collections
import re

INSN = re.compile(r'^\s*([0-9a-f]+):\t(\S+)(?:\t(.*))?$')
RELOC = re.compile(r'^\t\t\t([0-9a-f]+): (R_XTENSA_\w+)\t(\S+)')
LABEL = re.compile(r'^([0-9a-f]+) <([^>]+)>:$')
MEMBER = re.compile(r'^(\S+):\s+file format')
SECTION = re.compile(r'^Disassembly of section (\S+):')
REG = re.compile(r'^(a(?:1[0-5]|[0-9])|sp)$')

BRANCH = {"beq","bne","blt","bge","bltu","bgeu","beqi","bnei","blti","bgei","bltui","bgeui","beqz","bnez","bltz","bgez",
          "beqz.n","bnez.n","ball","bnall","bany","bnone","bbc","bbs","bbci","bbsi","bf","bt","bbci.l","bbsi.l"}
STORE = {"s8i","s16i","s32i","s32i.n","s32e","s32nb","s32ri","ssi","ssip","ssx","ssxp"}
USEONLY = {"ssl","ssr","ssa8l","ssa8b","jx","wsr","wur"}
NOREG = {"j","nop","nop.n","memw","extw","isync","rsync","esync","dsync","ill","ill.n","break","break.n","syscall","waiti",
         "ssai","entry","ret","ret.n","retw","retw.n","rfe","rfi",".byte",""}
CONDMOVE = {"moveqz","movnez","movltz","movgez","movf","movt"}
TERMINAL = {"j","jx","ret","ret.n","retw","retw.n"}
RET = {"ret","ret.n","retw","retw.n"}
CALL = re.compile(r'^call(x?)(0|4|8|12)$')

def regnum(tok):
    tok = tok.strip()
    if tok == "sp": return 1
    m = REG.match(tok)
    return int(tok[1:]) if m else None


def operands(ins):
    a = ins["args"]
    a = re.sub(r'\s*\(.*\)\s*$', '', a)        # l32r "(literal)" suffix
    return [t.strip() for t in a.split(",")] if a else []

def defs_uses(ins):
    op = ins["op"]; ops = operands(ins)
    regs = [regnum(t) for t in ops]
    rs = [r for r in regs if r is not None]
    if op in NOREG: return set(), set()
    base = op.split(".")[0] if op.startswith(("wsr.", "rsr.", "xsr.", "wur.", "rur.")) else op
    if base in ("wsr", "wur"): return set(), set(rs)
    if base in ("rsr", "rur"): return set(rs[:1]), set()
    if base == "xsr": return set(rs[:1]), set(rs[:1])
    if op in BRANCH or op.startswith("bb") or op in STORE or op in USEONLY or op.startswith(("loop", "mula.", "muls.", "mul.a", "mul.d", "umul.")):
        return set(), set(rs)
    if CALL.match(op):
        return set(), set(rs)               # handled by caller of this function
    if op in CONDMOVE:
        return set(rs[:1]), set(rs)
    if op == "s32c1i":
        return set(rs[:1]), set(rs)
    if regs and regs[0] is not None:
        return {regs[0]}, set(r for r in regs[1:] if r is not None)
    return set(), set(rs)

def target(ins):
    ops = operands(ins)
    if not ops: return None
    m = re.match(r'^([0-9a-f]+)\b', ops[-1])
    return int(m.group(1), 16) if m else None


LINS = re.compile(r'^\s*([0-9a-f]+):\t(\S+)(?:\t(.*))?$')
LLABEL = re.compile(r'^([0-9a-f]+) <([^>]+)>:$')
LITVAL = re.compile(r'\(([0-9a-f]+)(?: <[^>]*>)?\)\s*$')

def parse_linked(dis, nm, mapf):
    """dis, nm, mapf: paths of the objdump text, the nm listing and the link map."""
    sym_at = collections.defaultdict(list)      # addr -> [names]
    for line in open(nm):
        p = line.split()
        if len(p) == 3 and p[1] in "TtWw":
            sym_at[int(p[0], 16)].append((p[1], p[2]))
    # input sections from the map: (start, size, name, file)
    secs = []
    txt = open(mapf, errors="replace").read()
    for m in re.finditer(r'^ (\.[\w.$]+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+) (\S+)$', txt, re.M):
        secs.append((int(m.group(2), 16), int(m.group(3), 16), m.group(1), m.group(4)))
    secs.sort()
    starts = [x[0] for x in secs]
    def sec_of(addr):
        i = bisect.bisect_right(starts, addr) - 1
        if i >= 0 and secs[i][0] <= addr < secs[i][0] + secs[i][1]: return secs[i]
        return None
    insns = []          # all instructions in address order
    for line in open(dis, errors="replace"):
        m = LINS.match(line.rstrip("\n"))
        if m:
            ins = {"addr": int(m.group(1), 16), "op": m.group(2), "args": (m.group(3) or "").strip(), "relocs": []}
            mv = LITVAL.search(ins["args"]) if ins["op"] == "l32r" else None
            if mv: ins["lit"] = int(mv.group(1), 16)
            insns.append(ins)
    insns.sort(key=lambda x: x["addr"])
    addrs = [x["addr"] for x in insns]
    aset = set(addrs)
    # function entries: symbols + call targets (direct, or literal loaded for callx) that start with "entry"
    entries = {a for a in sym_at if a in aset}
    ins_at = {x["addr"]: x for x in insns}
    for x in insns:
        if CALL.match(x["op"]) and not CALL.match(x["op"]).group(1):
            m = re.match(r'^([0-9a-f]+)\b', x["args"])
            if m and int(m.group(1), 16) in aset: entries.add(int(m.group(1), 16))
        if "lit" in x and x["lit"] in ins_at and ins_at[x["lit"]]["op"] == "entry":
            entries.add(x["lit"])
    def name_of(addr):
        names = sym_at.get(addr)
        if names:
            names = sorted(names, key=lambda t: (t[0] not in "TW", t[1]))
            return names[0][1], [n for _, n in names]
        sc = sec_of(addr)
        if sc and sc[2].startswith(".text.") and len(sc[2]) > 6:
            return sc[2][6:], [sc[2][6:]]
        if sc:
            member = re.search(r'\(([^)]+)\)$', sc[3])
            n = f"static@{member.group(1) if member else '?'}:{sc[2]}+{addr - sc[0]:#x}"
            return n, [n]
        return f"static@{addr:#x}", [f"static@{addr:#x}"]
    ents = sorted(entries)
    funcs = {}; names = {}; where = {}
    for k, a in enumerate(ents):
        lo = bisect.bisect_left(addrs, a)
        hi = bisect.bisect_left(addrs, ents[k + 1]) if k + 1 < len(ents) else len(insns)
        nm_, aliases = name_of(a)
        funcs[a] = insns[lo:hi]; names[a] = (nm_, aliases)
        sc = sec_of(a)
        where[a] = (re.search(r'\(([^)]+)\)$', sc[3]).group(1) if sc and '(' in sc[3] else None, sc[2] if sc else None)
    return funcs, names, where

def callee_of(body, i, names):
    ins = body[i]; m = CALL.match(ins["op"])
    if not m.group(1):
        mm = re.match(r'^([0-9a-f]+)\b', ins["args"])
        a = int(mm.group(1), 16) if mm else None
        return names[a][0] if a in names else "<direct?>"
    reg = regnum(operands(ins)[0])
    for j in range(i - 1, max(-1, i - 6), -1):
        p = body[j]
        if p["op"] == "l32r" and regnum(operands(p)[0]) == reg:
            a = p.get("lit")
            return names[a][0] if a in names else "<indirect>"
        d, _ = defs_uses(p)
        if reg in d: break
    return "<indirect>"

def analyse(body, names):
    n = len(body)
    idx = {ins["addr"]: i for i, ins in enumerate(body)}
    succ = [[] for _ in range(n)]
    leaders_after_terminal = [i + 1 for i in range(n - 1) if body[i]["op"] in TERMINAL]
    info = []
    for i, ins in enumerate(body):
        op = ins["op"]; d, u = defs_uses(ins); call = None
        m = CALL.match(op)
        if m:
            w = int(m.group(2))
            call = {"win": w, "callee": callee_of(body, i, names)}
            d = set(range(w, 16)) if w else {0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}
        info.append((d, u, call))
        if op in RET:
            continue
        if op == "j":
            t = target(ins)
            if t in idx: succ[i].append(idx[t])
            continue
        if op == "jx":
            succ[i].extend(leaders_after_terminal)     # jump table: every block start not reached by fallthrough
            continue
        if op in BRANCH or op.startswith("bb") or op.startswith("loop"):
            t = target(ins)
            if t in idx: succ[i].append(idx[t])
        if i + 1 < n: succ[i].append(i + 1)
    # reachable set
    seen = set(); st = [0] if n else []
    while st:
        i = st.pop()
        if i in seen: continue
        seen.add(i); st.extend(succ[i])
    order = sorted(seen)
    # backward liveness
    live_in = [set() for _ in range(n)]; live_out = [set() for _ in range(n)]
    changed = True
    while changed:
        changed = False
        for i in reversed(order):
            d, u, call = info[i]
            out = set()
            for s in succ[i]: out |= live_in[s]
            new = (out - d) | u
            if out != live_out[i] or new != live_in[i]:
                live_out[i] = out; live_in[i] = new; changed = True
    # forward must-defined registers. `since_call`: written since entry or the previous call (a call's outgoing
    # window registers are its results only), for argument supply. `since_entry`: written since entry on every
    # path; a call8/callx8 leaves the caller's a0-a7 alone, so a2 set before a call still counts, for ret_def.
    def must_defined(reset_at_calls, initial=()):
        din = [None] * n
        if n: din[0] = set(initial)
        work = collections.deque([0] if n else [])
        dout = [None] * n
        while work:
            i = work.popleft()
            d, u, call = info[i]
            if call and reset_at_calls:
                w = call["win"]
                o = {w + 2, w + 3} if w else {2, 3}
            else:
                o = din[i] | d
            if dout[i] == o: continue
            dout[i] = o
            for s in succ[i]:
                new = set(o) if din[s] is None else (din[s] & o)
                if din[s] != new:
                    din[s] = new; work.append(s)
                elif dout[s] is None:
                    work.append(s)
        return din
    din = must_defined(True)
    din_entry = must_defined(False)
    din_arg = must_defined(False, {r for r in (live_in[0] if n else set()) if 2 <= r <= 7})
    writes_a2 = any(2 in info[i][0] for i in order)

    # how each call's result (a10 after call8) is consumed: forward copy-taint
    COPY = {"mov.n", "mov"}
    def result_fate(i, reg):
        fate = set(); detail = []
        seenst = {}
        work = [(s_, frozenset([reg])) for s_ in succ[i]]
        while work:
            j, T = work.pop()
            if not T: continue
            old = seenst.get(j, frozenset())
            if T <= old: continue
            T = T | old; seenst[j] = T
            d, u, call = info[j]
            ins = body[j]; op = ins["op"]
            ops_ = operands(ins)
            if call:
                w = call["win"]
                for r in T:
                    if w and w + 2 <= r <= w + 7:
                        fate.add("arg"); detail.append(("arg", call["callee"], r - (w + 2)))
                if op.startswith("callx") and u & T:
                    fate.add("sem"); detail.append(("sem", op, ins["addr"]))
                T2 = set(r for r in T if r < (w if w else 0) or (w and r < w))
                for s_ in succ[j]: work.append((s_, frozenset(T2)))
                continue
            if op in RET:
                if 2 in T: fate.add("ret")
                continue
            iscopy = (op in COPY and len(ops_) == 2) or (op == "or" and len(ops_) == 3 and ops_[1] == ops_[2])
            if iscopy:
                src = regnum(ops_[1]); dst = regnum(ops_[0])
                T2 = set(T)
                if src in T: T2.add(dst)
                else: T2.discard(dst)
            else:
                if u & T:
                    fate.add("sem"); detail.append(("sem", op, ins["addr"]))
                T2 = set(T) - d
            if call is None and CALL.match(op): T2 = set()
            for s_ in succ[j]: work.append((s_, frozenset(T2)))
        return sorted(fate), detail[:6]
    calls = []; ret_kinds = set()
    for i in order:
        d, u, call = info[i]
        if call:
            w = call["win"]
            sup = sorted(r - (w + 2) for r in (din[i] or set()) if w + 2 <= r <= w + 7) if w else sorted(r - 2 for r in (din[i] or set()) if 2 <= r <= 7)
            calls.append({"addr": body[i]["addr"], "callee": call["callee"], "win": w, "supplied": sup,
                          "res0": (w + 2 if w else 2) in live_out[i], "res1": (w + 3 if w else 3) in live_out[i]})
            if calls[-1]["res0"]:
                calls[-1]["fate"], calls[-1]["fate_detail"] = result_fate(i, w + 2 if w else 2)
            else:
                calls[-1]["fate"], calls[-1]["fate_detail"] = [], []
        if body[i]["op"] in RET:
            kind = "def" if 2 in (din_entry[i] or set()) else "arg" if 2 in (din_arg[i] or set()) else "undef"
            ret_kinds.add(kind)
    # ret_def: True when a2 is written on every path to every return; "arg" when some path returns the incoming
    # a2 argument unchanged and the others write it; "pass" when a2 is never written (the "result" is whatever
    # argument arrived in a2: a void function); False when some path leaves a2 undefined; None if no return.
    if not ret_kinds: ret_def = None
    elif "undef" in ret_kinds: ret_def = False
    elif ret_kinds == {"def"}: ret_def = True
    else: ret_def = "arg" if writes_a2 else "pass"
    livein = sorted(r - 2 for r in (live_in[0] if n else set()) if 2 <= r <= 7)
    return {"livein": livein, "ret_def": ret_def, "calls": calls, "n": len(order),
            "windowed": bool(n and body[0]["op"] == "entry"),
            "jump_table": any(body[i]["op"] == "jx" for i in order)}



def facts(dis, nm, mapf):
    """{function name: analyse() facts + addr, member, section, aliases} for every windowed function of the image."""
    funcs, names, where = parse_linked(dis, nm, mapf)
    out = {}
    for a, body in funcs.items():
        if not body or body[0]["op"] != "entry":
            continue
        r = analyse(body, names)
        r["addr"] = a
        r["member"], r["section"] = where[a]
        r["aliases"] = names[a][1]
        out[names[a][0]] = r
        for al in names[a][1]:
            out.setdefault(al, r)
    return out
