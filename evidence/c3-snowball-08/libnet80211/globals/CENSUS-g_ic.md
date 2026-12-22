<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# g_ic writer census: +581..+582, +584 and +0x1e4 (n80-globals, 2026-12-21)

**Scope.**
- Input: `globflow.py` over libnet80211.a, with the C3 ROM linker-script names, which resolve
  `g_ic_ptr` and other ROM-ld data.
- Every call that leaves libnet80211 is listed as an `ESC_EXT` row with its offset.
- The output is [`census-gic.txt`](census-gic.txt).
- The run over all 17 archives and the rev0/3/101 ROM bodies was started on a build host but had not
  finished at handover. Its ESC_EXT boundary is exactly the set of callees that the
  all-archive run would follow.

So this census is sound within libnet80211, with three classes of residual that still need an
argument:
- the INDEXED rows;
- the BULK rows of unknown length;
- the escape groups.

**It is not yet a closed writer set.**

## Direct writers found (exact offset)

| Target | Writers |
|---|---|
| +581 | wifi_hw_start 0x112; wifi_hw_stop 0x88; wifi_stop_process 0xf0 |
| +582 | wifi_hw_start 0x11c; wifi_hw_stop 0x8c; wifi_rf_phy_enable 0xa2; wifi_rf_phy_disable 0x4e; wifi_stop_process 0xfa |
| +584 | ieee80211_ht_attach 0x12e; ieee80211_ht_deattach 0x5c |
| +0x1e4 | sta_rx_csa 0x158; cnx_softap_csa 0x11a |
| all | wifi_init_process 0x4c memset(g_ic, 0, 760) |

- The +581/+582 rows match the eight direct writers named in strength-ioctl/DEBT-gic-state-masks.md.
  That file is on claude/n80-s-ioctl3.
- The ROM copies of wifi_rf_phy_enable/disable write +582 through `g_ic_ptr`. They are the ROM side
  of the same two bodies, and the all-archive and ROM run reports them. Their callers are in the
  protocol notes held with the coordinator.

## Residuals, compared with the previous attempt

The previous attempt (gicscan.py) left 139 escapes, 56 indexed accesses and 37 jump-table functions
unfollowed. globflow.py follows direct calls, returns, pointer cells, the stack and jump tables
(every label). It also bounds most index registers. What remains for +581/+582 (the same set
overlaps +584 and +0x1e4) is:

- **14 INDEXED rows in 11 functions.** Seven have bounded ranges:
  - `g_ic+320..` node table: cnx_node_alloc, cnx_node_remove, hostap_recv_mgmt,
    esp_wifi_set_ap_key_internal;
  - `ieee80211_set_tim` from +431;
  - `ampdu_alloc_rx_ba_index` from +470.

  These need an index bound that the branch refinement did not carry, for example through a
  register copy. Five are unbounded with a hint:
  - `ieee80211_ccmp_decrypt` +428/+432;
  - `ieee80211_mt_key_set/clear_mask` +8;
  - `ieee80211_set_appie` +84;
  - `wifi_station_set_config_local_2.constprop.0` +750.

  Here a parameter joined a g_ic-derived pointer with an unbounded index (the analysis is
  context-insensitive). Each needs a by-hand caller check.
- **2 BULK rows.**
  - `scan_profile_check` 0x640 memcpy to +492, length unknown.
  - `wifi_connect_process` 0x2b6 memcpy of 6 bytes with base hint +720.
- **30 escape groups (97 sites).**
  - **ESC_EXT (21 callees outside libnet80211).** Mostly libpp `ic_*`/`pm_*`, given g_ic+0 or a
    field address (+420, +448, +492, +520, +526, +700). The all-archive run follows these.
  - **ESC_IND.** OS-adapter calls through `g_osi_funcs_p` (timer at +588, +304/+420 queues, +700).
    The `wifi_log` vararg call has a7 reported, and a4 has small unbounded offsets from a loop.
- **COARSE.** `ieee80211_crypto_bip_encrypt` reached no fixpoint, even without integer ranges.
  Its g_ic exposure must be checked by hand.

## What each item needs from here

- **Items 1 and 4 (+581/+582, +584).** The remaining sites are open for protocol reasons (see the
  README), so the residual triage does not change their status today.
- **Item 2 (+0x1e4).** PROOF-update-channel-local.md's G5 needs the same residual set triaged
  against byte +484. Each of the 14 INDEXED rows must be shown off +484, and each escape group must
  be shown not to write +484.
