# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Comment-free ROM census of writes through phy_param_rom (libphy desk, 2026-12-21).

usage: python3 -I romparam.py SLOT_HEX OFF[,OFF...] ROM.dis
       ROM.dis = riscv32-esp-elf-objdump -d esp32c3_revN_rom.elf; SLOT_HEX = phy_param_rom's address
       from `nm` of the same ELF (0x3fcdf830 in rev3 and rev101; rev0 has no such symbol).

libphy's phy_get_romfunc_addr calls ROM rom_phy_param_addr(&phy_param), which stores the RAM
phy_param address into the ROM .bss word phy_param_rom. ROM code then reaches RAM phy_param only
by loading that word. This census never reads objdump's `# addr <sym>` comments or `<...>`
annotations: every address is computed from lui/auipc/addi/c.lui values.

Per ROM function, a forward dataflow over the CFG (fall-through and resolved branch/jump
targets, to a fixed point) tracks:
  constants  lui/auipc/addi/li results;
  P + K      a value loaded by `lw rd, d(rs)` with rs constant and rs + d == SLOT (K = 0),
             through mv/addi (K + imm), add/sub/sh?add (K unknown), with widening as in
             phyparam_writers.py; kills on any other write and on calls (a0-a7, t0-t6, ra).
Reported:
  slot-access  every instruction whose computed address is SLOT (readers and writers of the word);
  store        sb/sh/sw through P + K: the bytes written (exact, ">= m" or unknown);
  escape       P + K stored to memory, or live in a0-a7 at a call/jalr/tail (with the callee
               address when direct, so the callee is read by hand);
