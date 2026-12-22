# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Anchor- and addend-aware writer census for chosen phy_param bytes (libphy desk, 2026-12-21).

usage: python3 -I phyparam_writers.py OFF[,OFF...] ARCHIVE.a [ARCHIVE.a ...]
       (riscv32-esp-elf-objdump/-readelf/-ar on PATH; e.g. 230,239 libphy.a libbtbb.a ...)

Per function, a forward dataflow over the function's CFG (fall-through, branch and jump targets
from objdump's resolved addresses; fixed point) tracks which registers may hold phy_param + K:
- seeds: `lui` carrying R_RISCV_HI20 (a %hi-only value: not an address, never an escape; a store
  through it without LO12_S is reported unknown), and `addi`/`mv` carrying R_RISCV_LO12_I (a full
  address), on `phy_param`, or on the
  defining object's section symbol / .LANCHORn at phy_param's address, plus the addend
  (anchor- and addend-aware; loads carrying LO12_I read a value and do not seed);
- propagation: `mv`, `addi` (K + imm), `add`/`sub`/`sh?add` with a derived operand (K unknown);
- kills: any other write of the register, and a0-a7/t0-t6/ra at a call;
- widening: an increasing K becomes "K >= m"; a decreasing or oversized one becomes unknown.
Reported per function:
  store   sb/sh/sw through a derived base: bytes written (exact, ">= m", or unknown);
  direct  sb/sh/sw carrying R_RISCV_LO12_S on phy_param/anchor (addend + width);
  escape  a derived value stored to memory, or live in a0-a7 at a call or tail jump.
