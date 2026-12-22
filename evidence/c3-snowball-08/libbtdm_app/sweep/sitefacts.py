#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-site facts for the bt-sweep census (local triage input; its output holds instruction text,
so it is written under local/ and never committed).

For every one-way site that tools/partial_classes.py lists for a body, this records:
- the branch mnemonic, its operand registers and its two successors;
- the arm(s) no case took, and the arm(s) that only beyond-domain cases took;
- for each tested register, the definitions that reach the site over the body's control-flow
  graph (reaching definitions; an indirect jump that is not a return or a tail call goes to every
  label, so it fails closed), each described as: an incoming argument, a callee's return (named
  callee, or an r_*_funcs table slot resolved to its stub name ip_slot_N / mod_slot_N /
  plf_slot_N), a constant, a load (with its base described the same way), or a computed value.

    python3 -B sitefacts.py LIBBTDM_APP_A PC.json RC_DIR OUT.json   (riscv32-esp-elf-objdump on PATH)
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
      "bgt", "ble", "bgtu", "bleu"}
NODEST = BR | {"sw", "sh", "sb", "j", "jr", "ret", "fence", "ecall", "ebreak", "c.sw", "nop"}
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*)")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")
TABLES = {"r_ip_funcs_p": "ip", "r_modules_funcs_p": "mod", "r_plf_funcs_p": "plf"}


def listing(member_path, section, start):
    out = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", "-j", section, str(member_path)],
                         capture_output=True, text=True, check=True).stdout
    insns, labels, relocs = [], set(), {}
    for line in out.splitlines():
        m = re.match(r"^([0-9a-f]{8}) <(.+)>:$", line)
        if m:
            labels.add(int(m.group(1), 16) - start)
            continue
        r = RELOC.match(line)
        if r:
            if r.group(2) != "R_RISCV_RELAX":
                relocs.setdefault(int(r.group(1), 16) - start, (r.group(2), r.group(3)))
            continue
        m = INSN.match(line)
        if m:
            insns.append((int(m.group(1), 16) - start, m.group(2), m.group(3).strip()))
    insns = [x for x in insns if x[0] >= 0]
    return insns, labels, relocs


def ops_of(s):
    return [x.strip() for x in s.split(",")] if s else []


