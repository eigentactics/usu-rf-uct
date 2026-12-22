#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-site facts for the bt-strength census (local triage; never commits disassembly).
usage: facts.py KEYS EXEMPT_JSON RC_DIR REACH_JSON AR_DIR OUT_JSON"""
import json, re, subprocess, sys, collections
from pathlib import Path

keys = [l.strip() for l in open(sys.argv[1]) if l.strip()]
ex = json.load(open(sys.argv[2]))
rcdir = Path(sys.argv[3]); reach = json.load(open(sys.argv[4]))["bodies"]; ar = Path(sys.argv[5])
L = json.load(open(Path(__file__).resolve().parents[5] / "ledger/esp32c3.json"))["entries"]
OD = "riscv32-esp-elf-objdump"
INS = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
REL = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz", "bgt", "ble", "bgtu", "bleu"}


def disasm(member, section):
    out = subprocess.run([OD, "-dr", "-j", section, str(ar / member)], capture_output=True, text=True).stdout
    ins, rel = [], collections.defaultdict(list)
    for line in out.splitlines():
        m = REL.match(line)
        if m:
            rel[int(m.group(1), 16)].append((m.group(2), m.group(3)))
            continue
        m = INS.match(line)
        if m:
            ops = re.sub(r"\s*#.*$", "", m.group(4)).strip()
            ins.append((int(m.group(1), 16), len(m.group(2)) // 2, m.group(3), ops))
    return ins, rel


def regs_written(op, ops):
    if op in BR or op in ("j", "ret", "jr", "c.j", "sw", "sh", "sb", "c.sw"):
        return []
    if op in ("jal", "jalr", "call"):
        return ["ra", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "t0", "t1", "t2", "t3", "t4", "t5", "t6"]
    parts = [p.strip() for p in ops.split(",")]
    return parts[:1] if parts and parts[0] else []


def provenance(ins, rel, idx, reg, depth=0):
    """Straight-line backward def of reg before ins[idx] (crude)."""
    for j in range(idx - 1, -1, -1):
        a, size, op, ops = ins[j]
        if reg in regs_written(op, ops):
            parts = [p.strip() for p in ops.split(",")]
            syms = [s for t, s in rel.get(a, []) if t != "R_RISCV_RELAX"]
            if op in ("jal", "jalr", "call"):
                callee = [s for t, s in rel.get(a, []) if t in ("R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL")]
                if not callee and op == "jalr":
                    tr = parts[0] if parts and parts[0] not in ("ra",) else (parts[1] if len(parts) > 1 else parts[0])
                    tr = re.sub(r"^\d*\((\w+)\)$", r"\1", tr)
                    return f"ret(*{provenance(ins, rel, j, tr, depth + 1)})" if depth < 4 else "ret(indirect)"
                return f"ret({callee[0] if callee else 'indirect'})"
            if op == "mv" and depth < 4:
                return provenance(ins, rel, j, parts[1], depth + 1)
            if op in ("lw", "lbu", "lhu", "lb", "lh"):
                m = re.match(r"(-?\d+)\((\w+)\)", parts[1])
                base = provenance(ins, rel, j, m.group(2), depth + 1) if m and depth < 4 else "?"
                return f"{op} {m.group(1) if m else '?'}({base})" + (f"[{syms[0]}]" if syms else "")
            if op in ("lui",) and syms:
                return f"&{syms[0]}"
            if op in ("li",):
                return f"const {parts[1]}"
            if op in ("addi", "andi", "zext.b", "zext.h", "slli", "srli", "sext.b", "sext.h", "xori", "ori") and depth < 4:
                src = parts[1] if len(parts) > 1 else "?"
                return f"{op}({provenance(ins, rel, j, src, depth + 1)})" + (f"[{syms[0]}]" if syms else "")
            return f"{op} {ops}"
    if reg.startswith("a") and reg[1:].isdigit():
        return f"arg:{reg}"
    return f"entry:{reg}"


def assert_arm(ins, rel, start):
    """Does the block at start call through r_plf_funcs_p (assert slot) before control leaves?"""
    pos = next((i for i, x in enumerate(ins) if x[0] == start), None)
    if pos is None:
        return "outside"
    saw_plf = False
    for a, size, op, ops in ins[pos:pos + 16]:
        if any(s.startswith("r_plf_funcs_p") for t, s in rel.get(a, [])):
            saw_plf = True
        if op in ("jalr",) and saw_plf:
            return "assert"
        if op in ("jal", "call") or op == "jalr":
            callee = [s for t, s in rel.get(a, []) if "CALL" in t or t == "R_RISCV_JAL"]
            if callee and "assert" in callee[0]:
                return "assert"
        if op in BR or op in ("j", "ret", "jr"):
            break
    return "plain"


out = {}
for k in keys:
    n = k.split("::")[-1]
    e = L[k]
    name = n.split("@")[0]
    ins, rel = disasm(e["member"], e["section"])
    rc = json.load(open(rcdir / f"{name}.json"))
    edges = rc["conditional_branch_edges"]
    b = reach.get(n) or reach.get(f"{e['member']}:{n}") or {}
    sites = {}
    for s in ex[name]["sites"]:
        si = int(s, 16)
        pos = next((i for i, x in enumerate(ins) if x[0] == si), None)
        if pos is None:
            sites[s] = {"kind": "not-in-body"}
            continue
        a, size, op, ops = ins[pos]
        parts = [p.strip() for p in ops.split(",")]
        tgt = None
        for t, sym in rel.get(a, []):
            if "BRANCH" in t:
                lab = sym
                tgt = next((x[0] for x in ins if False), None)
        m = re.match(r"([0-9a-f]+)\s*<", parts[-1])
        tgt = int(m.group(1), 16) if m else None
        ft = a + size
        seen = {int(x, 16) for x in edges.get(f"0x{si:x}", edges.get(s, []))}
        missing = [t for t in (ft, tgt) if t is not None and t not in seen]
        regs = [p for p in parts[:-1] if re.fullmatch(r"[a-z][a-z0-9]+", p) and p != "zero"]
        sites[f"0x{si:x}"] = {
            "insn": f"{op} {', '.join(parts[:-1])}",
            "seen": [f"0x{x:x}" for x in sorted(seen)],
            "missing": [f"0x{x:x}" for x in missing],
            "missing_kind": [assert_arm(ins, rel, t) for t in missing],
            "prov": {r: provenance(ins, rel, pos, r) for r in regs},
        }
    out[k] = {"member": e["member"], "runs_from": e.get("runs_from", "flash"), "coverage": e["coverage"],
              "branch_coverage": e["branch_coverage"], "comment": ex[name]["comment"],
              "in_edges": b.get("in_edges", []), "in_edge_sections": b.get("in_edge_sections", []),
              "sites": sites}
Path(sys.argv[6]).write_text(json.dumps(out, indent=1))
print(len(out), sum(len(v["sites"]) for v in out.values()))
