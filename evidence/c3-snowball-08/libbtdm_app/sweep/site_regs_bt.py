#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Body-side check for PROOF-constant-args-bt.md (bt-sweep, 2026-12-22): libphy/sweep/site_regs.py
(review 84's class F checker, with its review fixes D, I and K) carried over to libbtdm_app.a, plus a
check of the branch's second operand and an outcome check over every constant the real call sites pass.

For each (body, site, tested register, incoming argument, second operand, in-domain successor) it builds
the body's control-flow graph from the pinned libbtdm_app.a listing (fall-through, branch and jump
targets; an indirect jump other than a return or a tail call goes to every label, which fails closed)
and checks:
  D  the entry copy (the one `mv reg, arg`; none when the register is the argument itself) lies on
     every path from entry to the site; I: no write of the argument register (a call counts) lies on a
     path from entry to the copy, and the copy lies on no cycle;
  K  no other write of the tested register reaches the site (for an a/t register every call counts;
     callee-saved s registers survive calls, RISC-V psABI). As in review 84, the check runs on the graph
     without the site's other arm (induction: if the site always sees an in-set value, that arm never
     runs, so writes reachable only through it do not count);
  C  the second operand, when it is a register, is defined only by `li` of the listed constant on
     every path reaching the site (no entry value, no other definition);
  O  for every value of the argument that screen (ii) records at the body's real call sites
     (oracle/rv32/btdm_caller_args.json; the body must be constrained, and every site must pass a
     constant in that register), the branch goes to the in-domain successor.
Output: one row per site (offsets and values only, no instruction text). Exit 1 if any check fails,
or if any control passes.

    python3 -B site_regs_bt.py LIBBTDM_APP_A > site-regs-bt.out.txt   (riscv32-esp-elf-objdump on PATH)"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

