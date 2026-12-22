<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# wifi_connect_process 0xfc: g_ic+116 does not change inside the entry window

Author: n80-proofs2 (claude/n80-proofs2), 2026-12-21. **Status (2026-12-22): approved; infeasible
review 68 judged premise E closed (§4: the two open rows settled in ../ptapply/, the ROM-originated and
libespnow rows classed in ../ptapply/ESCAPES-rom.md), and 0xfc is in `tools/infeasible_sites.json`.**
(Originally: conditional, premise E reduced to 2 open rows.) It shares the window, **[P-abort]** (accepted,
2026-12-21 rulings) and Corollary P1 with [PROOF-wcp-menuconfig97.md](PROOF-wcp-menuconfig97.md)
(cited below as M§n).

**Review-62 check.** M's Lemma E was refuted: an aborted `ieee80211_ioctl` wait returns `ESP_OK`,
so a deinit and re-init can run while a surviving ppTask is still inside a connect frame. Nothing
below uses Lemma E or the ordering of deinit against queued requests.

- Every writer settled in §2 by task runs on ppTask. No writer of +116..119 runs in an
  application task (the census lists none in `esp_wifi_init_internal`, `wifi_init_in_caller_task`,
  `esp_wifi_deinit_internal` or `wifi_deinit_in_caller_task`).
- M's Corollary P1 (two ppTask instances never run handlers concurrently) was re-justified from
  `pp_create_task`/`pp_task_hdl` alone. It holds in review 62's trace.
- In that trace, the re-init's `wifi_init_process` (memset, `ieee80211_ifattach`) runs on the new
  ppTask, which exists only after the survivor has been deleted.

Archive and conventions: as in M. The domain, Kconfig boundaries and named windows are the same.

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `wifi_connect_process` 0xfc | `bnez a5,.L824` (a5 = `lw 116(s1)` at 0xfa, s1 = `g_ic` from 0x3e/0x48) | falls through only | taken is infeasible in domain, given premise E |

## 1. The window

0x46 `lw a5,116(a5)` / 0x4c `bnez a5,.L809`: the path continues only with word `g_ic`+116 = 0. It
then follows the same calls as M§1 to 0xfa, so the taken arm needs a non-zero store to
`g_ic`+116..119 between 0x46 and 0xfa (window W', a subpath of M's W). The only point in W' where
application code runs inline is the failed-allocation hook in slot 236, and **[P-abort]** (M§4)
applies to it unchanged.

## 2. Direct, indexed and bulk writers of g_ic+116..119

`globflow.py`, target `g_ic:116-119`, libnet80211.a + ROM ld names ([census-p2.txt](census-p2.txt)).
`g_ic` is written through anchors (the `--no-anchors` control in [controls-p2.txt](controls-p2.txt)
loses `ieee80211_ifattach` 0x88). Each row is listed below with how it is settled:

| Row | Address written | Settled by |
|---|---|---|
| STORE `ieee80211_ifattach` 0x88 | +116 | runs only under `wifi_init_process` (IPC, ppTask), [roots-gic116.txt](roots-gic116.txt) |
| STORE `ieee80211_mesh_quick_init` 0xd0 | +116 | only under `wifi_mesh_ie_init_progress` (IPC handler, address taken in `esp_wifi_vnd_mesh_init`) |
| STORE `ieee80211_mesh_quick_deinit` 0x56 | +116 | only under `wifi_mesh_ie_deinit_progress` (IPC, `esp_wifi_vnd_mesh_deinit`) |
| BULK `wifi_init_process` 0x4c memset 760 | +0..+759 | IPC, ppTask |
| BULK `scan_profile_check` 0x640 memcpy | from +492 | destination above +119 |
| BULK `wifi_connect_process` 0x2b6 memcpy 6 | +720 + 6·slot | destination above +119; also outside W' |
| INDEXED `esp_wifi_set_ap_key_internal` 0x66 | +320 + 4·s0 | s0 is a byte: `zext.b` at 0x26 and 0x96, or `ieee80211_get_ptk`'s `lbu a0,308(a0)` / `li a0,0`. So the address is ≥ +320 (s0 + 80 ≤ 335, no wrap) |
| INDEXED `ieee80211_mt_key_set_mask` 0x1a, `_clear_mask` 0x1e | +456 + 4·a0 | a0 = `lbu 9(peer)` in libespnow `mt_set_lmk` +0x4c / `mt_clear_lmk` +0x18, a byte. So the address is ≥ +456 |
| INDEXED `ieee80211_ccmp_decrypt` 0x194/0x196 | +428/+432 + index | roots: rx dispatch (`sta_rx_cb`, `net80211_funcs` slots) and the `ieee80211_ampdu_age_handle` ieee80211 timer, all on ppTask |
| INDEXED `ieee80211_set_appie` 0x13a | +84 + index | root `wifi_set_appie_process` (IPC, ppTask) |
| INDEXED `wifi_station_set_config_local_2.constprop.0` 0x456 | +750 + index | root `wifi_set_config_process` (IPC, ppTask) |

Root classes are as in the reviewed PROOF-started §C (`evidence/c3-snowball-07/strength/started/`):

