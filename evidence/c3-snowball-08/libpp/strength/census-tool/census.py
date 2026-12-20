#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Field-store census, fail closed (C3 snowball 08).

    python3 census.py OFFSET [--only NAMES_FILE] [--typed TYPED_FILE] listing.dis [...]

For every `s{b,h,w} rX,OFFSET(rB)` with rB != sp, the provenance of rB is followed backwards over the
function's control-flow graph (every predecessor path, branches included) through any number of hops:
mv/addi chains, base + index adds, loads through another register, and stack spills (an
`lw rB,N(sp)` is matched to every `sw rY,N(sp)` that reaches it on some path).

  cleared    on every path the base resolves to one named non-buffer object:
               - the address of a global/anchor (relocation in a flash object; <symbol> annotation in
                 a ROM listing): the store is into that static object;
               - a pointer loaded from a global listed in TYPED_FILE ("name  pointee type, source"),
                 i.e. a global whose pointee type has been established and is not a buffer;
               - either of those plus a computed index (mul/slli/li);
               - a constant MMIO page (lui 0x60000-0x600ff).
             The provenance chain is printed.
  candidate  anything else: an argument, a call's return value, a pointer loaded through a field, a
             pointer from an untyped global, a constant non-MMIO base, paths that disagree, or the
             hop/path limit. Fail closed: candidates are always printed and never dropped.

