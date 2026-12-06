#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers each libmesh fixture callback really receives.

The wave50/wave51 stubs record a callback's argument registers so retail and
candidate calls can be compared. They used to record a0 and a1 for every
callee, which compares a dead a1 for one-argument callees (whatever the caller
last left there) and never compares a2..a7 of wider ones.

This derives the argument registers from retail object code instead of from
the reconstructed C prototypes (which were never checked against callers):

* a direct callee in the pinned Wi-Fi archives (libmesh, libnet80211, libpp,
  libcore, libespnow, libsmartconfig, libwapi): the a0..a7 registers live at
  its entry, by backward liveness over its retail disassembly (calls use the
  callee's own live-in set, iterated to a fixpoint; returns use nothing, so a
  value passed straight back is not counted);
* an OS adapter slot osi_slot_<offset>: the parameter count of that member of
  struct wifi_osi_funcs (net80211/osi_funcs.h, ESP-IDF wifi_os_adapter.h);
* a few C library routines with fixed standard signatures.

Anything else keeps the old two-register default. Writes mesh_live_args.json.

  python3 oracle/rv32/mesh_live_args.py
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LIBS = ["libmesh.a", "libnet80211.a", "libpp.a", "libcore.a", "libespnow.a", "libsmartconfig.a", "libwapi.a"]
LIBC = {"memcpy": 3, "memset": 3, "memcmp": 3, "memmove": 3, "strlen": 1, "strcmp": 2, "strncmp": 3,
        "strncpy": 3, "strcpy": 2, "strchr": 2, "strstr": 2, "free": 1, "malloc": 1, "calloc": 2, "abs": 1}
ARGS = [f"a{i}" for i in range(8)]
CALL_CLOBBER = set(ARGS) | {f"t{i}" for i in range(7)} | {"ra"}
REG = re.compile(r"\b(zero|ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7]|fp)\b")
SECTION = re.compile(r"^Disassembly of section \.(?:text|iram1|wifi\w*iram|wifirxiram|wifislprxiram|wifislpiram)\.(\S+):")
INSN = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+R_RISCV_(CALL|CALL_PLT|JAL|RVC_JUMP)\s+(\S+)")
STORES = {"sb", "sh", "sw", "c.sw", "c.swsp", "fsw", "c.fsw", "c.fswsp"}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "c.beqz", "c.bnez"}
RD_READ = {"c.add", "c.addi", "c.slli", "c.srli", "c.srai", "c.andi", "c.sub", "c.xor", "c.or", "c.and",
           "c.addi16sp"}


def regs(text):
    return [("s0" if r == "fp" else r) for r in REG.findall(text.split("#")[0])]


def parse(objdump):
    funcs = {}
    current = None
    for line in objdump.splitlines():
        m = SECTION.match(line)
        if m:
            current = funcs.setdefault(m.group(1), [])
            continue
        if current is None:
            continue
        m = RELOC.match(line)
        if m and current:
            target = m.group(3).split("+")[0]
            current[-1]["reloc"] = target
            continue
        m = INSN.match(line)
        if m:
            ops = m.group(4).split("#")[0].split("<")[0].strip()
            current.append(dict(addr=int(m.group(1), 16), mn=m.group(3), ops=ops, reloc=None))
    return funcs


