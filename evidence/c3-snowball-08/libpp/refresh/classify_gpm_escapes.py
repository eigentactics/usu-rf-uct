#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Classify every escape row of the g_pm globflow census (pp-refresh, 2026-12-22).

    python3 -I classify_gpm_escapes.py GPM-union.json LIBPP.dis OSI_ARITY.json > escapes-gpm.tsv

GPM-union.json is order_sweep.py's union census (globflow.py, --target g_pm:11-11 --target g_pm:15-15,
over the 17 pinned archives and the ROM ELFs); one output row per escape site (its "coverage" rows),
with the union of the g_pm offsets over every worklist order tried. LIBPP.dis is `riscv32-esp-elf-objdump -dr` of libpp.a, used to find what
each function-pointer call loads its target from (the instruction that defines the jalr/jr register
and the base of that load). OSI_ARITY.json is libnet80211/pointsto/osi_arity.py's output.

Classes (the question: is the row settled without a bare A-EXT?):
  not-passed         the register is at or above the OS-adapter slot's declared arity, so the callee
                     never receives it (osi_arity; A-PROTO, ruling 2026-12-21)
  settled:timer-extent  the pointer is the timer object of an OS-adapter timer slot (_timer_setfn,
                     _timer_arm_us, _timer_disarm, _timer_done) and every offset is at least 16 bytes
                     past +15: the default adapter's wrappers call ESP-IDF's ets_timer_* (esp_timer/src/
                     ets_timer_legacy.c), which write only the 20-byte ETSTimer at the pointer and keep no
                     pointer to it (README; pt-stack step 5's --osi-timer-extent basis)
  settled:libgcc     ESC_EXT to a libgcc arithmetic routine (ext_table.json: no stores)
  settled:console    wifi_log's arguments (ESC_EXT to wifi_log, or the ESC_STK of its va_list handed to the
                     log hook): console text (ruling 2026-12-21: no %n in any format string)
  MISSING:timer-arg  _timer_setfn's parg: the timer callback later receives the pointer; needs the
                     callbacks analysed with that argument, or a summary
  candidate:empty-stub  a ptr_beacon_offset_funcs slot; with CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE=n
                     (default) wifi_init.c fills the table with empty stubs (`ret` / `li a0,0; ret`);
                     needs a census of the table's writers
  MISSING:mesh-quick an esp_mesh_quick_funcs slot (callee in the mesh/net80211 code): needs the slot's
                     contents resolved and the callee analysed with this argument
  candidate:gpio-debug  wifi_gpio_debug's registered debug callback (set only by coexist_debug.c under
                     the non-default CONFIG_ESP_COEX_GPIO_DEBUG): needs a writer census of the pointer
  MISSING:rom        a row in a ROM copy: slot and liveness not classified here
  MISSING:mem        ESC_MEM / ESC_STK: a g_pm address stored where the model does not follow it
  MISSING:other      anything else"""
import collections
import json
import re
import sys

# Calls at a branch target, resolved by reading the listing (README, "g_pm escape census"):
# the call register is loaded on the path that branches here.
MANUAL = {
    ("pm_beacon_monitor_tbtt_start", "0xc8"): ("ptr_beacon_offset_funcs+16", "candidate:empty-stub"),  # lw a5,16(a5) at 0xc, bnez at 0x22
    ("pm_enable_beacon_monitor_timer", "0x64"): ("ptr_beacon_offset_funcs+16", "candidate:empty-stub"),  # lw a5,16(a5) at 0x22, bnez at 0x30
    ("pm_coex_update_rx_beacon_pti", "0x36"): ("osi+424 _coex_pti_get", "not-passed"),  # lw a4,424(a5) at 0x12; a5 >= arity 2
}
TIMER = {228: "_timer_disarm", 232: "_timer_done", 236: "_timer_setfn", 240: "_timer_arm_us"}


LABELS = collections.defaultdict(set)   # function -> addresses that start a local label (branch targets)


def parse(path):
    funcs, fn = collections.OrderedDict(), "?"
    for line in open(path):
        m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                fn = m.group(2)
                funcs[fn] = []
            else:
                LABELS[fn].add(int(m.group(1), 16))
            continue
        m = re.match(r"^\s+([0-9a-f]+): R_RISCV_(\w+)\s+(\S+)", line)
        if m:
            if funcs.get(fn):
                funcs[fn][-1][3].append(m.group(3))
            continue
        m = re.match(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m and fn in funcs:
            funcs[fn].append([int(m.group(1), 16), m.group(2), m.group(3).split("#")[0].strip(), []])
    return funcs


def toks(a):
    return [x for x in re.split(r"[,()\s]+", a) if x]


def target_load(ins, i, labels):
    """(slot displacement, base description) of the load that defines the call register at ins[i],
    found by walking back in straight-line code. Crossing a label start (a branch target) gives
    (None, 'path'): the defining load may lie on another path, so the row is left unresolved."""
    op, a = ins[i][1], ins[i][2]
    reg = toks(a)[-1] if op in ("jalr", "c.jalr", "jr", "c.jr") else None
    for j in range(i - 1, max(-1, i - 40), -1):
        if ins[j + 1][0] in labels:
            return None, "path"
        t = toks(ins[j][2])
        if t and t[0] == reg and ins[j][1] in ("lw", "c.lw"):
            disp, base = int(t[1]), t[2]
            for k in range(j - 1, max(-1, j - 60), -1):
                t3 = toks(ins[k][2])
                if t3 and t3[0] == base and ins[k][1] in ("lw", "c.lw", "mv", "c.mv", "lui", "addi"):
                    return disp, " ".join(ins[k][3]) or ins[k][2]
            return disp, "?"
    return None, "?"


def main():
    g = json.load(open(sys.argv[1]))
    funcs = parse(sys.argv[2])
    osi = {int(k): v for k, v in json.load(open(sys.argv[3])).items()}
    rows = {}
    for tgt, rs in g["coverage"].items():
        for r in rs:
            if r[0].startswith("ESC"):
                rows.setdefault(tuple(r[:5]), set()).update(tuple(iv) for iv in r[5])
    print("kind\tarch\tfunction\tsite\ttext\tg_pm_offsets\tcallee\tclass")
    counts = collections.Counter()
    for (kind, arch, fn, site, text), ivs in sorted(rows.items(), key=str):
        rng = sorted(ivs, key=str)
        lowest = min((-1 if a is None else a) for a, b in rng)
        callee, cls = "-", "MISSING:other"
        if arch.startswith("rom_"):
            cls = "MISSING:rom"
        elif arch != "libpp.a":
            # the only one is wifi_log's va_list handed to the log vprintf hook: console text
            cls = "settled:console" if fn == "wifi_log" else "MISSING:other"
        elif kind in ("ESC_MEM", "ESC_STK"):
            cls = "MISSING:mem"
        elif kind == "ESC_EXT":
            callee = text.split()[0]
            cls = "settled:console" if callee == "wifi_log" else \
                ("settled:libgcc" if callee.startswith("__") else "MISSING:other")
        elif kind == "ESC_IND" and fn in funcs:
            ins = funcs[fn]
            idx = [i for i, x in enumerate(ins) if x[0] == int(site, 16)]
            m = re.search(r"\ba([0-7])\b", text)
            argn = int(m.group(1)) if m else None
            if idx:
                disp, base = target_load(ins, idx[0], LABELS[fn])
                if base == "path":
                    callee, cls = MANUAL.get((fn, site), ("unresolved (branch target)", "MISSING:other"))
                elif "g_osi_funcs_p" in base and disp in osi:
                    name, nargs, _ = osi[disp]
                    callee = f"osi+{disp} {name}"
                    if argn is not None and argn >= nargs:
                        cls = "not-passed"
                    elif disp in TIMER and argn == 0:
                        cls = "settled:timer-extent" if lowest >= 16 else "MISSING:timer-obj"
                    elif disp == 236 and argn == 2:
                        cls = "MISSING:timer-arg"
                elif "ptr_beacon_offset_funcs" in base:
                    callee, cls = f"ptr_beacon_offset_funcs+{disp}", "candidate:empty-stub"
                elif "esp_mesh_quick_funcs" in base:
                    off = re.search(r"esp_mesh_quick_funcs\+0x([0-9a-f]+)", base)
                    callee = f"esp_mesh_quick_funcs+{int(off.group(1), 16) if off else disp}"
                    cls = "MISSING:mesh-quick"
                elif fn == "wifi_gpio_debug":
                    callee, cls = "registered debug callback", "candidate:gpio-debug"
        counts[cls] += 1
        print(f"{kind}\t{arch}\t{fn}\t{site}\t{text}\t{[list(x) for x in rng]}\t{callee}\t{cls}")
    for k, v in sorted(counts.items()):
        print(f"# {k}\t{v}")


if __name__ == "__main__":
    main()
