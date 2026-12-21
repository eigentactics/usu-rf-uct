# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Flow-insensitive pp_wdev_funcs slot-reader census for one ESP32-C3 ROM listing (libpp desk 4).

usage: python3 -I fnslots.py ROM.dis            (ROM.dis = riscv32-esp-elf-objdump -d esp32c3_revN_rom.elf)

romslots2.py follows a table-pointer load for 40 instructions, so a reader whose base register was
loaded earlier is missed (rev0 wDev_IndicateAmpdu's +484 read at 0x40042ea4 is one). This census
takes every ROM function that loads the pp_wdev_funcs pointer (lw with displacement -1704) and
reports, for each slot below:
  any      every `lw rd, OFF(base)` in such a function, whatever the base (over-approximation);
  tracked  only loads whose base register is loaded from -1704 somewhere in the function, or is
           an `mv` copy of one (still flow-insensitive, so a reused register can show up; desk-4
           reads those by hand: README-desk-4.md).
Slots are the desk-4 bodies' pp_wdev_funcs offsets (review-23 slot map)."""
import collections, re, sys

SLOTS = {56: "rssi_margin", 96: "hal_mac_is_low_rate_enabled", 308: "esf_buf_recycle_default_handler",
         468: "wdev_csi_hw_bug_check", 476: "lmacRxDone", 484: "wDev_SnifferRxAmpdu", 492: "ic_obtain_key",
         720: "wDev_record_ftm_data", 724: "lmac_record_txtime", 728: "wDev_IndicateCtrlFrame",
         736: "wDev_ftm_set_t1t4", 744: "lmac_update_tx_statistic"}

funcs = collections.OrderedDict()
fn = "?"
for line in open(sys.argv[1]):
    m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
    if m:
        fn = m.group(2); funcs.setdefault(fn, []); continue
    m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
    if m:
        funcs.setdefault(fn, []).append((m.group(1), m.group(2), m.group(3).split("#")[0].strip()))

anyhits, tracked = collections.defaultdict(list), collections.defaultdict(list)
seeds = 0
for f, ins in funcs.items():
    tab = {re.match(r"(\w+),", a).group(1) for _, op, a in ins if op == "lw" and re.search(r",-1704\(", a)}
    if not tab:
        continue
    seeds += 1
    for _ in range(3):
        for _, op, a in ins:
            if op == "mv":
                d, s = a.split(",")
                if s in tab:
                    tab.add(d)
    for ad, op, a in ins:
        m = re.match(r"\w+,(-?\d+)\((\w+)\)$", a)
        if op == "lw" and m and int(m.group(1)) in SLOTS and m.group(2) != "sp":
            anyhits[int(m.group(1))].append(f"{f}@{ad}")
            if m.group(2) in tab:
                tracked[int(m.group(1))].append(f"{f}@{ad}")
print("functions loading the table pointer:", seeds)
for off in sorted(SLOTS):
    print(off, SLOTS[off], "tracked:", tracked.get(off, []), "any:", anyhits.get(off, []))
