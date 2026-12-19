# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per retail call site: does the caller read the callee's result (a0) after the call?
usage: a0use.py DISASSEMBLY OUT_JSON  ->  {caller: {callee: "used"|"unused"}} (any site used => used)."""
import json, re, sys
L = open(sys.argv[1]).read().splitlines()
INS = re.compile(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$")
rows, fn = [], None
for l in L:
    m = re.match(r"^[0-9a-f]+ <([^>]+)>:$", l)
    if m:
        if not m.group(1).startswith("."): fn = m.group(1)
        continue
    r = re.search(r"R_RISCV_CALL(?:_PLT)?\t(\S+)", l)
    if r and rows: rows[-1]["call"] = r.group(1); continue
    m = INS.match(l)
    if m and fn and "R_RISCV" not in l: rows.append({"fn": fn, "op": m.group(2), "args": m.group(3).split("#")[0].strip(), "call": None})
def regs(args): return [a.strip() for a in re.split(r"[,()]", args) if a.strip()]
out = {}
for i, r in enumerate(rows):
    if not r["call"] or r["op"] != "auipc": continue
    callee, fn = r["call"], r["fn"]
    j = i + 1
    if j < len(rows) and rows[j]["op"] in ("jalr", "jr") and rows[j]["fn"] == fn:
        if rows[j]["op"] == "jr": verdict = "used"   # tail call: the result is the caller's result
        else:
            verdict = None
            for k in range(j + 1, len(rows)):
                n = rows[k]
                if n["fn"] != fn: verdict = "used"; break
                rr = regs(n["args"])
                if n["op"] == "ret": verdict = "used"; break
                if n["op"] in ("jal", "jalr") or n["op"].startswith(("b", "j")):
                    verdict = "used" if "a0" in rr[1:] or ("a0" in rr and not n["op"].startswith("j")) else "used"; break
                dst, srcs = (rr[0], rr[1:]) if rr and not n["op"].startswith(("s", "b")) else (None, rr)
                if n["op"].startswith("s") and n["op"] in ("sw", "sh", "sb"): dst, srcs = None, rr
                if "a0" in srcs: verdict = "used"; break
                if dst == "a0": verdict = "unused"; break
            verdict = verdict or "used"
        prev = out.setdefault(fn, {}).get(callee)
        out[fn][callee] = "used" if "used" in (prev, verdict) else verdict
json.dump(out, open(sys.argv[2], "w"), indent=1)
u = sum(v == "unused" for d in out.values() for v in d.values()); print("call pairs:", sum(len(d) for d in out.values()), "unused:", u)