--only NAMES_FILE restricts the census to the functions named in the file (used for ROM listings:
the bound functions and those reachable from them)."""
import re
import sys

MAX_HOPS = 16
MAX_ORIGINS = 16
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(?:(?:[0-9a-f]{2} ){2,4}\s*|[0-9a-f]{4,8}\s+)?(\S+)\s*(.*)$")
FUNC = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")
LOADS = ("lw", "c.lw", "c.lwsp", "lh", "lhu", "lb", "lbu")
STORES = ("sw", "sh", "sb", "c.sw", "c.swsp")
CALLS = ("jal", "jalr", "call", "c.jal", "c.jalr")
CALLER_SAVED = {"ra", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "t0", "t1", "t2", "t3", "t4", "t5", "t6"}
TYPED = {}
DSYMS = {}


def parse(path):
    funcs, fn = {}, None
    for raw in open(path):
        line = raw.rstrip("\n")
        m = FUNC.match(line.strip())
        if m:
            if not m.group(2).startswith("."):
                fn = m.group(2)
                funcs[fn] = []
            continue
        if fn is None:
            continue
        if "R_RISCV" in line:
            parts = line.split()
            if funcs[fn] and len(parts) >= 3:
                funcs[fn][-1]["relocs"].append((parts[1], parts[2]))
            continue
        m = INSN.match(line)
        if not m:
            continue
        op, rest = m.group(2), m.group(3)
        annot = re.search(r"<([^>+]+)(?:\+0x[0-9a-f]+)?>", rest)
        tgt = re.search(r"\b([0-9a-f]+) <", rest)
        args = [x.strip() for x in rest.split("#")[0].split("<")[0].split(",") if x.strip()]
        funcs[fn].append({"op": op, "args": args, "relocs": [], "annot": annot.group(1) if annot else None,
                          "addr": int(m.group(1), 16), "target": int(tgt.group(1), 16) if tgt else None,
                          "text": f"{op} {','.join(args)}"})
    return funcs


def predecessors(body):
    at = {insn["addr"]: i for i, insn in enumerate(body)}
    preds = [[] for _ in body]
    for i, insn in enumerate(body):
        op, a = insn["op"], insn["args"]
        cond = (op.startswith("b") and op not in ("bset", "bclr")) or op in ("c.beqz", "c.bnez")
        uncond = op in ("j", "c.j") or (op == "jal" and a[:1] == ["zero"])
        end = op in ("ret", "jr", "c.jr", "mret", "tail") or (op == "jalr" and a[:1] == ["zero"])
        if (cond or uncond) and insn["target"] in at:
            preds[at[insn["target"]]].append(i)
        if not (uncond or end) and i + 1 < len(body):
            preds[i + 1].append(i)
    return preds


def dest(insn):
    op, a = insn["op"], insn["args"]
    if not a or op in STORES or op in CALLS or op.startswith(("b", "c.b", "j", "c.j")) or op in ("ret", "fence", "ecall", "ebreak"):
        return None
    return a[0]


def sym_of(insn):
    return next((s for k, s in insn["relocs"] if "LO12" in k or "HI20" in k or "PCREL" in k), None) or insn["annot"]


def merge(origins):
    if not origins:
        return "candidate", ["(no path)"]
    named = {o[1][-1] for o in origins if o[0] == "cleared"}
    if all(o[0] == "cleared" for o in origins) and len(named) == 1:
        return origins[0]
    worst = next((o for o in origins if o[0] == "candidate"), origins[0])
    return "candidate", (["(paths disagree)"] if len(origins) > 1 else []) + worst[1]


class Walker:
    def __init__(self, body):
        self.body, self.preds = body, predecessors(body)
        self.memo = {}

    def entry(self, reg):
        return "candidate", [f"argument {reg}" if re.match(r"a[0-7]$", reg) else f"{reg} on entry"]

    def walk(self, idx, visit, at_entry):
        """Search back from body[idx] over all paths; visit(j) returns an origin or None to keep going."""
        origins, stack, seen = [], list(self.preds[idx]), set()
        if not self.preds[idx]:
            origins.append(at_entry())
        while stack:
            if len(origins) >= MAX_ORIGINS:
                return [("candidate", ["(path limit)"])]
            j = stack.pop()
            if j in seen:
                continue
            seen.add(j)
            r = visit(j)
            if r is not None:
                origins.append(r)
            elif not self.preds[j]:
                origins.append(at_entry())
            else:
                stack.extend(self.preds[j])
        return origins

    def at(self, idx, reg, hops=0):
        """Memoised per (idx, reg). A query met again while still being answered (a cycle through a
        loop) is a candidate, so memoisation can only make the result more conservative."""
        if hops > MAX_HOPS:
            return "candidate", ["(hop limit)"]
        key = (idx, reg)
        if key in self.memo:
            return self.memo[key] or ("candidate", ["(cycle)"])
        self.memo[key] = None
        r = merge(self.walk(idx, lambda j: self.define(j, reg, hops), lambda: self.entry(reg)))
        self.memo[key] = r
        return r

    def stack_slot(self, idx, off, hops):
        def visit(j):
            insn = self.body[j]
            if insn["op"] in STORES and len(insn["args"]) > 1 and insn["args"][1] == f"{off}(sp)":
                if insn["op"] not in ("sw", "c.swsp"):
                    return "candidate", [insn["text"] + " (partial-width spill)"]
                k, chain = self.at(j, insn["args"][0], hops + 1)
                return k, [f"spill {insn['text']}"] + chain
            if insn["args"][:1] == ["sp"] and insn["op"] in ("addi", "c.addi16sp", "mv"):
                return "candidate", ["(sp changed between spill and reload)"]
            return None
        return merge(self.walk(idx, visit, lambda: ("candidate", [f"stack slot {off}(sp) not written in this function"])))

    def define(self, j, reg, hops):
        """None if body[j] leaves REG alone; else REG's provenance just after body[j]."""
        insn = self.body[j]
        op, a = insn["op"], insn["args"]
        if op in CALLS and not (op == "jal" and a[:1] == ["zero"]):
            if reg not in CALLER_SAVED:
                return None
            callee = next((s for k, s in insn["relocs"] if "CALL" in k or "JAL" in k), None)
            if callee is None and j > 0:
                callee = next((s for k, s in self.body[j - 1]["relocs"] if "CALL" in k), None)
            return "candidate", [f"{reg} after call to {callee or 'indirect'}"]
        if dest(insn) != reg:
            return None
        text, sym = insn["text"], sym_of(insn)
        if op in ("lui", "c.lui", "auipc"):
            if sym:
                return "cleared", [f"global {sym}"]
            imm = int(a[1], 0) if len(a) > 1 and re.match(r"(0x[0-9a-f]+|\d+)$", a[1]) else None
            if op != "auipc" and imm is not None and 0x60000 <= imm <= 0x600ff:
                return "cleared", [f"MMIO page {a[1]}"]
            if op != "auipc" and imm is not None and 0x3fc80 <= imm <= 0x3fcff:
                return "cleared", [f"const {imm << 12:#x}"]
            return "candidate", [text + " (unnamed constant base)"]
        if op in ("li", "c.li"):
            return "candidate", [text + " (constant base)"]
        if op in ("addi", "c.addi", "mv", "c.mv", "c.addi4spn"):
            src = a[1] if len(a) > 1 else a[0]
            if sym and op in ("addi", "mv", "c.addi"):
                return "cleared", [f"global {sym}"]
            if src == "sp":
                return "candidate", [text + " (stack object)"]
            k, chain = self.at(j, src, hops + 1)
            if k == "cleared" and chain[-1].startswith("const ") and op in ("addi", "c.addi"):
                v = int(chain[-1].split()[1], 16) + int(a[-1], 0)
                name = DSYMS.get(v)
                return "cleared", [text] + chain[:-1] + ([f"global {name}"] if name else [f"const {v:#x}"])
            if k == "cleared" and chain[-1].startswith("const "):
                return "cleared", [text] + chain
            return k, [text] + chain
        if op in ("slli", "c.slli", "srli", "srai", "andi", "mul", "sub"):
            return "candidate", [text + " (computed, not a base)"]
        if op in ("add", "c.add"):
            srcs = a[1:3] if op == "add" else [a[0], a[1]]
            res = [self.at(j, s, hops + 1) for s in srcs]
            named = [r for r in res if r[0] == "cleared"]
            if len(named) == 1:
                other = res[1 - res.index(named[0])]
                if any("(computed" in c or "(constant base)" in c for c in other[1]):
                    return "cleared", [text + " (named base + index)"] + named[0][1]
            return "candidate", [text] + [c for r in res for c in r[1]][:6]
        if op in LOADS:
            m = re.match(r"(-?\d+)\(([a-z0-9]+)\)", a[1]) if len(a) > 1 else None
            if not m:
                return "candidate", [text + " (unparsed load)"]
            off, base = int(m.group(1)), m.group(2)
            if base == "sp":
                k, chain = self.stack_slot(j, off, hops)
                return k, [text] + chain
            g = sym
            if g is None:
                k, chain = self.at(j, base, hops + 1)
                if k == "cleared" and chain[-1].startswith("global ") and off == 0 \
                        and all(not c.startswith(("lw", "lh", "lb")) for c in chain[:-1]):
                    g = chain[-1][len("global "):]
                elif k == "cleared" and chain[-1].startswith("const "):
                    v = int(chain[-1].split()[1], 16) + off
                    g = DSYMS.get(v)
                    if g is None:
                        return "candidate", [text + f" (pointer in unnamed static {v:#x})"] + chain
                    off = 0
            if g is not None and off == 0 or sym:
                if g in TYPED:
                    return "cleared", [text, f"pointer in global {g} ({TYPED[g]})"]
                return "candidate", [text + f" (pointer in untyped global {g})"]
            k, chain = self.at(j, base, hops + 1)
            return "candidate", [text + " (pointer from a field)"] + chain
        return "candidate", [text + " (unmodelled)"]