A target byte is hit by a store/direct row whose range can include it, an unknown row, or any
escape. Hits are read by hand (README-desk.md). Missing CFG edges are the only unsound part:
indirect jumps (jr other than ret/tail) are reported as `indirect-jump` rows so they are seen.
"""
import collections, re, subprocess, sys, tempfile
from pathlib import Path

PP_SIZE = 844  # phy_param: libphy.a(phy_init.o) .data.phy_param, OBJECT size 0x34c
W = {"sb": 1, "sh": 2, "sw": 4}
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
ARGS = {f"a{i}" for i in range(8)}
NO_RD = set(W) | {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz",
                  "bgtz", "bgt", "ble", "bgtu", "bleu", "j", "jr", "ret", "fence", "ecall", "ebreak",
                  "nop", "c.nop", "sbreak", "wfi", "csrw", "csrs", "csrc", "csrwi", "csrsi", "csrci"}


def anchors_for(obj):
    """names that denote phy_param + 0 in this object (symbol, its section, .LANCHORn aliases)."""
    syms = subprocess.run(["riscv32-esp-elf-readelf", "-sW", str(obj)], capture_output=True, text=True).stdout
    secs = subprocess.run(["riscv32-esp-elf-readelf", "-SW", str(obj)], capture_output=True, text=True).stdout
    names, ndx, val = {"phy_param"}, None, None
    rows = [l.split() for l in syms.splitlines()]
    for f in rows:
        if len(f) >= 8 and f[7] == "phy_param" and f[6] != "UND":
            ndx, val = f[6], int(f[1], 16)
    if ndx is None:
        return names
    for f in rows:
        if len(f) >= 8 and f[6] == ndx and int(f[1], 16) == val and (f[7].startswith(".LANCHOR") or f[3] == "SECTION"):
            names.add(f[7])
    for l in secs.splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", l)
        if m and m.group(1) == ndx and val == 0:
            names.add(m.group(2))
    return names


def parse(obj):
    dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", str(obj)],
                         capture_output=True, text=True).stdout
    funcs = collections.OrderedDict(); cur = None; last = None; sec = None
    for line in dis.splitlines():
        m = re.match(r"^Disassembly of section (\S+):$", line)
        if m:
            sec = m.group(1); cur = None; continue
        m = re.match(r"^([0-9a-f]{8}) <([^>]+)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                cur = (sec, m.group(2)); funcs[cur] = []
            continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)$", line)
        if m and last is not None:
            last["rel"].append((m.group(2), m.group(3))); continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$", line)
        if m and cur:
            args = m.group(3).split("#")[0]
            tgt = re.search(r"\b([0-9a-f]+) <", args)
            args = re.sub(r"\s*<[^>]*>", "", args).strip()
            last = {"ad": int(m.group(1), 16), "op": m.group(2), "a": [x.strip() for x in args.split(",")] if args else [],
                    "tgt": int(tgt.group(1), 16) if tgt else None, "rel": []}
            funcs[cur].append(last)
    return funcs


def relk(rel, names):
    for t, s in rel:
        if t in ("R_RISCV_HI20", "R_RISCV_LO12_I", "R_RISCV_LO12_S"):
            m = re.match(r"([^+-]+)([+-]0x[0-9a-f]+)?$", s)
            if m and m.group(1) in names:
                return t, int(m.group(2), 16) if m.group(2) else 0
    return None


def is_call(i):
    return i["op"] in ("jal", "jalr", "call") or any(t == "R_RISCV_CALL" for t, _ in i["rel"])


def is_tail(i):
    return i["op"] == "tail" or (i["op"] == "jr" and i["a"] and i["a"][0] != "ra") or \
        (i["op"] == "j" and any(t in ("R_RISCV_CALL", "R_RISCV_JAL") and not s.startswith(".L") for t, s in i["rel"]))


def full(regs):
    """registers that may hold a full phy_param address (not only its %hi part)."""
    return {r for r, v in regs.items() if any(not (isinstance(x, tuple) and x[0] == "hi") for x in v)}


def add(v, imm):
    if v is None or (isinstance(v, tuple) and v[0] == "hi"):
        return None
    if isinstance(v, tuple):
        return ("ge", v[1] + imm) if imm >= 0 else None
    return v + imm


def merge(old, new):
    """join two value sets for one register, widening growing exact values."""
    out = set(old) | set(new)
    his = {x for x in out if isinstance(x, tuple) and x[0] == "hi"}
    out -= his
    if None in out:
        return frozenset({None} | his)
    if not out:
        return frozenset(his)
    ints = sorted(x for x in out if isinstance(x, int))
    ges = [x[1] for x in out if isinstance(x, tuple)]
    if len(ints) > 24 or any(x > PP_SIZE + 64 or x < -64 for x in ints):
        lo = min(ints + ges)
        return frozenset({("ge", lo)} | his)
    if ges:
        lo = min(ges + ints)
        return frozenset({("ge", lo)} | his)
    return frozenset(out | his)


def census(funcs, names):
    report = {}
    for key, ins in funcs.items():
        idx = {i["ad"]: n for n, i in enumerate(ins)}
        state = [None] * len(ins); state[0] = {} if ins else None
        work = [0] if ins else []
        rows = set()
        while work:
            n = work.pop()
            i, regs = ins[n], dict(state[n])
            op, a = i["op"], i["a"]
            rk = relk(i["rel"], names)
            # observations
            if op in W and len(a) == 2:
                m = re.match(r"(-?\d+)\((\w+)\)$", a[1])
                if rk and rk[0] == "R_RISCV_LO12_S":
                    rows.add(("direct", hex(i["ad"]), op, (rk[1], rk[1] + W[op] - 1)))
                elif m and m.group(2) in regs:
                    d = int(m.group(1))
                    for k in regs[m.group(2)]:
                        rng = "unknown" if k is None or (isinstance(k, tuple) and k[0] == "hi") else (("ge", k[1] + d) if isinstance(k, tuple) else (k + d, k + d + W[op] - 1))
                        rows.add(("store", hex(i["ad"]), op, rng))
                if a[0] in full(regs):
                    rows.add(("escape", hex(i["ad"]), op + " stores a derived value", "-"))
            if (is_call(i) or is_tail(i)) and ARGS & full(regs):
                callee = next((s for t, s in i["rel"] if t in ("R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL")), "indirect")
                vals = ";".join(f"{r}=" + "|".join(sorted(str(x) for x in regs[r])) for r in sorted(ARGS & full(regs)))
                rows.add(("escape", hex(i["ad"]), f"call {callee} with {vals}", "-"))
            if op == "jr" and a and a[0] != "ra" and not is_tail(i):
                rows.add(("indirect-jump", hex(i["ad"]), op, "-"))
            # transfer
            rd = a[0] if a and op not in NO_RD and not op.startswith("b") else None
            val = None
            if rk and rk[0] == "R_RISCV_HI20" and op == "lui":
                val = frozenset({("hi", rk[1])})
            elif rk and rk[0] == "R_RISCV_LO12_I" and op in ("addi", "mv"):
                val = frozenset({rk[1]})
            elif op == "mv" and len(a) == 2 and a[1] in regs:
                val = regs[a[1]]
            elif op == "addi" and len(a) == 3 and a[1] in regs:
                val = frozenset(add(k, int(a[2], 0)) for k in regs[a[1]])
            elif op in ("add", "sub", "sh1add", "sh2add", "sh3add") and len(a) == 3 and (a[1] in regs or a[2] in regs):
                val = frozenset({None})
            if is_call(i):
                for r in CALLER_SAVED:
                    regs.pop(r, None)
            elif rd:
                regs.pop(rd, None)
                if val is not None:
                    regs[rd] = val
            succ = []
            if op in ("ret",) or is_tail(i) or (op == "jr" and not is_call(i)):
                pass
            elif op == "j" and i["tgt"] is not None:
                succ = [i["tgt"]]
            else:
                if n + 1 < len(ins):
                    succ.append(ins[n + 1]["ad"])
                if (op.startswith("b") and op not in ("bseti", "bclri", "binvi", "bexti")) and i["tgt"] is not None:
                    succ.append(i["tgt"])
            for s in succ:
                m = idx.get(s)
                if m is None:
                    continue
                if state[m] is None:
                    state[m] = dict(regs); work.append(m); continue
                changed = False
                new = dict(state[m])
                for r, v in regs.items():
                    mv = merge(new.get(r, frozenset()), v)
                    if mv != new.get(r):
                        new[r] = mv; changed = True
                if changed:
                    state[m] = new; work.append(m)
        if rows:
            report[key] = sorted(rows, key=str)
    return report


def hit(row, t):
    kind, _, _, rng = row
    if kind in ("escape", "indirect-jump") or rng == "unknown":
        return True
    if rng[0] == "ge":
        return t >= rng[1]
    return rng[0] <= t <= rng[1]


def main():
    targets = [int(x, 0) for x in sys.argv[1].split(",")]
    for arch in sys.argv[2:]:
        nfun = 0
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["riscv32-esp-elf-ar", "x", str(Path(arch).resolve())], cwd=td, check=True)
            for obj in sorted(Path(td).glob("*.o")):
                rep = census(parse(obj), anchors_for(obj))
                nfun += len(rep)
                for (sec, fn), rows in rep.items():
                    hits = [r for r in rows if any(hit(r, t) for t in targets)]
                    if hits:
                        print(f"{Path(arch).name}({obj.name}) {sec} {fn}:")
                        for r in hits:
                            print("   ", r)
        print(f"# {Path(arch).name}: {nfun} functions write through or pass a phy_param-derived register")


if __name__ == "__main__":
    main()
