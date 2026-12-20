<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_handle_tbtt_interval` 0x24: the zero-DTIM arm always finds a stored period of 1

C3 snowball 08, libpp strength (group E). Desk only, from the pinned flash archives (`libpp.a`,
`libnet80211.a`, `libmesh.a`), the ESP-IDF adapter sources, and the ROM rev0/rev3/rev101 listings.

**Review 43 (2026-12-20):**
- **0x24: approved** (infeasible). It is now in the ledger's `infeasible_sites`.
- **0x28: held (private); see coordinator.** The body stays partial.

This file was first submitted on 2026-12-19 as a proof for both sites. It now carries the 0x24
argument only, with the reviewer's corrections folded in.

## The site

`pm_handle_tbtt_interval(interval, tim)` compares the DTIM period carried in the received TIM element
(`tim` + 3) with the stored DTIM period, `g_pm` + 11.
- When `tim` is NULL it skips the comparison.
- When the TIM period is 0, it accepts a stored period of 1. That test is 0x24.
- Every other combination either goes on to the period comparison or ends in the assert hang.

0x24's one-way arm is its fall-through: a TIM period of 0 together with a stored period that is not 1.

## Claim

Whenever the comparison runs with a TIM period of 0, the stored period is 1, so 0x24 always takes its
branch.

## Proof

1. **The TIM comes from the parse that just ran.**
   - The only caller of `pm_handle_tbtt_interval` is `pm_update_next_tbtt`, at three call sites. Each
     passes `pm_update_next_tbtt`'s third argument as `tim`.
   - `pm_start` and `pm_on_probe_resp_rx` pass 0 for that argument, so the comparison is skipped.
   - `pm_on_beacon_rx` calls `pm_update_next_tbtt` only when `pm_parse_beacon` returned nonzero. It
     passes the TIM that `pm_parse_beacon` reported.
   - In ROM, `pm_on_beacon_rx` and `pm_parse_beacon` are unbound, and ROM `pm_on_beacon_rx` has no
     reference anywhere. The app's `pm_on_beacon_rx` sits in `pp_wdev_funcs` slot +428.
2. **Both reads see the same byte.** The parse reads the TIM period, and later the comparison reads it
   again, from the same received frame. The frame's end excludes the FCS, so even a truncated TIM at
   the very end of the frame is read from inside the same buffer. Nothing modifies that buffer between
   the two reads.
3. **The parse stores the clamped TIM period.** On every path that returns nonzero with a TIM,
   `pm_parse_beacon` replaces a TIM period of 0 by 1 and stores the result into `g_pm` + 11. Its final
   store also clamps a stored 0 to 1. So with a TIM period of 0, the parse leaves `g_pm` + 11 = 1.
4. **Every other writer stores 1.** The writer scan covers all of `libpp.a`, and is anchor- and
   addend-aware: it follows stores through `.LANCHOR0` or `g_pm` with any addend or tracked base
   offset. It finds exactly six stores, all in `pm.o`:
   - three in `pm_parse_beacon` (step 3);
   - `pm_start` stores 1;
   - `pm_stop` stores 1;
   - `pm_attach` stores 1, in the same call as, and after, the `memset` that zeroes `g_pm`.

   Five other objects reference `g_pm` (`pm_beacon_offset.o`, `pm_coex.o`, `hal_tsf.o`,
   `if_hwctrl.o` and `wdev.o`), and none of them stores to offset 11. The ROM rev0, rev3 and rev101
   listings contain one writer of `*g_pm_ptr` + 11, ROM `pm_parse_beacon`. It is unbound, and no ROM
   code or data refers to it.

From 3 and 4: once the parse has run with a TIM period of 0, every value any writer can put in
`g_pm` + 11 is 1, whatever runs in between and in whatever order. So 0x24 finds a stored period of 1.
This argument needs no task-context or ordering lemma.

## Writer contexts (reviewer's corrections; not needed for 0x24)

These corrections are recorded for later lemmas that do depend on task context:
- **IDF C entry points.** Two more reach the writers from `ppTask` callbacks:
  - `wpa_deauthenticate` -> `esp_wifi_deauthenticate_internal` calls `ieee80211_sta_new_state`
    directly, not through ioctl. It is reached from EAPOL-Key processing (the RX callback) and from
    `eapol_txcb` (the TX-done callback).
  - `wpa_neg_complete` -> `esp_wifi_auth_done_internal` -> `cnx_auth_done` -> `pm_start`, also from
    EAPOL-Key processing.
- **Mesh slot readers.**
  - `esp_mesh_quick_funcs` +156 is read only by `wifi_mesh_ps_duty_cycle_set_process`.
  - +24 is read by `hostap_recv_mgmt` and `sta_recv_assoc`.
  - +148 is read by `pm_on_beacon_rx`, before the parse.

## Regeneration

Everything above comes from `riscv32-esp-elf-objdump -dr` of the pinned `libpp.a`, `libnet80211.a`
and `libmesh.a`, and `-d` of the C3 ROM ELFs. The ROM slot facts come from
`evidence/c3-snowball-07/strength/wdevslots/out/`. No listing is stored here.
