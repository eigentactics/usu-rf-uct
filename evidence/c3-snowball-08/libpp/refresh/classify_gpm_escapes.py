#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Classify every escape row of the g_pm globflow census (pp-refresh, 2026-12-22).

    python3 -I classify_gpm_escapes.py GPM-union.json LIBPP.dis OSI_ARITY.json [ROMLIVE.txt] > escapes-gpm.tsv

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
  settled:timer-arg-chain  _timer_setfn's parg = &g_pm at one of the TIMER_ARG_CHAINS sites (pm_attach
                     0x178, callback pm_beacon_monitor_timeout; pm_beacon_monitor_init 0x66, callback
                     pm_beacon_monitor_tbtt_timeout): each callback chain ends in one libpp function called
                     with &g_pm; the census JSON must carry that seed (gpm_close_flow.py --seed), so every
                     row reached from it is in the census
  settled:resolved   an esp_mesh_quick_funcs site that gpm_close_flow.py --resolve turned into a direct
                     call of the slot's only non-NULL contents (proofs2/mq-slots.txt); the callee's
                     stores and escapes are rows of the same census
  settled:empty-stub a ptr_beacon_offset_funcs slot whose default contents (EMPTY_STUB_SLOTS) write no
                     memory (README: table writer census)
  settled:gpio-debug-excluded  wifi_gpio_debug's callback: its only setter, wifi_set_gpio_debug_cb, is
                     called only by coexist_debug.c under the non-default CONFIG_ESP_COEX_GPIO_DEBUG
                     (contexts-2 ruling (b)); in the default image the pointer stays NULL
  settled:rom-dead   a ROM body nothing can enter (romlive.py DEAD: name and stub unbound, no ROM call,
                     no code or data word holding its address)
  settled:rom-nondefault  a ROM body bound only by esp32c3.rom.eco7.ld (CONFIG_ESP32C3_REV_MIN >= 101,
                     not the default 3) and called by no enterable ROM code
  settled:rom-timer-extent  an enterable ROM body: the register is the timer object of an OS-adapter timer
                     slot (ROM_SLOTS), offset >= 16 (the ETS_TIMER summary)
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

# Source basis of settled:timer-extent (gpm-close, 2026-12-22; ESP-IDF v6.1.1).
# The C3 OS adapter (esp_wifi/esp32c3/esp_adapter.c 639-642) fills the four timer slots with
# esp_coex_common_timer_{disarm,done,setfn,arm_us}_wrapper (esp_coex/esp32c3/esp_coex_adapter.c 102-120),
# each one direct call of ESP-IDF's ets_timer_* (esp_timer/src/ets_timer_legacy.c 43-99; no C3 ROM ld
# script binds an ets_timer_* name). What each does to the ETSTimer at ptimer (20 bytes: next +0,
# expire +4, period +8, func +12, arg +16):
ETS_TIMER = {
    "ets_timer_setfn": "if expire != 0x12121212: memset(ptimer, 0, 20), expire = 0x12121212; if arg == NULL: "
                       "esp_timer_create(&args{callback, parg}, &ptimer->arg) writes +16. Writes +0..+19 only.",
    "ets_timer_arm_us": "reads expire (assert) and arg; esp_timer_stop/start_once/start_periodic on the handle. "
                        "No write through ptimer.",
    "ets_timer_disarm": "reads expire and arg; esp_timer_stop. No write through ptimer.",
    "ets_timer_done": "if initialised: esp_timer_delete(arg), arg = NULL (+16), expire = 0 (+4).",
}
# None of them stores ptimer anywhere (the esp_timer keeps only callback and parg), so a later write
# through a retained copy cannot happen. Every write lands in [ptimer, ptimer+20); with ptimer at g_pm+k,
# k >= 16, the bytes +11 and +15 are never written (the census rows here have k >= 180).
TIMER_EXTENT = 20

# pm_beacon_offset_funcs_empty_init's stores (libpp pm_beacon_offset.o), installed in the default image
# by wifi_init.c's strong pm_beacon_offset_funcs_init (#ifndef CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE,
# default n) into the table pm_funcs_init allocates. Each stub is `ret` or `li a0,0; ret` (or returns a
# constant): no memory access. README "gpm-close" has the table's writer census.
EMPTY_STUB_SLOTS = {0: "empty_func_p_void_r_void", 4: "empty_func_p_u32_r_void", 8: "empty_func_p_void_r_void",
                    12: "empty_func_p_void_r_bool", 16: "empty_func_p_void_r_bool",
                    20: "empty_func_p_pconfg_r_void", 24: "empty_func_p_pvoid_r_void",
                    28: "empty_func_p_u8_r_void", 32: "empty_func_p_void_r_float",
                    36: "empty_func_p_void_r_void", 40: "empty_func_p_void_r_void",
                    44: "empty_func_p_ptsf_u32_r_void", 48: "empty_func_p_void_r_void",
                    52: "empty_func_p_void_r_void", 56: "empty_func_p_u8_u8_pu16_pfloat_r_void",
                    60: "empty_func_p_u8_u8_float_float_pparams_r_void", 64: "empty_func_p_u32_r_void"}