def main():
    argv = sys.argv[1:]
    off = int(argv.pop(0), 0)
    only = None
    while argv and argv[0].startswith("--"):
        flag, val = argv.pop(0), argv.pop(0)
        if flag == "--only":
            only = set(open(val).read().split())
        elif flag == "--dsyms":
            for line in open(val):
                if not line.strip() or line.startswith("#"):
                    continue
                addr, name = line.split()
                DSYMS[int(addr, 16)] = name
        elif flag == "--typed":
            for line in open(val):
                if line.strip() and not line.startswith("#"):
                    name, _, why = line.strip().partition(" ")
                    TYPED[name] = why.strip()
    pat = re.compile(rf"{off}\(([a-z0-9]+)\)$")
    for path in argv:
        for fn, body in parse(path).items():
            if only is not None and fn not in only:
                continue
            w = None
            for i, insn in enumerate(body):
                if insn["op"] in STORES and len(insn["args"]) > 1:
                    m = pat.match(insn["args"][1])
                    if m and m.group(1) != "sp":
                        w = w or Walker(body)
                        kind, chain = w.at(i, m.group(1))
                        vreg = insn["args"][0]
                        value = "zero (NULL)" if vreg in ("zero", "x0") else " <- ".join(w.at(i, vreg)[1])[:160]
                        print(f"{path.rsplit('/', 1)[-1]}\t{fn}\t{insn['addr']:#x}\t{insn['text']}\t{kind}\t{' <- '.join(chain)}\tVALUE: {value}")


if __name__ == "__main__":
    main()