def cfg(insns, labels, relocs):
    offs = [o for o, _, _ in insns]
    succ = {}
    for i, (o, mn, ops) in enumerate(insns):
        nxt = offs[i + 1] if i + 1 < len(insns) else None
        m = re.search(r"\b([0-9a-f]+) <", ops)
        tgt = int(m.group(1), 16) if m else None
        if mn in BR:
            succ[o] = [x for x in (nxt, tgt) if x is not None]
        elif mn == "j":
            succ[o] = [tgt] if tgt is not None else []
            if relocs.get(o, ("",))[0] in ("R_RISCV_JAL",) and tgt is None:
                succ[o] = []
        elif mn == "ret":
            succ[o] = []
        elif mn == "jr":
            prev = insns[i - 1][0] if i else None
            tail = prev is not None and relocs.get(prev, ("",))[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")
            k = i - 1
            while not tail and k >= 0 and insns[k][0] not in labels and insns[k][1] not in BR | {"j"}:
                p = ops_of(insns[k][2])
                tail = insns[k][1] == "addi" and p[:2] == ["sp", "sp"] and int(p[2], 0) > 0
                k -= 1
            succ[o] = [] if tail else sorted(x for x in labels if x >= 0)
        else:
            succ[o] = [nxt] if nxt is not None else []
    return succ


def dest(mn, ops):
    if mn in NODEST:
        return None
    if mn in ("jal", "jalr", "call"):
        return "CALL"
    p = ops_of(ops)
    return p[0] if p else None


def reaching(insns, succ, site, reg):
    """Offsets of the definitions of reg that reach site (ENTRY for the incoming value)."""
    idx = {o: i for i, (o, _, _) in enumerate(insns)}
    pred = {}
    for o, ss in succ.items():
        for s in ss:
            pred.setdefault(s, []).append(o)
    defs, seen, todo = set(), set(), list(pred.get(site, []))
    if site == 0:
        defs.add("ENTRY")
    while todo:
        o = todo.pop()
        if o in seen:
            continue
        seen.add(o)
        _, mn, ops = insns[idx[o]]
        d = dest(mn, ops)
        if d == reg or (d == "CALL" and reg in CALLER_SAVED):
            defs.add(o)
            continue
        if o == 0:
            defs.add("ENTRY")
        todo += pred.get(o, [])
    return defs


def describe(insns, succ, relocs, o, reg, depth=0):
    if o == "ENTRY":
        return f"arg:{reg}" if re.fullmatch(r"a[0-7]", reg) else f"entry:{reg}"
    idx = {x[0]: i for i, x in enumerate(insns)}
    _, mn, ops = insns[idx[o]]
    p = ops_of(ops)
    rel = relocs.get(o)

    def src(r):
        if depth > 5:
            return "deep"
        ds = reaching(insns, succ, o, r)
        out = sorted({describe(insns, succ, relocs, d, r, depth + 1) for d in ds})
        return out[0] if len(out) == 1 else "join(" + " | ".join(out) + ")"

    if mn in ("jal", "jalr", "call"):
        if reg not in ("a0", "a1"):
            return "clobbered-by-call"
        if rel and rel[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL"):
            return f"ret({rel[1]})"
        prev = insns[idx[o] - 1] if idx[o] else None
        if prev and prev[0] in relocs and relocs[prev[0]][0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT"):
            return f"ret({relocs[prev[0]][1]})"
        tr = p[-1] if p else "ra"
        tr = re.sub(r"^-?\d*\((\w+)\)$", r"\1", tr)
        return f"ret(*{src(tr)})"
    if mn in ("li", "c.li"):
        return f"const {int(p[1], 0)}"
    if mn == "lui":
        if rel:
            return f"&{rel[1]}"
        return f"const {int(p[1], 0) << 12}"
    if mn == "mv":
        return src(p[1])
    if mn in ("lw", "lh", "lhu", "lb", "lbu"):
        m = re.match(r"(-?\d+)\((\w+)\)", p[1])
        if rel and rel[0].startswith("R_RISCV_LO12"):
            return f"{mn} &{rel[1]}"
        base = src(m.group(2))
        off = int(m.group(1))
        mt = re.fullmatch(r"lw &(\w+)", base)
        if mt and mt.group(1) in TABLES and mn == "lw":
            return f"slot:{TABLES[mt.group(1)]}_slot_{off}"
        return f"{mn} {off}({base})"
    if mn == "addi" and rel and rel[0].startswith("R_RISCV_LO12"):
        return f"&{rel[1]}"
    if mn in ("addi", "andi", "zext.b", "zext.h", "sext.b", "sext.h", "slli", "srli", "srai", "xori", "ori",
              "seqz", "snez", "neg", "not"):
        imm = p[2] if len(p) > 2 else ""
        return f"{mn}{(' ' + imm) if imm else ''}({src(p[1])})"
    return f"computed:{mn}"


def main():
    lib, pc, rcdir, outp = Path(sys.argv[1]), json.load(open(sys.argv[2]))["bodies"], Path(sys.argv[3]), sys.argv[4]
    L = json.load(open(ROOT / "ledger/esp32c3.json"))["entries"]
    out = {}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(lib.resolve())], cwd=d, check=True)
        for body, v in sorted(pc.items()):
            e = L[body]
            insns, labels, relocs = listing(Path(d) / e["member"], e["section"], e.get("offset", 0))
            succ = cfg(insns, labels, relocs)
            idx = {x[0]: i for i, x in enumerate(insns)}
            rc = json.load(open(rcdir / f"{body}.json"))
            edges, bd = rc["conditional_branch_edges"], rc.get("beyond_domain_sites") or {}
            sites = {}
            for s, letter in v["sites"].items():
                so = int(s, 16)
                if so not in idx:
                    sites[s] = dict(letter=letter, kind="not-in-body")
                    continue
                _, mn, ops = insns[idx[so]]
                succs = succ[so]
                seen = {int(x, 16) for x in edges.get(s, edges.get(hex(so), []))}
                bdr = bd.get(s) or bd.get(hex(so))
                p = ops_of(ops)
                regs = [r for r in p[:-1] if re.fullmatch(r"[a-z][a-z0-9]*", r) and r != "zero"]
                sites[s] = dict(
                    letter=letter, insn=f"{mn} {', '.join(p[:-1])}", mn=mn, regs=p[:-1],
                    fall=succs[0] if succs else None, target=succs[1] if len(succs) > 1 else None,
                    seen=sorted(seen), missing=[x for x in succs if x not in seen],
                    beyond=dict(outcomes=bdr["outcomes"], reasons=bdr["reasons"]) if bdr else None,
                    prov={r: sorted({describe(insns, succ, relocs, dd, r) for dd in reaching(insns, succ, so, r)})
                          for r in regs})
            out[body] = dict(member=e["member"], runs_from=e.get("runs_from", "flash"), sites=sites)
    Path(outp).write_text(json.dumps(out, indent=1) + "\n")
    print(len(out), sum(len(v["sites"]) for v in out.values()))


if __name__ == "__main__":
    main()
