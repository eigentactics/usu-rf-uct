<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 11: package 3, `started` / `on_channel` in `pm_coex_tbtt_process`

Reviewer: independent subagent (Claude). Work dir: `reviewer/`. I wrote verdicts before reading the proofs, in
`reviewer/verdicts-before-proofs.txt`. A post-proof correction is appended at its end.

**Target**

| Field | Value |
|---|---|
| Archive | `libpp.a`, sha256 `cc2a0cf5…16333` |
| Member | `pm.o` |
| Function | `pm_coex_tbtt_process`, `.text.pm_coex_tbtt_process` at offset 0 |
| Global | `g_pm` = `.bss.g_pm` (`.LANCHOR0`), 0x248 bytes |
| `started` | `+14` |
| `on_channel` | `+15` |

## Verdicts

| Site | Meaning | Verdict |
|---|---|---|
| 0x7c taken | `started == 0` at 0x78 | **Approved, infeasible** |
| 0xf8 taken | `started == 0` at 0xf4 | **Approved, infeasible** |
| 0x11e taken | `on_channel == 0` at 0x11a | **Approved, infeasible** |

I reached each verdict on my own before reading the proof. The proof reaches the same conclusions, but its
enumeration of the indirect calls that run outside `ppTask` is incomplete; see "Required amendments" below.

## Method (independent)

**1. Stores to +14 and +15.**
- I ran review 10's `gpmflow.py`, copied, on every libpp member that references `g_pm`. The flow files are
  `reviewer/flow14-*.txt`.
- I ran the IPA (`reviewer/ipa14.py`) from every escaped `&g_pm`. It produced no hit.
- In ROM I used review 10's `romflow-gpm-rev{0,3,101}` and my own grep of ROM `sb`/`sh` at offsets 12–15 and
  `sw` at offset 12. No ROM store uses a `g_pm` base.
- Writers of +14:
  - `pm_start`+0x216 stores 1.
  - `pm_stop`+0x11a stores 0.
  - `pm_attach`+0x1e clears it with `memset(&g_pm, 0, 0x248)`.
- Writers of +15:
  - Store 1: `pm_attach`+0x80, `pm_start`+0x66, `pm_disconnected_start`+0x52, `pm_on_channel`+0x2c/+0x38.
  - Store 0: `pm_off_channel`+0x2c/+0xc8.
- This matches the proof's `started-writers.json` and its +15 list.

**2. Call graph.** I wrote my own tools in `reviewer/tools/`:
- `rcg.py` builds a reverse-reference database over all 17 extracted C3 archives. The archive SHA-256s were
  re-verified (`reviewer/archive-shas.txt`).
- `closure.py` computes direct-call ancestors and the address-taken frontier.
- `fwd.py` computes the forward direct closure.
- `indirect.py` lists the non-OS-adapter `jalr`/`jr` sites in a closure, with each call register's def chain.

**3. Contexts.**
- **`ppTask`** is named "wifi". Its priority is `_task_get_max_priority()-2` = 25−2 = 23 (`pp_create_task`+0x148).
  I recomputed the OS-adapter offsets for C3 from the preprocessed `wifi_osi_funcs_t`
  (`reviewer/osi-offsets.txt`).
- **Other tasks at priority 23 or higher:**
  - The BT controller task, `ESP_TASK_BT_CONTROLLER_PRIO` = 23. `configUSE_TIME_SLICING`=1, so it round-robins
    with `ppTask`.
  - Application tasks, up to priority 24.
  - The C3 is unicore, so there is no IPC task.
- **Lower-priority tasks:** `esp_timer` runs at 22 and the event loop task at 20.
- **Root classification:**
  - Interrupt handler (`wDev_ProcessFiq`), coex callbacks (`esp_wifi_internal_on_coex_*`) and the pm/pp
    OS-adapter timer callbacks: their forward closures reach only `pp_post`/`esp_wifi_ipc_internal`.
  - The tx path from app or tcpip tasks: no writer in its closure.
  - `pm_attach` ← `ic_init` ← `wifi_lmac_init` ← `wifi_init_process`. This is an `ieee80211_ioctl` handler, so it
    runs in `ppTask`.
  - IDF source: `esp_wifi_deauthenticate_internal`, called inline from `wpa_sm_deauthenticate`.
    - It is reached only from EAPOL-key rx processing (`ppTask`) and from `eapol_txcb`.
    - `eapol_txcb` is a tx-done callback whose ancestor closure has only `ppTask` roots. ROM copies are reachable
      only through uncalled `__call_*` vectors or slots.
    - The `pmksa` `free_cb` deauth is compiled out under `ESP_SUPPLICANT`.
    - `wpa2T` (priority 7) never reaches it.