def cfg(insns):
    """Per instruction: (uses, defs, successors, call_target or None, is_call)."""
    index = {ins["addr"]: i for i, ins in enumerate(insns)}
    out = []
    pending_call = None
    for i, ins in enumerate(insns):
        mn, ops = ins["mn"], ins["ops"]
        # A branch or jump target is a hex address ("a6" would read as a register).
        rs = regs(ops.rsplit(",", 1)[0] if mn in BRANCHES and "," in ops else
                  ("" if mn in ("c.j", "c.jal") else (ops.split(",")[0] if mn == "jal" else ops)))
        nxt = [i + 1] if i + 1 < len(insns) else []
        target = None
        m = re.search(r"(?:^|,)\s*([0-9a-f]+)\s*$", ops)
        if m and (mn in BRANCHES or mn in ("jal", "c.j", "c.jal")):
            target = index.get(int(m.group(1), 16))
        uses, defs, succ, callee, call = set(), set(), nxt, None, False
        if mn == "auipc" and ins["reloc"]:
            pending_call = ins["reloc"]
            defs = {rs[0]}
            out.append((uses, defs, succ, None, False))
            continue
        if mn in STORES or mn in BRANCHES:
            uses = set(rs)
            if mn in BRANCHES:
                succ = nxt + ([target] if target is not None else [])
        elif mn in ("jal", "c.j", "c.jal"):
            rd = "ra" if mn == "c.jal" else ("zero" if mn == "c.j" else (rs[0] if rs else "ra"))
            if rd == "ra":
                call, callee = True, ins["reloc"]
            else:
                succ = [target] if target is not None else []
        elif mn in ("jalr", "c.jr", "c.jalr"):
            if mn == "jalr":
                rd, base = rs[0], rs[-1]
            else:
                rd, base = ("ra" if mn == "c.jalr" else "zero"), rs[0]
            uses = {base}
            if rd == "ra":
                call, callee = True, pending_call
            elif base == "ra":
                succ = []  # return
            else:
                call, callee, succ = True, pending_call, []  # tail call / indirect jump
        elif mn == "c.mv":
            defs, uses = {rs[0]}, {rs[1]}
        elif mn in RD_READ:
            defs, uses = {rs[0]}, set(rs)
        elif mn in ("c.li", "c.lui", "lui", "auipc"):
            defs = {rs[0]} if rs else set()
        elif rs:
            defs, uses = {rs[0]}, set(rs[1:])
        if call:
            defs = defs | CALL_CLOBBER
        pending_call = None if mn != "auipc" else pending_call
        out.append((uses - {"zero"}, defs - {"zero"}, succ, callee, call))
    return out


def live_in(graph, known):
    live = [set() for _ in graph]
    changed = True
    while changed:
        changed = False
        for i in range(len(graph) - 1, -1, -1):
            uses, defs, succ, callee, call = graph[i]
            after = set().union(*(live[s] for s in succ)) if succ else set()
            extra = set(known.get(callee, ())) if call else set()
            new = (uses | extra) | (after - defs)
            if new != live[i]:
                live[i] = new
                changed = True
    return live[0] if live else set()


def osi_slots():
    text = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/net80211/osi_funcs.h").read_text()
    slots = {}
    for m in re.finditer(r"\(\*_\w+\)\(([^;]*)\);\s*/\*\s*\+0x([0-9a-f]+)", text):
        params = m.group(1).rsplit(")", 1)[0].strip()
        if "..." in params:
            continue
        n = 0 if params in ("", "void") else params.count(",") + 1
        slots[f"osi_slot_{int(m.group(2), 16)}"] = list(range(n))
    return slots


def main():
    sys.path.insert(0, str(HERE.parents[1] / "tools" / "leaf-campaign"))
    objdump = "riscv32-esp-elf-objdump"
    lib_dir = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3"
    graphs, raw = {}, {}
    with tempfile.TemporaryDirectory() as work:
        for lib in LIBS:
            members = subprocess.check_output(["ar", "t", lib_dir / lib], text=True).split()
            for member in members:
                data = subprocess.check_output(["ar", "p", lib_dir / lib, member])
                path = Path(work) / member
                path.write_bytes(data)
                dump = subprocess.check_output([objdump, "-d", "-r", "-M", "no-aliases", path], text=True)
                for name, insns in parse(dump).items():
                    if insns and name not in graphs:
                        graphs[name] = cfg(insns)
                        raw[name] = insns
    # Variadic callees spill a1..a7 in their prologue; their live-in set says nothing
    # about what a caller passes, so they are neither propagated nor reported.
    variadic = {name for name, insns in raw.items()
                if any(i["mn"] in ("sw", "c.swsp") and i["ops"].startswith("a7,") and "(sp)" in i["ops"]
                       for i in insns[:40])}
    for name in variadic:
        graphs.pop(name, None)
    known = {}
    for _ in range(20):
        new = {name: sorted(int(r[1]) for r in live_in(g, known) if r in ARGS) for name, g in graphs.items()}
        new = {k: v for k, v in new.items()}
        if new == known:
            break
        known = {k: [f"a{i}" for i in v] for k, v in new.items()}
        known_idx = new
    result = {k: v for k, v in known_idx.items()}
    print("variadic:", sorted(variadic))
    result.update(osi_slots())
    result.update({k: list(range(n)) for k, n in LIBC.items()})
    (HERE / "mesh_live_args.json").write_text(json.dumps(dict(sorted(result.items())), separators=(",", ":")) + "\n")
    print(len(result), "callees;", sum(1 for v in result.values() if len(v) != 2 or v != [0, 1]), "differ from a0/a1")


if __name__ == "__main__":
    main()