- IPC handlers run on ppTask, inline when the caller is ppTask.
- `net80211_funcs` receive slots and `sta_rx_cb` (`ppRxPkt`) run on ppTask.
- The ieee80211 timers dispatch through `pp_post` into `ieee80211_timer_do_process`.

Interrupt handlers reach none of these rows.

**Note (2026-12-22, W-ISR-API).** An application log hook that runs in interrupt context (e.g. `wDev_ProcessFiq` → `pp_post`'s WARNING) and calls non-`FromISR` FreeRTOS or Wi-Fi APIs is outside the FreeRTOS contract; such executions are out of domain as the named UB window W-ISR-API (COORDINATOR-NOTES 2026-12-21; ../ptapply/PROOF-mbn-gic16.md §5).

So every writer that can reach +116..119 runs only on ppTask. While ppTask is inside W', such a
writer runs only nested inside W', i.e. through application code in W' (**[P-abort]**); M's
Corollary P1 excludes a second ppTask instance running these writers while W' is live; that
holds even when aborted waits let a deinit and re-init complete early (review 62). This needs no bound on the unbounded indices in the last three
rows: they are settled by task, not by address.

## 3. ROM

ROM code reaches `g_ic` through `g_ic_ptr` (0x3fcdf860). In rev0, rev3 and rev101, 13, 13 and 17
functions load `g_ic_ptr` (`lui r,0x3fce0` with `-1952(r)`). None of them contains a store with an
immediate offset of 113..119. That is an intra-procedural check only: a ROM callee that receives
`g_ic` as an argument is not covered. It belongs to premise E.

**Note (2026-12-22, review 68).** The 13/13/17 counts above came from a check review 68 found unsound; they are superseded by the flow-sensitive `../ptapply/romflow.py` (18/18/17 functions deriving `g_ic`, still no store to +113..119; `../ptapply/rom-gic16.txt`). The conclusion is unchanged.

## 4. Premise E: the escape residue (79 of 81 rows settled, 2 open)

**Note (2026-12-22, globflow order fix).** The order-independent globflow (claude/pp-refresh 397ec7fd)
finds 5 more escape sites for `g_ic:116-119` than census-p2.txt (`chm_init` 0xdc, `clear_bss_queue`
0x74, `ieee80211_scan_attach` 0x9a, `scan_add_ssid.isra.0` 0x1ce, `scan_start` 0xe0) and the `wifi_log`
0x98 frame escape (missed-rows.tsv there: 10 rows). They are classed in
[../ptapply/ESCAPES-rom.md](../ptapply/ESCAPES-rom.md) ("Rows the single-order census missed"); none
reaches +116..119.

The census's 30 escape groups are 81 distinct (site, register) rows. In each, a `g_ic`-derived
address is in a register at a call outside libnet80211 or at a function-pointer call. Premise E is
that none of these callees writes `g_ic`+116..119 from another task, either during the call or
later through a retained copy.

[ESCAPES-gic.md](ESCAPES-gic.md) classifies every row:

| Class | Rows | How it is settled |
|---|---|---|
| NL | 18 | the register is not read by the callee (`livein.py`, with ROM-bound callees on their ROM bodies) |
| NS | 15 | the slot's prototype does not take the register |
| T | 14 | `ETSTimer` at +588/+700 in timer slots |
| R | 10 | read-only, non-retaining libpp callees |
| NR | 6 | ROM-bound callees |
| P | 7 | ppTask-only functions with synchronous callees |
| K | 4 | FTM, not linked |
| V | 2 | variadic, formatted only |
| M | 2 | `read_mac` |
| NJ | 1 | jump table |

Two rows stay open, both in the provenance of a loaded pointer:

- `free_bss_info` 0x54;
- `ieee80211_crypto_encap` 0x72.

`free_bss_info` needs a heap points-to lemma. `ieee80211_crypto_encap` needs the rest of the
transmit-path context census ([CONTEXT-census.md](CONTEXT-census.md) §2).


Both rows are now settled (review 68; ESCAPES-gic.md classes F and W) and the ROM-originated rows are
classed in ../ptapply/ESCAPES-rom.md, so premise E holds and the 0xfc taken arm is infeasible.
`wifi_connect_process` stays partial for its other one-way sites.

## Reproduce

As in M, plus:

```sh
# escape triage: see ESCAPES-gic.md, Reproduce
python3 -B $G/globflow.py --lst lst --archives $A --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld \
  --target g_ic:116-119 --json gic116.json && python3 -B $G/report.py gic116.json
for f in ieee80211_ifattach ieee80211_mesh_quick_init ieee80211_mesh_quick_deinit wifi_init_process \
         ieee80211_ccmp_decrypt ieee80211_set_appie wifi_station_set_config_local_2.constprop.0 \
         esp_wifi_set_ap_key_internal ieee80211_mt_key_set_mask ieee80211_mt_key_clear_mask; do
  python3 -B cg.py lst classify $f; done
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_wifi_set_ap_key_internal $A
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ieee80211_get_ptk $A
E=$IDF_PATH/components/esp_wifi/lib/esp32c3/libespnow.a
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=mt_set_lmk --disassemble=mt_clear_lmk $E
```