# (member, body, site, tested register, incoming argument, (second register, constant) or None, operand
#  order ("arg-first" if the argument is the branch's first operand), in-domain successor)
SITES = [
    ("ke_event.o", "r_ke_event_callback_set", 0x0e, "a0", "a0", ("a5", 14), "const-first", 0x12),
    ("ke_event.o", "r_ke_event_callback_set", 0x4c, "s0", "a0", ("a5", 14), "const-first", 0x14),
    ("ke_event.o", "r_ke_event_clear", 0x0c, "a0", "a0", ("a5", 14), "const-first", 0x2a),
    ("ke_event.o", "r_ke_event_clear", 0x38, "s0", "a0", ("a5", 14), "const-first", 0x3c),
    ("ke_event.o", "r_ke_event_set", 0x0c, "a0", "a0", ("a5", 14), "const-first", 0x2a),
    ("ke_event.o", "r_ke_event_set", 0x38, "s0", "a0", ("a5", 14), "const-first", 0x3c),
    ("llc.o", "r_llc_proc_err_ind", 0x2a, "a1", "a1", ("a5", 1), "const-first", 0x46),
    ("llc.o", "r_llc_proc_get", 0x1c, "a1", "a1", ("a5", 1), "const-first", 0x38),
    ("llc.o", "r_llc_proc_reg", 0x46, "s0", "a1", ("a5", 1), "const-first", 0x66),
    ("llc.o", "r_llc_proc_timer_pause_set", 0x2e, "a1", "a1", ("a4", 1), "const-first", 0x4a),
    ("llc.o", "r_llc_proc_unreg", 0x42, "s0", "a1", ("a5", 1), "const-first", 0x62),
    ("lld_con.o", "r_lld_con_activity_offset_compute", 0x54, "s6", "a4", None, "arg-first", 0x5c),
    ("aes.o", "r_rw_crypto_aes_encrypt", 0x24, "a1", "a2", None, "arg-first", 0x46),
    ("aes.o", "r_rw_crypto_aes_result_handler", 0x36, "s2", "a0", None, "arg-first", 0x6e),
    ("rwip.o", "r_rwip_wlcoex_set", 0x12, "a0", "a0", None, "arg-first", 0x14),
    ("sch_slice.o", "r_sch_slice_fg_remove", 0x24, "a0", "a0", ("a5", 2), "arg-first", 0x28),
]
# PROOF-guarded-args-bt.md: entry NULL tests of an argument every real call site passes an address in
# (screen (ii) "addr"; addr_args.py shows each is a stack slot or a defined object). Same checks, with O
# over "any non-zero value" (the site must be a zero test).
GUARDED = [
    ("lld.o", "lld_peer_rpa_to_id", 0x1a, "a1", "a1", None, "arg-first", 0x1c),
    ("lld.o", "lld_peer_rpa_to_id", 0x1e, "a0", "a0", None, "arg-first", 0x20),
    ("lld.o", "lld_priv_rpa_res", 0x1c, "a2", "a2", None, "arg-first", 0x40),
    ("lld.o", "lld_wl_rpa_res", 0x12, "a1", "a1", None, "arg-first", 0x14),
    ("lld.o", "lld_wl_rpa_res", 0x16, "a0", "a0", None, "arg-first", 0x18),
    ("rf_coexist.o", "r_bt_rf_coex_cfg_set", 0x10, "a0", "a0", None, "arg-first", 0x12),
    ("rf_txpwr.o", "r_bt_rtp_apply_rule_cs_idx", 0x2a, "a1", "a1", None, "arg-first", 0x2c),
    ("co_list.o", "r_co_list_extract_after", 0x10, "a0", "a0", None, "arg-first", 0x2a),
    ("co_list.o", "r_co_list_extract_sublist", 0x10, "a0", "a0", None, "arg-first", 0x2a),
    ("co_utils.o", "r_co_util_read_array_size", 0x08, "a0", "a0", None, "arg-first", 0x22),
    ("lld_con.o", "r_lld_con_evt_sd_evt_time_get", 0x40, "s2", "a1", None, "arg-first", 0x44),
    ("lld_con.o", "r_lld_con_evt_sd_evt_time_get", 0x4a, "s1", "a2", None, "arg-first", 0x4c),
    ("aes.o", "rw_crypto_aes_encrypt_sync", 0x26, "a1", "a1", None, "arg-first", 0x28),
    ("aes.o", "rw_crypto_aes_encrypt_sync", 0x28, "a3", "a3", None, "arg-first", 0x2a),
]
# Controls, each of which must FAIL:
#  c1 a wrong in-domain successor (the outcome check must catch it);
#  c2 a planted caller value outside the bound (event 15 for r_ke_event_set: O must fail);
#  c3 the bound constant rewritten (li 14 -> li 0 at its definition: C must fail);
#  c4 the tested callee-saved register rewritten before the site (K must fail);
#  c5 the argument clobbered before its copy (D/I must fail);
#  c6 a planted non-constant call site (the screen-(ii) values must be refused).
CONTROLS = [
    ("c1", ("ke_event.o", "r_ke_event_set", 0x0c, "a0", "a0", ("a5", 14), "const-first", 0x10), None, None),
    ("c2", ("ke_event.o", "r_ke_event_set", 0x0c, "a0", "a0", ("a5", 14), "const-first", 0x2a), None, {"add": 15}),
    ("c3", ("ke_event.o", "r_ke_event_set", 0x0c, "a0", "a0", ("a5", 14), "const-first", 0x2a), "li-a5-0", None),
    ("c4", ("ke_event.o", "r_ke_event_set", 0x38, "s0", "a0", ("a5", 14), "const-first", 0x3c), "write-s0", None),
    ("c5", ("ke_event.o", "r_ke_event_set", 0x38, "s0", "a0", ("a5", 14), "const-first", 0x3c), "clobber-a0", None),
    ("c6", ("llc.o", "r_llc_proc_get", 0x1c, "a1", "a1", ("a5", 1), "const-first", 0x38), None, {"null": True}),
    ("g1", ("lld.o", "lld_wl_rpa_res", 0x12, "a1", "a1", None, "arg-first", 0x98), None, {"guarded": True}),
    ("g2", ("lld.o", "lld_wl_rpa_res", 0x12, "a1", "a1", None, "arg-first", 0x14), "clobber-a1", {"guarded": True}),
    ("g3", ("lld.o", "lld_wl_rpa_res", 0x12, "a1", "a1", None, "arg-first", 0x14), None,
     {"guarded": True, "null": True}),
]

BRANCHES = ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz")
NODEST = BRANCHES + ("sw", "sh", "sb", "j", "jr", "ret", "jalr", "jal", "fence", "ecall", "ebreak")
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*)")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")
SYM = re.compile(r"^([0-9a-f]{8}) <(.+)>:$")


def listing(lib, member, body):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(Path(lib).resolve()), member], cwd=d, check=True)
        out = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", f"--disassemble={body}",
                              str(Path(d) / member)], capture_output=True, text=True, check=True).stdout
    insns, labels, relocs, start, on = [], set(), {}, None, False
    for line in out.splitlines():
        m = SYM.match(line)
        if m:
            if m.group(2) == body:
                start, on = int(m.group(1), 16), True
            if on:
                labels.add(int(m.group(1), 16) - start)
            continue
        if not on:
            continue
        r = RELOC.match(line)
        if r:
            if r.group(2) != "R_RISCV_RELAX":
                relocs.setdefault(int(r.group(1), 16) - start, (r.group(2), r.group(3)))
            continue
        m = INSN.match(line)
        if m:
            insns.append((int(m.group(1), 16) - start, m.group(2), m.group(3).strip()))
    if not insns:
        raise SystemExit(f"{member}:{body}: empty listing")
    return insns, labels, relocs


