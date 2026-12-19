#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""PROOF-band-mode.md §2 item 5: where can the s_wifi_nvs address leave RAM code?

Run in a directory with one subdirectory per pinned archive, each holding that archive's members
(`*/*.o`; see the proof's §5). Per function, registers holding the struct address (+offset) are
tracked: `lw r,0(x)` with LO12_I g_wifi_nvs, or addi/mv with LO12_I s_wifi_nvs; addi/mv propagate;
any other write to the register ends it, and a call ends the caller-saved ones. Printed:
- STORE: a held register stored to memory (the address escapes);
- CALL: a direct call (R_RISCV_CALL pair) with a held register in a0..a7, naming the callee;
- INDIRECT-CALL: a jalr that is not the second half of an R_RISCV_CALL pair, with a held a0..a7.
An over-approximation: a held register may be dead at the call.
"""
import glob
import re
import subprocess

ARGS = {f"a{i}" for i in range(8)}
CALLER = ARGS | {"ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6"}
NOWRITE = ("sw", "sh", "sb", "j", "jr", "ret")

for o in sorted(glob.glob("*/*.o")):
    lines = subprocess.run(["riscv32-esp-elf-objdump", "-dr", o], capture_output=True, text=True).stdout.split("\n")
    fn, held, pair = None, {}, False
    for i, l in enumerate(lines):
        m = re.match(r"^[0-9a-f]{8} <([^>]+)>:", l)
        if m:
            if not m.group(1).startswith("."):
                fn, held, pair = m.group(1), {}, False
            continue
        mi = re.match(r"\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)", l)
        if not mi:
            continue
        a, mn = mi.group(1), mi.group(2)
        ops = [x.strip() for x in mi.group(3).split("#")[0].split(",") if x.strip()]
        rels = []
        j = i + 1
        while j < len(lines) and lines[j].startswith("\t\t\t"):
            r = re.search(r"R_RISCV_(\w+)\t(\S+)", lines[j])
            if r:
                rels.append((r.group(1), r.group(2)))
            j += 1
        call = next((s for k, s in rels if k.startswith("CALL")), None)
        second_half, pair = pair, bool(call)
        live = sorted((r, held[r]) for r in held if r in ARGS)
        if call and live:
            print(o, fn, a, "CALL", call, "with", live)
        if mn == "jalr" and not second_half and live:
            print(o, fn, a, "INDIRECT-CALL with", live)
        if mn in ("sw", "sh", "sb") and ops and ops[0] in held:
            print(o, fn, a, "STORE of struct+%d" % held[ops[0]], mn, ",".join(ops))
        if mn == "jalr" or mn == "jal":
            for r in [r for r in held if r in CALLER]:
                held.pop(r)
            continue
        dest = ops[0] if ops and mn not in NOWRITE and not mn.startswith("b") else None
        if ("LO12_I", "g_wifi_nvs") in rels and mn == "lw":
            held[dest] = 0
        elif ("LO12_I", "s_wifi_nvs") in rels and mn in ("addi", "mv"):
            held[dest] = 0
        elif mn == "addi" and len(ops) == 3 and ops[1] in held and not rels:
            held[dest] = held[ops[1]] + int(ops[2], 0)
        elif mn == "mv" and len(ops) == 2 and ops[1] in held:
            held[dest] = held[ops[1]]
        elif dest in held:
            held.pop(dest)
