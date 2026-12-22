<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Analysis debt: the g_ic+581 / g_ic+582 state-mask asserts

Sites:
- wifi_hw_start 0x1e, 0x54
- wifi_hw_stop 0x1a, 0x50
- wifi_rf_phy_enable 0x1c
- wifi_rf_phy_disable 0x18

Each tests bit `id` of one of two byte masks in g_ic. When the bit is in the wrong state, the body
logs and then executes `j .`:
- **+581, the started mask.** hw_start requires the bit clear; hw_stop requires it set.
- **+582, the RF/PHY-enabled mask.** hw_start and rf_phy_enable require the bit clear; hw_stop and
  rf_phy_disable require it set.

The other arms need the masks to be out of step with the call sequence. Proving them infeasible
needs two things:
- a complete writer set for both bytes;
- the order in which callers on every task and context reach these functions.

Neither closes yet, so these sites stay open as analysis debt. Below is what was done.

## 1. Writer census (does not close)

[`gic/gicscan.py`](gic/gicscan.py) is an anchor- and addend-aware dataflow census. It tracks
g_ic-derived addresses through each function's CFG. Those addresses come from three sources:
- the symbol `g_ic` plus its addend;
- `.LANCHOR5` and `.bss.g_ic` inside ieee80211.o, which alias g_ic's section;
- loads of `g_ic_ptr`, which net80211_data_ptr_init sets and ROM reads.

It reports stores and bulk writes that cover the range, pointer escapes, indexed accesses, and
functions where a jump table drops the state. Its output for +581..+582 is
[`gic/gic581-582.txt`](gic/gic581-582.txt).

**Direct writers found:**
- wifi_hw_start (`112`, `11c`);
- wifi_hw_stop (`88`, `8c`);
- wifi_rf_phy_enable (`a2`);
- wifi_rf_phy_disable (`4e`);
- wifi_stop_process (`f0`, `fa`);
- wifi_init_process's memset of all of g_ic (`50`).

No other bulk destination covers 581..582.

**Why it does not close:**
- **139 escapes.** g_ic-derived pointers are passed to callees (18 of them through function
  pointers) or stored to memory. Some of these are spurious, because the scanner checks every
  a-register at a call whatever the callee's arity. Each real one needs the callee's own census.
- **56 indexed accesses** of the form `g_ic + k + index` (key tables, IE tables, BA indices). Each
  needs an index bound that keeps it away from 581..582.
- **37 functions with a jump table.** The state after the `jr` is dropped. There is also one
  iteration limit (_do_wifi_stop).
- **Mask ROM.** wifi_rf_phy_enable and wifi_rf_phy_disable are ROM-bound in retail
  (`esp32c3.rom.ld:899-900`; ledger `runs_from: rom`). The rev0, rev3 and rev101 ROM copies also
  store to +582, through `g_ic_ptr`. Under the 2026-12-18 ROM-bound ruling, the ROM callers that
  reach those copies belong to the caller set.
- **`.rodata.CSWTCH.531`** holds `&g_ic+140..+152`. Its users were not followed. They are far from
  581, but that is not proved.

## 2. Caller order (not analysed)

Callers of the asserting bodies:
- wifi_start_process, wifi_stop_process, wifi_hw_mode_switch and wifi_set_promis_process, which are
  ioctl handlers on the Wi-Fi task;
- for the rf_phy pair, also:
  - the libpp power-save paths (`pm_disconnected_wake`, `pm_disconnected_sleep`, and the
    `.wifislprxiram` sleep and wake bodies);
  - the `net80211_funcs` slot table (net80211_funcs_init stores both functions there);
  - the ROM copies.

The invariant needed is this: for each id, a power-save disable or enable never leaves +582 out of
step with +581 when a start or stop handler runs. That spans the libpp power-save state machine,
its execution contexts, and ROM code. It was not analysed here.

## What would close it

1. Follow each escape and each indexed access in `gic581-582.txt` to a bound, or to a callee census
   that stays off 581..582.
2. Resolve the jump tables from their `.rodata` relocations, so that no state is dropped.
3. Add the ROM writers and their callers, from the three ROM listings.
4. Write a protocol argument for the power-save sleep and wake calls against the start and stop
   handlers. It must name each task and context, and any priority assumption (2026-12-18 ruling).