**4. The `esp_timer` context.** `cnx_obss_scan_timeout` is the established case. It runs net80211
scan/chm/offchan code in the timer task without `wifi_api_lock`. I enumerated every non-OS-adapter indirect call
in its closure, then expanded the closure with each call's possible targets (`reviewer/indirect-esptimer*.txt`,
`reviewer/fwd-esptimer-expanded.txt`):

| Call site | Possible targets |
|---|---|
| `scan_done` `jalr s4` (scan-done callback) | `cnx_start_handoff_cb`, `cnx_obss_scan_done_cb`, `scan_done_restore_mac_wrapper`, or an application callback |
| `pm_offchan_execute_ready_cb` (offchan ready callback) | `scan_start_handler`, `roc_sess_handler`, `offchan_action_tx_sess_handler` |
| `chm_cancel_op` (`g_chm`+28, status 4) | `scan_done`, `cnx_connect_op`, … |
| `chm_change_channel` (`g_chm`+20, start callback, status 0) | `scan_op_start`, `roc_op_start`, `offchan_txop_start`, `cnx_probe_rc` |
| `chm_end_op` (`g_chm`+24) | `scan_op_end`, `roc_op_end`, `offchan_txop_end` |
| `roc_*` +16 (user callback) | ftm/espnow/application callbacks |
| `cnx_do_handoff` → `wpa_cb` +16/+8 | IDF `wpa_sta_disconnected_cb` / `wpa_sta_connect` (read; no deauth) |
| `pm_send_nullfunc` | `ieee80211_pm_tx_null_process` |
| `pp_process_hmac_waiting_txq` | `ieee80211_output_process` |
| `esp_mesh_quick_funcs` +128/+132/+140 | `esp_mesh_pm_*`; +132 is gated by `g_mesh_is_started` (Lemma M) |

None of these closures contains `pm_stop` or `pm_attach`. The only target that reaches `pm_stop` is
`cnx_connect_op`:
- In this context it is called only as the chm cancel callback, with `a1=4`.
- It moves `a1` into `s2` at +0x10 and returns at +0x50 (`bnez s2`), before `ieee80211_mlme_connect_bss`.
- It is installed as a chm start callback only by `cnx_connect_to_bss`, which is absent from the `esp_timer`
  closure.

So `esp_timer` can write +15 (both 0 and 1) but never +14.

**5. The window.**
- **`pm_tbtt_process` 0x36 → `pm_coex_tbtt_process` 0x78/0xf4.**
  - The forward closure of the window's callees has 45 functions, the same as the proof's `window`. It contains
    neither `pm_stop` nor `pm_attach`.
  - Its non-OS-adapter indirect calls are the `ptr_beacon_offset_funcs` slots (+12/+16/+36) and the
    `wifi_gpio_debug` hook. The beacon-offset functions reach no writer.
  - `ppTask` can block in `pm_dream` → `wifi_rf_phy_enable` → `esp_phy_enable` (`s_phy_access_lock`). While it is
    blocked, any task may run, but no non-`ppTask` context clears `started`.
- **0xfe → 0x11a.** The code is `lbu 542`, then `hal_pm_unblock_txq` (an MMIO read-modify-write), then
  `ppCheckTxConnTrafficIdle`, which calls `lmacGetTxFrame`, `ppCheckIsConnTraffic` and `__ctzsi2`.
  - These functions make no OS-adapter calls and no indirect calls, so the code cannot block.
  - Only an interrupt or a task at priority 23 or higher could interleave. The BT controller is time-sliced at 23;
    application tasks can run at 23/24.
  - No interrupt handler, BT controller code or public API (which posts through `ieee80211_ioctl`) runs
    `pm_off_channel`/`pm_attach` inline.
  - `esp_timer` (22) cannot run, because `ppTask` is ready.
  - So +15 equals the non-zero value tested at 0xfe. With 0xf8 infeasible, 0x11e is infeasible.

**6. Callers.**
- `pm_coex_tbtt_process` has one live caller, flash `pm_tbtt_process` at +0x136.
- Slot 628 of `pp_wdev_funcs` is read only by ROM `pm_tbtt_process`. That function is reachable only through
  `__call_pm_tbtt_process` 0x400016a0, which no ROM code calls and which `esp32c3.rom.ld` comments out.