A target offset is hit by a store whose range can include it, an unknown range, or any escape.
"""
import collections, re, sys

W = {"sb": 1, "sh": 2, "sw": 4, "c.sw": 4}
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
ARGS = {f"a{i}" for i in range(8)}
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
      "bgt", "ble", "bgtu", "bleu"}
NO_RD = set(W) | BR | {"j", "jr", "ret", "fence", "ecall", "ebreak", "nop", "wfi", "mret", "unimp",
                       "csrw", "csrs", "csrc", "csrwi", "csrsi", "csrci", "fence.i"}


def parse(path):
    funcs = collections.OrderedDict(); cur = None
    for line in open(path):
        m = re.match(r"^([0-9a-f]{8}) <([^>]+)>:$", line)
        if m:
            cur = m.group(2); funcs.setdefault(cur, []); continue
        m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m and cur is not None:
            raw = m.group(3).split("#")[0]
            tgt = re.match(r"^(?:.*,)?\s*([0-9a-f]+)\s*(?:<|$)", raw.strip()) if m.group(2) in BR | {"j", "jal"} else None
            args = re.sub(r"\s*<[^>]*>", "", raw).strip()
            funcs[cur].append({"ad": int(m.group(1), 16), "op": m.group(2),
                               "a": [x.strip() for x in args.split(",")] if args else [],
                               "tgt": int(tgt.group(1), 16) if tgt else None})
    return funcs


def widen(vals, size=0x400):
    out = set(vals)
    if any(v == "U" for v in out):
        return frozenset({"U"})
    ints = [v for v in out if isinstance(v, int)]
    ges = [v[1] for v in out if isinstance(v, tuple)]
    if len(ints) > 24 or any(x > size or x < -64 for x in ints):
        return frozenset({("ge", min(ints + ges))})
    if ges:
        return frozenset({("ge", min(ints + ges))})
    return frozenset(out)


def census(funcs, slot, imm_of=lambda s: int(s, 0)):
    out = {}
    for fn, ins in funcs.items():
        if not ins:
            continue
        idx = {i["ad"]: n for n, i in enumerate(ins)}
        st = [None] * len(ins); st[0] = ({}, {})  # (constants, P-derived)
        work = [0]; rows = set()
        while work:
            n = work.pop(); i = ins[n]; op, a = i["op"], i["a"]
            const, p = dict(st[n][0]), dict(st[n][1])
            mem = re.match(r"(-?\d+)\((\w+)\)$", a[1]) if len(a) == 2 else None
            if mem and mem.group(2) in const and const[mem.group(2)] + int(mem.group(1)) == slot:
                rows.add(("slot-access", hex(i["ad"]), op, "-"))
            if op in W and mem:
                if mem.group(2) in p:
                    d = int(mem.group(1))
                    for k in p[mem.group(2)]:
                        rng = "unknown" if k == "U" else (("ge", k[1] + d) if isinstance(k, tuple) else (k + d, k + d + W[op] - 1))
                        rows.add(("store", hex(i["ad"]), op, rng))
                if a[0] in p:
                    rows.add(("escape", hex(i["ad"]), f"{op} stores P-derived {a[0]}", "-"))
            call = op in ("jal", "jalr") and not (op == "jal" and a and a[0] == "zero")
            tail = op == "jr" and a and a[0] != "ra" or (op == "j" and i["tgt"] is not None and i["tgt"] not in idx)
            if (call or tail) and ARGS & set(p):
                callee = hex(i["tgt"]) if i["tgt"] is not None else "indirect"
                vals = ";".join(f"{r}=" + "|".join(sorted(str(x) for x in p[r])) for r in sorted(ARGS & set(p)))
                rows.add(("escape", hex(i["ad"]), f"call {callee} with {vals}", "-"))
            rd = a[0] if a and op not in NO_RD else None
            cval = pval = None
            try:
                if op in ("lui", "c.lui"):
                    cval = (imm_of(a[1]) << 12) & 0xffffffff
                elif op == "auipc":
                    cval = (i["ad"] + (imm_of(a[1]) << 12)) & 0xffffffff
                elif op in ("li", "c.li") and len(a) == 2:
                    cval = imm_of(a[1]) & 0xffffffff
                elif op in ("addi", "c.addi") and len(a) == 3 and a[1] in const:
                    cval = (const[a[1]] + imm_of(a[2])) & 0xffffffff
                elif op in ("mv", "c.mv") and len(a) == 2 and a[1] in const:
                    cval = const[a[1]]
            except ValueError:
                cval = None
            if op in ("lw", "c.lw") and mem and mem.group(2) in const and const[mem.group(2)] + int(mem.group(1)) == slot:
                pval = frozenset({0})
            elif op in ("mv", "c.mv") and len(a) == 2 and a[1] in p:
                pval = p[a[1]]
            elif op in ("addi", "c.addi") and len(a) == 3 and a[1] in p:
                imm = imm_of(a[2])
                pval = frozenset("U" if k == "U" else (("ge", k[1] + imm) if imm >= 0 else "U") if isinstance(k, tuple) else k + imm for k in p[a[1]])
            elif op in ("add", "sub", "sh1add", "sh2add", "sh3add", "c.add") and len(a) == 3 and (a[1] in p or a[2] in p):
                pval = frozenset({"U"})
            if call:
                for r in CALLER_SAVED:
                    const.pop(r, None); p.pop(r, None)
            elif rd:
                const.pop(rd, None); p.pop(rd, None)
                if cval is not None:
                    const[rd] = cval
                if pval is not None:
                    p[rd] = pval
            succ = []
            if op == "ret" or tail or (op == "jr"):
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
                if st[m] is None:
                    st[m] = (const, p); work.append(m); continue
                oc, op_ = st[m]
                nc = {r: v for r, v in oc.items() if const.get(r) == v}  # constants: keep agreeing only
                np_ = dict(op_)
                for r, v in p.items():
                    np_[r] = widen(set(np_.get(r, frozenset())) | set(v))
                # constants that disagree are dropped (sound: unknown); P sets only grow
                if nc != oc or np_ != op_:
                    st[m] = (nc, np_); work.append(m)
        if rows:
            out[fn] = sorted(rows, key=str)
    return out


def hit(row, t):
    kind, _, _, rng = row
    if kind == "escape" or rng == "unknown":
        return True
    if kind == "slot-access":
        return False
    if rng[0] == "ge":
        return t >= rng[1]
    return rng[0] <= t <= rng[1]


def main():
    slot = int(sys.argv[1], 16)
    targets = [int(x, 0) for x in sys.argv[2].split(",")]
    rep = census(parse(sys.argv[3]), slot)
    accessors = [fn for fn, rows in rep.items() if any(r[0] == "slot-access" for r in rows)]
    print(f"# functions accessing the slot word {hex(slot)}: {len(accessors)}")
    for fn, rows in rep.items():
        acc = [r for r in rows if r[0] == "slot-access"]
        hits = [r for r in rows if any(hit(r, t) for t in targets)]
        print(f"{fn}: slot accesses {[(r[1], r[2]) for r in acc]}" + ("" if hits else "; no hit"))
        for r in hits:
            print("   ", r)


if __name__ == "__main__":
    main()
