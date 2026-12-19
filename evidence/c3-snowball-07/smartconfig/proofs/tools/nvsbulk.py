#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# PROOF-band-mode.md §2 items 4-5. Run in a directory holding the extracted members (see §5).
import sys, re, subprocess, glob
# Bulk writes whose destination derives from the g_wifi_nvs pointer: within a function, registers
# holding g_wifi_nvs (lw r,0(x) with LO12_I g_wifi_nvs) or that plus an immediate; report calls
# to mem*/str* where a0 is one of them, with a2 when it is an immediate.
BULK = {"memset", "memcpy", "memmove", "strncpy", "strcpy", "strlcpy"}
for o in sorted(glob.glob("*.o")):
    txt = subprocess.run(["riscv32-esp-elf-objdump", "-dr", o], capture_output=True, text=True).stdout
    fn = None; regs = {}; a2 = None; pend = None
    for l in txt.split("\n"):
        m = re.match(r"^[0-9a-f]{8} <([^>]+)>:", l)
        if m:
            if not m.group(1).startswith("."): fn = m.group(1); regs = {}
            continue
        if "R_RISCV_LO12_I\tg_wifi_nvs" in l and pend:
            regs[pend] = 0; pend = None; continue
        mi = re.match(r"\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)", l)
        if mi:
            a, mn, ops = mi.group(1), mi.group(2), [x.strip() for x in mi.group(3).split("#")[0].split(",")]
            pend = None
            if mn == "lw" and len(ops) == 2 and re.fullmatch(r"0\(\w+\)", ops[1]): pend = ops[0]
            if mn in ("addi",) and len(ops) == 3 and ops[1] in regs:
                regs[ops[0]] = regs[ops[1]] + int(ops[2], 0); continue
            if mn in ("mv",) and len(ops) == 2 and ops[1] in regs:
                regs[ops[0]] = regs[ops[1]]; continue
            if mn == "li" and ops[0] == "a2": a2 = int(ops[1], 0)
            if ops and ops[0] in regs and mn not in ("sw", "sh", "sb", "beqz", "bnez", "beq", "bne") and not mn.startswith("s"):
                regs.pop(ops[0], None)
            continue
        mc = re.search(r"R_RISCV_CALL\S*\t(\w+)", l)
        if mc and mc.group(1) in BULK and "a0" in regs:
            print(o, fn, mc.group(1), "dst g_wifi_nvs+%d" % regs["a0"], "len", a2)
