<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sta_rx_eapol 0x1e2 / 0x1e8: g_ic+509 across the VERBOSE-log window (DRAFT, held)

Author: n80-proofs2 (claude/n80-proofs2), 2026-12-21. **Status: draft, held (private); see
coordinator.** One writer row depends on a bound in the area of a private lead, and five more rows
are open or under review (§3, §4). It is written under the 2026-12-21 rulings (n80-proofs2 questions) and the
review-62 correction. It is not for approval yet.

Archive: the pinned C3 `libnet80211.a` (sha256 `ce1d11b7…1290`), member `ieee80211_sta.o`.
Offsets are from the named function.

| Site | Instruction | Observed | Claim (when the open rows close) |
|---|---|---|---|
| `sta_rx_eapol` 0x1e2 | `bnez a5,.L55` (a5 = bit (`g_ic`+509 − 4) of −578, after the 0x1d4 range test; byte re-read at 0x1c8) | taken only | fall-through infeasible |
| `sta_rx_eapol` 0x1e8 | `bne a5,s2,.L91` | not reached | reached only after 0x1e2 falls through |

## 1. The window

- 0xf8 `lbu a5,509(s4)` (s4 = `g_ic`). The same test runs at 0x102..0x116: the path to 0x1c8 is
  0x108 or 0x116 taken (`.L51`), i.e. the byte is outside the set the fall-through needs.
- `.L51` (0x16e): `lbu 36(s2)`, `li s2,2`, `bne` → `.L54` (0x1b0). The other arm (0x178..0x1ae)
  ends at `j .L91` and never reaches 0x1c8.
- `.L54`: `wifi_log` with a2 = 5 (VERBOSE) at 0x1c0, then 0x1c8 re-reads `g_ic`+509 (s3 = `g_ic`).

So 0x1e2 falls through only if byte `g_ic`+509 changes between 0xf8 and 0x1c8 (window W_E). The only
call in W_E is the VERBOSE `wifi_log`, which never reaches the log slots under the default
`CONFIG_LOG_MAXIMUM_LEVEL` (`g_log_level` ≤ 3; M§4 in PROOF-wcp-menuconfig97.md). So no
application code runs inside W_E. No [P-abort] point either.

## 2. sta_rx_eapol runs only on ppTask

Every reference to `sta_rx_eapol` in the 17 archives (`cg.py refs`):

- `sta_input` +0x124, `R_RISCV_CALL`;
- `net80211_funcs_init` +0x15e/+0x162, which stores it in `net80211_funcs`+104.

No function reads the `net80211_funcs`+104 slot:

- **Flash.** The two flash functions that load +104 do so from other bases:
  `wifi_set_config_process` from `g_ic`+436 (`wpa_funcs`), and `wifi_softap_set_config`.
- **ROM (rev0, rev3, rev101).** `romslotscan.py` lists every slot read through the
  `net80211_funcs` cell ([rom-n80slots.txt](rom-n80slots.txt)) and finds none at +104. Its
  control: `sta_input`, `ieee80211_decap` and `ieee80211_ampdu_reorder` read slot +112 through
  the cell. The scan is a cross-check, not a census.

So `sta_rx_eapol` runs only inside flash `sta_input`. That is the receive dispatch, which runs on
ppTask (PROOF-started §C, the receive-dispatch row).

## 3. Every writer of g_ic+509 and how it is settled

From the `globflow.py` census (`g_ic:509-509`, libnet80211 + ROM ld names; anchor-aware) and the
roots from `cg.py ctx`:

| Writer | Address written | Settled by |
|---|---|---|
| `ieee80211_parse_rsn` (13 stores), `ieee80211_parse_wpa`, `ieee80211_parse_wapi`, `scan_profile_check` 0x758, `scan_reset_cipher_and_akm` 0x10, `update_ic_params_using_bss.part.0` 0x8, `cnx_do_handoff` 0x1f8 | +509 (byte, or the halfword 508..509) | Each is a writer that runs only on ppTask. Its roots are IPC handlers, ieee80211 timers, receive-dispatch slots, and `cnx_start_handoff_cb` (a scan-done callback, on ppTask per PROOF-started §C). Nothing else about these functions is used |
| `ampdu_alloc_rx_ba_index`, `cnx_node_alloc`, `cnx_node_remove`, `hostap_recv_mgmt`, `ieee80211_ccmp_decrypt`, `ieee80211_set_appie`, `wifi_station_set_config_local_2.constprop.0` 0x456 (indexed) | index-dependent | Each runs only on ppTask (same root classes; for `ampdu_alloc_rx_ba_index`, a registered receive-action handler on the receive path). No index bound is used |
| BULK `scan_profile_check` 0x640, `wifi_connect_process` 0x2b6, `wifi_init_process` 0x4c | | ppTask |
| `ieee80211_mt_key_set_mask` 0x1a, `ieee80211_mt_key_clear_mask` 0x1e (libespnow, application task) | per-interface field from +456 | Not +509 for any interface index `esp_now_add_peer` accepts. Other indices reach these writers only inside the named window **W-ESPNOW** below |
| `esp_wifi_set_ap_key_internal` 0x66 | `g_ic` + 320 + 4·s0 | Runs only on ppTask ([CONTEXT-census.md](CONTEXT-census.md) §1, subject to its slot scans and, after the §4 mesh-slot census, one residual: the libpp wdev/pp-timer callbacks reaching `pm_mesh_set_next_tbtt`). No index bound is used |
| `ieee80211_set_tim` 0x4a/0x66 | `g_ic` + 431 + (aid >> 3) | **Held (private).** It is reachable through `ieee80211_pwrsave` from management/data output paths whose task context is not settled here. Its offset depends on a per-station heap field whose bound is in the area of a private lead |

**W-ESPNOW (named UB window; 2026-12-21 rulings: n80-proofs2 questions).** "Executions after the
first retail write caused by passing `esp_now_mod_peer` an interface index that `esp_now_add_peer`
would reject." That write is retail memory corruption; see coordinator. Before it, no writer in
this row has run with such an index.

**Concurrency, after review 62.** The ppTask-only rows above cannot overlap W_E: W_E runs on
ppTask, and two ppTask instances never run handlers concurrently (Corollary P1 in M, re-justified
from `pp_create_task` and `pp_task_hdl` alone). This holds even when aborted waits let a deinit
and re-init complete while a surviving ppTask still drains receive messages. In that case the new
ppTask, and with it the re-init's `wifi_init_process` memset of `g_ic`, exists only after the
survivor has been deleted. No writer of +509 runs in the init or deinit caller task (the census
lists none in those functions).

## 4. Escapes

These are the same 81 rows as for `g_ic`+116 ([ESCAPES-gic.md](ESCAPES-gic.md)), and every settled
class carries over to +509: T writes +588..+607/+700..+719, M writes +520..+531, and the other
classes do not write through the address. The same 2 rows stay open.

## 5. What would close it

- A ruling or proof for `ieee80211_set_tim`'s off-ppTask callers and its offset bound. This is held
  (private), because the bound is in a private lead's area.
- Review of [CONTEXT-census.md](CONTEXT-census.md) §1 (hostapd context).
- The two open escape rows.

With these closed, 0x1e2 fall-through is infeasible, and 0x1e8 is unreachable with it.

## Reproduce

```sh
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sta_rx_eapol $A
python3 -B cg.py lst refs sta_rx_eapol
python3 -B cg.py lst ctx ieee80211_parse_rsn ieee80211_parse_wpa ieee80211_parse_wapi scan_profile_check \
  scan_reset_cipher_and_akm update_ic_params_using_bss.part.0 cnx_do_handoff ampdu_alloc_rx_ba_index \
  cnx_node_alloc cnx_node_remove hostap_recv_mgmt ieee80211_ccmp_decrypt ieee80211_set_appie \
  wifi_station_set_config_local_2.constprop.0 ieee80211_set_tim
```