def cfg(insns, labels, relocs):
    offs = [o for o, _, _ in insns]
    succ = {}
    for i, (o, mn, ops) in enumerate(insns):
        nxt = offs[i + 1] if i + 1 < len(insns) else None
        m = re.search(r"\b([0-9a-f]+) <", ops)
        tgt = int(m.group(1), 16) if m else None
        if mn in BRANCHES:
            succ[o] = [x for x in (nxt, tgt) if x is not None]
        elif mn == "j":
            succ[o] = [tgt] if tgt is not None else []
        elif mn == "ret":
            succ[o] = []
        elif mn == "jr":
            prev = insns[i - 1][0] if i else None
            tail = prev is not None and relocs.get(prev, ("",))[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")
            k = i - 1
            while not tail and k >= 0 and insns[k][0] not in labels and insns[k][1] not in BRANCHES + ("j",):
                tail = insns[k][1] == "addi" and insns[k][2].replace(" ", "").startswith("sp,sp,") \
                    and int(insns[k][2].split(",")[2], 0) > 0
                k -= 1
            succ[o] = [] if tail else sorted(labels)
        else:
            succ[o] = [nxt] if nxt is not None else []
    return succ


def reaches(succ, src_succs, site, removed=None):
    seen, todo = set(), list(src_succs)
    while todo:
        x = todo.pop()
        if x == site:
            return True
        if x in seen or x == removed:
            continue
        seen.add(x)
        todo += succ.get(x, [])
    return False


def dest(mn, ops):
    if mn in NODEST:
        return None
    return ops.split(",")[0].strip() if ops else None


def reaching_defs(insns, succ, site, reg):
    """Instructions (offsets) defining reg that reach site; "ENTRY" if the entry value does."""
    pred = {}
    for o, ss in succ.items():
        for s in ss:
            pred.setdefault(s, []).append(o)
    at = {o: (mn, ops) for o, mn, ops in insns}
    defs, seen, todo = set(), set(), list(pred.get(site, []))
    while todo:
        o = todo.pop()
        if o in seen:
            continue
        seen.add(o)
        mn, ops = at[o]
        if dest(mn, ops) == reg or (mn in ("jal", "jalr") and reg in CALLER_SAVED):
            defs.add(o)
            continue
        if o == 0:
            defs.add("ENTRY")
        todo += pred.get(o, [])
    return defs


def s32(x):
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def outcome(insns, site, argval, const, order):
    i = next(k for k, x in enumerate(insns) if x[0] == site)
    mn, ops = insns[i][1], insns[i][2]
    tgt = int(re.search(r"\b([0-9a-f]+) <", ops).group(1), 16)
    fall = insns[i + 1][0]
    z = {"beqz": "beq", "bnez": "bne", "bltz": "blt", "bgez": "bge"}
    if mn in z:
        mn, const, order = z[mn], 0, "arg-first"
    a, b = (argval, const) if order == "arg-first" else (const, argval)
    t = {"beq": a == b, "bne": a != b, "blt": s32(a) < s32(b), "bge": s32(a) >= s32(b),
         "bltu": a < b, "bgeu": a >= b}[mn]
    return tgt if t else fall


def caller_values(body, reg, plant=None):
    c = json.load(open(ROOT / "oracle/rv32/btdm_caller_args.json"))["bodies"][body]
    if c["unconstrained"]:
        return None, "unconstrained: " + "; ".join(c["unconstrained"])
    sites = [list(s) for s in c["sites"]]
    i = int(reg[1])
    if plant and plant.get("guarded"):
        if plant.get("null"):
            sites.append([None] * 8)
        if any(s[i] != ["addr"] for s in sites):
            return None, f"a call site does not pass an address in {reg}"
        return ([1], f"{c['n_sites']} call sites, all addresses (non-zero)"), None
    if plant and plant.get("add") is not None:
        sites.append([None] * 8)
        sites[-1][i] = [plant["add"]]
    if plant and plant.get("null"):
        sites.append([None] * 8)
    vals = set()
    for s in sites:
        if s[i] is None or any(v == "addr" for v in s[i]):
            return None, f"a call site passes a non-constant {reg}"
        vals |= {int(v) & 0xFFFFFFFF for v in s[i]}
    return (sorted(vals), f"{c['n_sites']} call sites, {len(sites)} distinct vectors"), None


def check(lib, row, mutate=None, plant=None):
    member, body, site, reg, arg, other, order, reached = row
    insns, labels, relocs = listing(lib, member, body)
    if mutate == "li-a5-0":
        insns = [(o, "li", "a5,0") if mn == "li" and ops.replace(" ", "") == "a5,14" else (o, mn, ops)
                 for o, mn, ops in insns]
    elif mutate == "write-s0":   # the instruction just before the site writes the tested register
        k = next(i for i, x in enumerate(insns) if x[0] == site) - 1
        insns[k] = (insns[k][0], "li", "s0,0")
    elif mutate in ("clobber-a0", "clobber-a1"):   # the first instruction writes the argument register
        insns[0] = (insns[0][0], "li", mutate[-2:] + ",0")
    succ = cfg(insns, labels, relocs)
    problems = []
    succ[site] = [x for x in succ[site] if x == reached]
    live, todo = set(), [0]
    while todo:
        x = todo.pop()
        if x in live:
            continue
        live.add(x)
        todo += succ.get(x, [])
    copies, writes = [], []
    for o, mn, ops in insns:
        d = dest(mn, ops)
        if d == reg:
            src = [x.strip() for x in ops.split(",")]
            if mn == "mv" and len(src) == 2 and src[1] == arg and reg != arg:
                copies.append(o)
            else:
                writes.append(o)
        elif mn in ("jal", "jalr") and reg in CALLER_SAVED:
            writes.append(o)
    if reg != arg:
        if len(copies) != 1 or reaches(succ, [0], site, removed=copies[0]):
            problems.append("D")
        else:
            c = copies[0]
            arg_writes = [o for o, mn, ops in insns if o != c and (dest(mn, ops) == arg or mn in ("jal", "jalr"))]
            if reaches(succ, succ.get(c, []), c) or any(
                    (w == 0 or reaches(succ, [0], w, removed=c)) and reaches(succ, succ.get(w, []), c)
                    for w in arg_writes):
                problems.append("I")
    k_bad = [w for w in writes if w in live and reaches(succ, succ.get(w, []), site)]
    if reg == arg:
        # the argument itself: no write of it (calls included) may lie between entry and the site
        k_bad += [o for o, mn, ops in insns if mn in ("jal", "jalr") and reg in CALLER_SAVED and o in live
                  and reaches(succ, succ.get(o, []), site) and o not in k_bad]
    if k_bad:
        problems.append("K " + str([hex(w) for w in sorted(set(k_bad))]))
    const = 0
    if other:
        oreg, const = other
        defs = reaching_defs(insns, succ, site, oreg)
        at = {o: (mn, ops) for o, mn, ops in insns}
        bad = [d for d in defs if d == "ENTRY" or at[d][0] != "li" or
               int(at[d][1].split(",")[1], 0) != const]
        if bad or not defs:
            problems.append("C " + str([d if d == "ENTRY" else hex(d) for d in bad]))
    vals, why = caller_values(body, arg, plant)
    if vals is None:
        problems.append("O " + why)
        nsites, values = 0, []
    else:
        values, nsites = vals
        if plant and plant.get("guarded") and not any(mn in ("beqz", "bnez") and o == site for o, mn, _ in insns):
            problems.append("O not a zero test")
        wrong = [v for v in values if outcome(insns, site, v, const, order) != reached]
        if wrong:
            problems.append("O " + str(wrong))
    return dict(copies=copies, writes=writes, values=values, nsites=nsites, problems=problems)


def main():
    lib = sys.argv[1]
    fails = 0
    print("# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>")
    print("# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0")
    print("# python3 -B site_regs_bt.py (pinned libbtdm_app.a, sdk/c3-radio-archives.sha256)")
    for row in SITES:
        member, body, site, reg, arg, other, order, reached = row
        r = check(lib, row)
        fails += bool(r["problems"])
        print(f"{body} 0x{site:x} {reg}<-{arg}" + (f" vs {other[0]}={other[1]}" if other else "") +
              f" -> 0x{reached:x}: copy {[hex(c) for c in r['copies']]} other writes {[hex(w) for w in r['writes']]}"
              f" {r['nsites']}, values {r['values']}: " + ("ok" if not r["problems"] else "FAIL " + "; ".join(r["problems"])))
    for row in GUARDED:
        member, body, site, reg, arg, other, order, reached = row
        r = check(lib, row, plant={"guarded": True})
        fails += bool(r["problems"])
        print(f"guarded {body} 0x{site:x} {reg}<-{arg} -> 0x{reached:x}: copy {[hex(c) for c in r['copies']]} other writes "
              f"{[hex(w) for w in r['writes']]} {r['nsites']}: " + ("ok" if not r["problems"] else "FAIL " + "; ".join(r["problems"])))
    for name, row, mutate, plant in CONTROLS:
        r = check(lib, row, mutate, plant)
        hit = bool(r["problems"])
        fails += not hit
        print(f"control {name} {row[1]} 0x{row[2]:x}: " + ("fails as expected: " + "; ".join(r["problems"]) if hit
                                                            else "PASSED (control failed)"))
    print(f"failures: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