# The timer argument (README "gpm-close", item 2): esp_timer task: pm_beacon_monitor_timeout(&g_pm) ->
# pp_timer_process(9, &g_pm) -> s_timer_post (pp_timer.o .LANCHOR3 = .bss.s_timer_post; only writer
# pp_timer_register_post_cb, only caller ic_register_timer_post_cb, only caller ieee80211_ioctl_init with
# ieee80211_timer_process) -> ieee80211_timer_process(8, 9, &g_pm): msg = malloc(8), msg[0] = 9,
# msg+4 = &g_pm, pp_post(8, msg) (on failure free(msg)) -> ppTask sig 8 -> pp_wdev_funcs+356 =
# pp_timer_do_process(msg) -> g_pp_timer_info entry 9 = pp_timer_beacon_monitor(msg) ->
# pm_beacon_monitor_timeout_process(msg+4 = &g_pm); then free(msg).
# The second site (review 81): pm_beacon_monitor_init 0x66 tail-calls _timer_setfn(beacon_monitor_data,
# pm_beacon_monitor_tbtt_timeout, &g_pm). pm_beacon_monitor_tbtt_timeout(arg) = pp_timer_process(10, arg),
# then the same path with id 10: g_pp_timer_info entry 10 = pp_timer_beacon_monitor_tbtt(msg) ->
# pm_beacon_monitor_tbtt_timeout_process(msg+4 = &g_pm).
TIMER_ARG_CHAINS = {("pm_attach", "0x178"): ("libpp.a", "pm_beacon_monitor_timeout_process", "a0", "g_pm", 0),
                    ("pm_beacon_monitor_init", "0x66"): ("libpp.a", "pm_beacon_monitor_tbtt_timeout_process", "a0", "g_pm", 0)}


def argreg(text):
    """The argument register of an escape row's text. globflow writes "aN via rX" for a call and
    "jr rX (tail or switch) aN" for a flash tail call (review 81: the first version of this classifier
    took rX there); gpm_close_flow.py's first version wrote "jr rX aN" for a ROM tail call."""
    if text.startswith("jr"):
        m = re.fullmatch(r"a([0-7])", text.split()[-1])
    else:
        m = re.match(r"a([0-7])\b", text)
    return int(m.group(1)) if m else None

# Enterable ROM bodies with g_pm rows (romlive.py ENTERABLE): row kind -> (OS-adapter slot, argument
# register), read from the rev0/rev3/rev101 listings (README "gpm-close", item 4; the same in all three:
# a0 = g_pm_ptr word + 180 or + 260, the slot loaded from g_osi_funcs_p, then jalr a5 or tail jr t1).
ROM_SLOTS = {"pm_enable_sleep_delay_timer": {"ESC_IND": (228, 0), "ESC_ROMJR": (240, 0)},
             "pm_disable_sleep_delay_timer": {"ESC_ROMJR": (228, 0)},
             "pm_disable_dream_timer": {"ESC_ROMJR": (228, 0)}}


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
    romlive = {}
    if len(sys.argv) > 4:
        rev = None
        for line in open(sys.argv[4]):
            m = re.match(r"^#### (rev\d+)", line)
            if m:
                rev = m.group(1)
                continue
            m = re.match(r"^(\w+)\t0x[0-9a-f]+\t(\w[\w-]*)$", line.rstrip("\n"))
            if m and rev:
                romlive[("rom_" + rev, m.group(1))] = m.group(2)
    seeded = [tuple(x) for x in g.get("seeded", [])]
    resolved = g.get("resolved", [])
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
            live = romlive.get((arch, fn))
            cls = "MISSING:rom"
            if live == "DEAD":
                cls = "settled:rom-dead"
            elif live == "NON-DEFAULT":
                cls = "settled:rom-nondefault"
            # a ROM tail call: ESC_ROMJR (gpm_close_flow.py's first version) or globflow's own
            # ESC_IND "jr rX (rom tail) aN" (romjr fix, 2026-12-22)
            tk = "ESC_ROMJR" if kind == "ESC_ROMJR" or "(rom tail)" in text else kind
            if live == "ENTERABLE" and tk in ROM_SLOTS.get(fn, {}):
                disp, argn = ROM_SLOTS[fn][tk]
                callee = f"osi+{disp} {TIMER.get(disp, '?')}"
                if argreg(text) == argn and disp in TIMER and lowest >= 16:
                    cls = "settled:rom-timer-extent"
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
            argn = argreg(text)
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
                        cls = "settled:timer-arg-chain" if (fn, site) in TIMER_ARG_CHAINS and \
                            TIMER_ARG_CHAINS[(fn, site)] in seeded else "MISSING:timer-arg"
                elif "ptr_beacon_offset_funcs" in base:
                    callee, cls = f"ptr_beacon_offset_funcs+{disp}", "candidate:empty-stub"
                    if disp in EMPTY_STUB_SLOTS:
                        callee, cls = f"ptr_beacon_offset_funcs+{disp} {EMPTY_STUB_SLOTS[disp]}", "settled:empty-stub"
                elif "esp_mesh_quick_funcs" in base:
                    off = re.search(r"esp_mesh_quick_funcs\+0x([0-9a-f]+)", base)
                    callee = f"esp_mesh_quick_funcs+{int(off.group(1), 16) if off else disp}"
                    cls = "MISSING:mesh-quick"
                elif fn == "wifi_gpio_debug":
                    callee, cls = "registered debug callback (NULL by default)", "settled:gpio-debug-excluded"
        if cls == "candidate:empty-stub" and callee.startswith("ptr_beacon_offset_funcs+"):
            d = int(callee.split("+")[1].split()[0])
            if d in EMPTY_STUB_SLOTS:
                callee, cls = f"ptr_beacon_offset_funcs+{d} {EMPTY_STUB_SLOTS[d]}", "settled:empty-stub"
        counts[cls] += 1
        print(f"{kind}\t{arch}\t{fn}\t{site}\t{text}\t{[list(x) for x in rng]}\t{callee}\t{cls}")
    for arch, fn, site, ins, tgt, how in resolved:
        counts["settled:resolved"] += 1
        print(f"RESOLVED\t{arch}\t{fn}\t{site}\t{ins}\t-\t{tgt} ({how})\tsettled:resolved")
    for k, v in sorted(counts.items()):
        print(f"# {k}\t{v}")


if __name__ == "__main__":
    main()