- The callers of `pm_tbtt_process` (`pp_timer_tbtt`, `pm_on_tbtt`, `pm_on_tsf_timer`,
  `pm_beacon_monitor_tbtt_timeout_process`, and ROM `pm_on_tbtt` via slot 632) are all reached from `ppTask`
  dispatch.

## Controls

| Control | Expected | Result |
|---|---|---|
| `gpmflow` known positive (`pm_attach` `sb zero,468`) | found | found |
| `gpmflow` planted asm (`reviewer/controls/plant.S`: derived-base `sb zero,6(a5+8)` and `sh zero,14`) | 2 `STORE_HIT` | 2 `STORE_HIT` |
| Planted graph edge `pm_dream_timeout` → `pm_stop` (`reviewer/controls/rcg-planted.json`) | `closure.py` lists `pm_dream_timeout` as an address taken by `pm_attach` (an OS-adapter `timer_setfn` site); `fwd.py` from the `esp_timer` callbacks finds `pm_stop` | as expected; absent without the plant |
| Established positive `cnx_obss_scan_timeout` → `pm_off_channel` | found | reproduced |
| Indirect positive: `cnx_connect_op` as a root | reaches `pm_stop` | reaches `pm_stop` (shows the expanded-closure check is not vacuous) |
| ROM slot grep: ROM `pm_tbtt_process` `lw 628` and ROM `pm_on_tbtt` `lw 632` | found | found |
| Filters: a mawk `\s` regex silently matched nothing | caught | rewritten with `[ \t]` |

## Disagreements with the proof (none change a verdict)

1. **The `esp_timer` indirect-call enumeration in part C is incomplete.** The proof names only
   `chm_cancel_op`/`chm_end_op` and mesh slot 132. The timer-task closure also makes indirect calls through:
   - `scan_done`'s done callback (`jalr s4`), which includes application callbacks from
     `esp_wifi_promiscuous_scan_start`;
   - `pm_offchan_execute_ready_cb` (`g_offchan_ready_cb`);
   - `chm_change_channel` (`g_chm`+20 start callback, called with status 0, not 4);
   - the `roc_op_end`/`roc_sess_handler` user callback (+16);
   - `cnx_do_handoff` → `g_ic`+436 (the IDF `wpa_funcs`: `wpa_sta_disconnected_cb`, `wpa_sta_connect`);
   - `pm_send_nullfunc`, `pp_process_hmac_waiting_txq`, and mesh slots +128/+140.

   I checked every one; none reaches `pm_stop`/`pm_attach`. The proof's sentence "Its paths into table-dispatched
   code are …" should list them, or cite a tool that enumerates them.
2. **Part D does not discuss the window's non-OS-adapter indirect calls**: the `ptr_beacon_offset_funcs` slots and
   the `wifi_gpio_debug` hook. The beacon-offset ones are benign. The gpio hook is unresolved by both of us, so it is
   a residual assumption.
3. **Contexts not named in the proof:**
   - The BT controller task at priority 23 with time slicing. This is the one task that can preempt `ppTask`
     inside the 0xfe–0x11a window without `ppTask` blocking, so it should be named. It reaches no writer.
   - Mesh tasks and timers (`esp_mesh_nwk_task_init`) are in `setfn_callbacks` and reach no writer.
4. **Where my notes were wrong and the proof is right:** before reading the proof I named `wifi_api_lock` (from
   `pm_dream` → `esp_wifi_get_mode`) as a `ppTask` block point. Retail `wifi_api_lock` skips the mutex when
   `current_task_is_wifi_task()` returns true (+0x22). The proof is correct, and my verdicts file carries the
   correction.

## Required amendments before counting these sites as strong

Add points 1–3 to `PROOF-started.md` (or `started_scan.py` output) so the indirect-call coverage outside `ppTask`
is explicit, and state the default-sdkconfig dependency: `configMAX_PRIORITIES`=25 and
`ESP_TASK_TIMER_PRIO`=22, with `ppTask` above the timer task. The verdicts are approvals on the merits; these are
documentation fixes.

## Residual assumptions (shared with the proof)

- Default sdkconfig priorities.
- Lemma M.
- The `wifi_gpio_debug` hook pointer and the crypto/`esf_buf` jump tables were not chased.
- Application callbacks use only public APIs. Those post to `ppTask` when called outside it, and once
  `esp_wifi_init` has returned, a second `esp_wifi_init` cannot run `pm_attach` concurrently.
