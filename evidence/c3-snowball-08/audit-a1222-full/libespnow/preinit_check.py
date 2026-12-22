#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit A-1222-full, DOUBT A: mechanical check for PROOF-pre-init-espnow-full.md.

Part 1 (wrappers). For each public esp_now_* wrapper, a forward must-analysis over the retail CFG
(objdump -dr of the pinned libespnow.a, read at run time; nothing retail is stored) proves that
every path from entry to each of the body's infeasible sites, and to every call into an mt_* body,
first executes a load or store through a register that holds a value loaded from g_osi_funcs_p
(R_RISCV_LO12_I g_osi_funcs_p) with a non-negative offset (address P + off < 0x20000000 when
P = 0). State: the set of registers holding such a value; a dereference sets a sticky flag. Joins
intersect the register sets and AND the flags. Calls clobber ra, t0-t6, a0-a7.

Part 2 (callers). Every relocation in the 17 pinned C3 archives (tools/c3-radio-archives.sha256)
whose symbol names an mt_* body or its .text section, plus any ROM linker-script alias.

  python3 -B evidence/c3-snowball-08/audit-a1222-full/libespnow/preinit_check.py
(needs ESP-IDF v6.1.1 at ~/esp/esp-idf and its riscv32-esp-elf toolchain; exit 1 on any failure)
"""
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
TOOL = sorted(glob.glob(str(Path.home() / ".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-objdump")))[-1]
ESPNOW = IDF / "components/esp_wifi/lib/esp32c3/libespnow.a"
CLOBBER = {"ra"} | {f"t{i}" for i in range(7)} | {f"a{i}" for i in range(8)}
NOWRITE = ("sw", "sh", "sb", "beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "bltz",
           "bgez", "blez", "bgtz", "j", "jr", "ret", "fence", "ecall", "ebreak", "nop")
WRAPPERS = [
    "esp_now_deinit", "esp_now_del_peer", "esp_now_fetch_peer", "esp_now_get_peer",
    "esp_now_get_peer_num", "esp_now_get_version", "esp_now_init", "esp_now_is_peer_exist",
    "esp_now_mod_peer", "esp_now_register_recv_cb", "esp_now_register_send_cb", "esp_now_send",
    "esp_now_set_peer_rate_config", "esp_now_set_pmk", "esp_now_set_user_oui",
    "esp_now_set_wake_window", "esp_now_unregister_recv_cb",
    # in the first lemma's table; re-checked here
    "esp_now_add_peer", "esp_now_unregister_send_cb", "esp_now_get_user_oui",
]
MT = ["mt_add_peer", "mt_mod_peer", "mt_init", "mt_del_peer", "mt_fetch_peer", "mt_get_peer",
      "mt_get_peer_num", "mt_get_version", "mt_is_peer_exist", "mt_set_pmk", "mt_deinit",
      "mt_set_user_oui", "mt_set_wake_window", "mt_unregister_recv_cb", "mt_unregister_send_cb",
      "mt_register_recv_cb", "mt_register_send_cb", "mt_get_user_oui", "mt_set_lmk",
      "mt_copy_peer", "mt_send", "mt_clear_lmk", "mt_get_key_idx.constprop.0"]

# Negative controls: each tests g_osi_funcs_p (class A) without a prior dereference of it.
CONTROLS = ["mt_init", "mt_get_version"]

INSN = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)")


def function(sym):
    out = subprocess.run([TOOL, "-dr", f"--disassemble={sym}", str(ESPNOW)], capture_output=True,
                         text=True, check=True).stdout
    insns, relocs, on = {}, {}, False
    for line in out.splitlines():
        if re.match(rf"^[0-9a-f]+ <{re.escape(sym)}>:$", line):
            on = True
            continue
        if on and re.match(r"^[0-9a-f]+ <[^.][^>]*>:$", line):
            break
        if not on:
            continue
        m = RELOC.match(line)
        if m:
            relocs.setdefault(int(m.group(1), 16), []).append((m.group(2), m.group(3)))
            continue
        m = INSN.match(line)
        if m:
            ops = [o.strip() for o in m.group(3).split("#")[0].split(",")] if m.group(3) else []
            insns[int(m.group(1), 16)] = (m.group(2), ops)
    if not insns:
        raise SystemExit(f"{sym}: not found")
    return insns, relocs


_LOCALS = None


def local_labels():
    """{label: set of values} of the local labels in libespnow.a (readelf -s)."""
    global _LOCALS
    if _LOCALS is None:
        readelf = TOOL.replace("objdump", "readelf")
        _LOCALS = {}
        for line in subprocess.run([readelf, "-sW", str(ESPNOW)], capture_output=True, text=True,
                                   check=True).stdout.splitlines():
            f = line.split()
            if len(f) == 8 and f[7].startswith(".L"):
                _LOCALS.setdefault(f[7], set()).add(int(f[1], 16))
    return _LOCALS


def analyse(sym, targets):
    insns, relocs = function(sym)
    # The displayed target of every relocated branch/jump must be a value of its relocation's
    # label (objdump decodes the encoded offset; the relocation names the real target).
    for a, rs in relocs.items():
        for t, s in rs:
            if t in ("R_RISCV_BRANCH", "R_RISCV_RVC_BRANCH", "R_RISCV_JAL", "R_RISCV_RVC_JUMP"):
                shown = [int(m.group(1), 16) for o in insns[a][1] for m in [re.match(r"^([0-9a-f]+)\s*<", o)] if m]
                if not shown or shown[0] not in local_labels().get(s, ()):
                    raise SystemExit(f"{sym}+{a:#x}: branch target {shown} is not {s}")
    addrs = sorted(insns)
    nxt = {a: b for a, b in zip(addrs, addrs[1:])}
    mt_calls = {a for a, rs in relocs.items() for t, s in rs if t == "R_RISCV_CALL" and s.startswith("mt_")}
    # State: ({register: safe}, deref). A register maps to a value loaded from g_osi_funcs_p;
    # "safe" means that value is known non-NULL on this path: it was loaded after some dereference
    # of a P value (W1: set-once), or it was itself dereferenced (a NULL one traps there).
    state = {addrs[0]: ({}, False)}
    work = [addrs[0]]
    while work:
        a = work.pop()
        regs, deref = state[a]
        regs = dict(regs)
        op, ops = insns[a]
        tgt = None
        for o in ops:
            m = re.match(r"^([0-9a-f]+)(\s*<.*>)?$", o)
            if m and m.group(2):
                tgt = int(m.group(1), 16)
        mem = re.match(r"^(-?\d+)\((\w+)\)$", ops[-1]) if ops else None
        if op in ("lw", "lh", "lhu", "lb", "lbu", "sw", "sh", "sb") and mem and mem.group(2) in regs \
                and int(mem.group(1)) >= 0:
            deref = True
            regs[mem.group(2)] = True
        if op == "lw" and any(s == "g_osi_funcs_p" for t, s in relocs.get(a, []) if t == "R_RISCV_LO12_I"):
            regs[ops[0]] = deref
        elif op == "mv" and ops[1] in regs:
            regs[ops[0]] = regs[ops[1]]
        elif op not in NOWRITE and ops and not op.startswith("jalr") and op != "jal":
            regs.pop(ops[0], None)
        if op in ("jalr", "jal"):
            for r in CLOBBER:
                regs.pop(r, None)
        if op in ("ret", "jr"):
            succ = []
        elif op == "j":
            succ = [tgt]
        elif op.startswith("b"):
            succ = [tgt, nxt.get(a)]
        else:
            succ = [nxt.get(a)]
        for s2 in succ:
            if s2 is None:
                continue
            if s2 in state:
                old = state[s2]
                merged = ({r: old[0][r] and regs[r] for r in old[0].keys() & regs.keys()}, old[1] and deref)
                if merged == old:
                    continue
                state[s2] = merged
            else:
                state[s2] = (regs, deref)
            work.append(s2)
    results = {}
    for t in sorted(set(targets) | mt_calls):
        if t not in state:
            results[t] = "unreached"
            continue
        regs, deref = state[t]
        op, ops = insns[t]
        tested = ops[0] if op.startswith("b") and ops else None
        if tested in regs:   # class A: the tested value is a P value; it must be known non-NULL
            results[t] = "ok" if regs[tested] else "FAIL"
        else:                # class B slot test, other sites, mt_* calls: a dereference came first
            results[t] = "ok" if deref else "FAIL"
    return results, mt_calls


def callers():
    pins = [line.split()[1] for line in (ROOT / "tools/c3-radio-archives.sha256").read_text().splitlines() if line.strip()]
    found = {m: [] for m in MT}
    for rel in pins:
        out = subprocess.run([TOOL, "-r", str(IDF / rel)], capture_output=True, text=True).stdout
        member = section = None
        for line in out.splitlines():
            if line.endswith("file format elf32-littleriscv"):
                member = line.split(":")[0]
            elif line.startswith("RELOCATION RECORDS FOR"):
                section = line.split("[")[1].rstrip("]:")
            else:
                parts = line.split()
                if len(parts) == 3 and parts[1].startswith("R_RISCV_"):
                    sym = re.sub(r"[+-]0x[0-9a-f]+$", "", parts[2])
                    for m in MT:
                        if sym in (m, ".text." + m):
                            found[m].append((Path(rel).name, member, section, parts[0], parts[1]))
    rom = {m: [] for m in MT}
    for ld in glob.glob(str(IDF / "components/esp_rom/esp32c3/ld/*.ld")):
        text = Path(ld).read_text()
        for m in MT:
            if re.search(rf"\b{re.escape(m)}\b", text):
                rom[m].append(Path(ld).name)
    return found, rom


def main():
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    bad = 0
    print("== part 1: wrappers")
    for w in WRAPPERS:
        sites = [int(s, 16) for s in ledger[w].get("infeasible_sites") or []]
        res, mt_calls = analyse(w, sites)
        fails = {hex(k): v for k, v in res.items() if v != "ok"}
        bad += bool(fails)
        print(f"{w}: sites {len(sites)}, mt calls {[hex(c) for c in sorted(mt_calls)]}: "
              f"{'all after a P dereference' if not fails else fails}")
    print("== controls: bodies whose class A sites test P before any dereference (must FAIL)")
    for c in CONTROLS:
        sites = [int(s, 16) for s in ledger[c].get("infeasible_sites") or []]
        res, _ = analyse(c, sites)
        hit = any(v == "FAIL" for k, v in res.items() if k in sites)
        bad += not hit
        print(f"{c}: {'FAIL detected (control ok)' if hit else 'CONTROL MISSED'} {dict((hex(k), v) for k, v in res.items())}")
    print("== part 2: references to mt_* bodies (17 pinned archives, ROM ld)")
    found, rom = callers()
    for m in MT:
        rows = found[m]
        data = [r for r in rows if r[4] != "R_RISCV_CALL"]
        print(f"{m}: " + "; ".join(f"{r[1]} {r[2]}+0x{int(r[3], 16):x} {r[4]}" for r in rows)
              + (f"  ROM: {rom[m]}" if rom[m] else "") + ("  [non-call reference]" if data else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
