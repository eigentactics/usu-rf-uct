<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Task-context census: hostapd → esp_wifi_set_ap_key_internal, and transmit → ieee80211_crypto_encap

Author: n80-proofs2, 2026-12-21. This census answers the two context questions behind the open rows
of [ESCAPES-gic.md](ESCAPES-gic.md) and the `esp_wifi_set_ap_key_internal` writer row of
[PROOF-sta_rx_eapol.md](PROOF-sta_rx_eapol.md). For review.

**Inputs.**

- `cg.py` (direct calls + address-takers) over the 17 pinned archives plus ESP-IDF v6.1.1's
  `libwpa_supplicant.a`, `libesp_wifi.a`, `liblwip.a`, `libesp_netif.a`, `libesp_event.a`,
  `libesp_timer.a` and `libfreertos.a`. These come from the repository's C3 diagnostic build (`tools/check-wifi-workloads.sh`), whose
  SoftAP, WPA3-SAE, SoftAP-SAE and enterprise options match the defaults.
- The ESP-IDF source for the call sites cited.
- Register-tracked slot scans, named below. They are cross-checks, not censuses.

## 1. ESP-IDF hostapd → esp_wifi_set_ap_key_internal

The rows in question are the `_free` at +0x64 and the store at +0x66. Both lie on the path where
the algorithm argument is 0 (`bnez s1` at +0x36).

**Direct-call ancestors** (`cg.py idf anc esp_wifi_set_ap_key_internal`): 26 functions, all in
`wpa_auth.c`, `ieee802_1x.c` and `esp_hostap.c`. Their roots and how each is invoked:

| Root | Invoked by | Task |
|---|---|---|
| `wpa_ap_rx_eapol` | `wpa_funcs`+48, filled by `esp_supplicant_init`. Its only reader is `hostap_input` (register-tracked scan of `g_ic`+436 → +48). | `hostap_input` is a receive-dispatch slot: ppTask (PROOF-started §C) |
| `hostap_sta_join` | `wpa_funcs`+36. Its only reader is `cnx_node_join`, whose only root is `hostap_input`. | ppTask |
| `hostap_init` | `wpa_funcs`+28. Its only reader is `ieee80211_hostap_attach`, whose only caller is `wifi_softap_start` (`net80211_funcs`+200). That slot is read by `_do_wifi_start` and `wifi_disable_pmf_config_process` (IPC); by `wifi_softap_set_config` (`net80211_funcs`+208, read only by the IPC handler `wifi_set_config_process`); and by `ieee80211_hostapd_beacon_txcb`. | see the note below |
| `wpa_rekey_gtk`, `wpa_rekey_ptk`, `resend_eapol_handle` | eloop timeouts (`eloop_register_timeout`). eloop handlers run only inside `eloop_run`, whose only caller is `eloop_run_wrapper`, an `esp_wifi_ipc_internal` function (eloop.c:367..375, "Execute timers in pptask context") | ppTask |
| `hostap_eapol_resend_process` | `esp_wifi_ipc_internal` from `resend_eapol_handle` (wpa_auth.c:1364..1371) | ppTask |
| `wpa_group_update_sta` | callback of `wpa_auth_for_each_sta`, run synchronously in `wpa_group_setkeys`, whose roots are the rows above | as its caller |
| `ieee802_1x_receive` | no caller and no address-taker | not reachable |

**Note on `ieee80211_hostapd_beacon_txcb`.** Its callers are three:

- the transmit-done callback it is registered as (`ieee80211_hostap_attach`; `ppProcTxCallback`,
  ppTask, PROOF-started §C);
- `pm_stop` (ppTask only, the reviewed PROOF-started §C, with the out-of-domain HT20/40 timer
  path excluded);
- `esp_mesh_map_stop_beacon`, which sits in `esp_mesh_quick_funcs` slot +16.

Slot +16 is outside the slots PROOF-started §C covers. A register scan of functions that load the
mesh quick-funcs table finds `,16(` loads in seven functions: `cnx_update_bss_more`,
`hostap_recv_mgmt`, `ieee80211_auth_construct`, `ieee80211_hostap_send_beacon_process`,
`ieee80211_send_probereq`, `sta_input` and `sta_recv_mgmt`. Every root of those seven
(`cg.py ctx`) falls into one of these classes:

- IPC handlers;
- ieee80211 timers;
- receive-dispatch slots;
- hostap timers;
- transmit-done callbacks;
- channel-manager and scan callbacks;
- mesh quick-funcs slots;
- `wapi_sm_rx_pkt`;
- the STA EAPOL receive callbacks.

That leaves the residual for this row: the mesh quick-funcs slots other than §C's, which this
census does not enumerate exhaustively. Their readers found here are all in the classes above.

**ESP-IDF tasks.**

- `esp_wpa3_hostap_task`'s direct-call closure (427 functions) contains no ancestor of
  `esp_wifi_set_ap_key_internal`. Its indirect calls fall into three groups:
  - OS-adapter primitives through `wifi_funcs` or `g_osi_funcs_p` (mutex lock/unlock/delete,
    semaphore take/give/create);
  - the `ieee80211_ioctl` handler call, which runs inline only when the caller is ppTask
    (`current_task_is_wifi_task`) and otherwise posts;
  - `pmksa_cache_free_entry`'s free callback, `wpa_auth_pmksa_free_cb` →
    `wpa_auth_pmksa_clear_cb`, which only clears `sm->pmksa` (wpa_auth.c:423..436).
- `wpa2T` is the STA enterprise task, and no public ESP-IDF API is a direct-call ancestor.

**Result.** `esp_wifi_set_ap_key_internal` runs only on ppTask, subject to the slot scans above
and the mesh-slot residual. Its `_free` (+0x64) and its store (+0x66) then fall under Corollary
P1, like the other ppTask-only rows, and no index bound is needed. Proposed class: **P (context)**.

## 2. Transmit path → ieee80211_crypto_encap

- **Public transmit entry points do not encapsulate in the caller's task.** `esp_wifi_internal_tx`
  (lwIP and other application tasks) tail-calls `ieee80211_output_do`. Its direct closure is buffer
  allocation, the node search, OS-adapter lock slots, `ieee80211_post_hmac_tx` (queue on
  `.LANCHOR1`, then `pp_post(5)`) and `wifi_log`. It does not contain `ieee80211_crypto_encap`.
  No public API is a direct-call ancestor of `ieee80211_crypto_encap` (`cg.py ctx`). The
  undeclared exports `esp_test_*_create_addba` and `ieee80211_ampdu_stop` are not public API.
- **Encapsulation runs from posted work.** `ieee80211_output_process` is invoked through
  `g_net80211_tx_func`, which only `ppTask` and `pp_process_hmac_waiting_txq` read (flash and every
  ROM revision). `net80211_funcs` slots +52 (`ieee80211_encap_esfbuf`) and +68
  (`ieee80211_crypto_encap`) have no reader in flash or ROM (`romslotscan.py`;
  [rom-n80slots.txt](rom-n80slots.txt)).
- **Not closed.** `pp_process_hmac_waiting_txq` has 197 direct-call ancestors, including libpp
  lmac/wdev callbacks installed by `wdev_funcs_init`, the mesh quick-funcs slots and the transmit-done
  callbacks. Showing that none of those runs off ppTask, outside the out-of-domain HT20/40 timer path,
  is the same scale of work as PROOF-started §C/review 11. It was not completed here.

**Result.** `ieee80211_crypto_encap` 0x72 stays **open**. It is narrowed: application-task
transmit only queues work. The open part is whether every root of `pp_process_hmac_waiting_txq`
and of the action-send table runs on ppTask.

## 3. Census-grade replacement of the slot scans

Run D and this lane's libmesh run never finished. They were stuck, not slow: `join`'s
constant/address widening was not monotone, so some parameter and return sets changed on every pass.
Both runs ran past 20 and 44 passes with ESC stable. The fix and its control are in
`../pointsto/CHANGES.md` and `../pointsto/controls-conv/`. With it, and with the post-fixpoint memory
fix, run D's options (libnet80211 + libpp) settle in 15 passes and write both tables:
[pt/npD2.slots.json](pt/npD2.slots.json) and [pt/npD2.ctx.json](pt/npD2.ctx.json). The command is in
[pt/run-npD2.sh](pt/run-npD2.sh).

- **`net80211_funcs` (item 1): census grade.** The table is the heap object allocated at
  `net80211_funcs_init`+0x38. Every slot holds exactly one function and none holds X
  ([pt/net80211_funcs-slots.txt](pt/net80211_funcs-slots.txt)). The fillers that matter here:
  +52 `ieee80211_encap_esfbuf`, +68 `ieee80211_crypto_encap`, +96 `ieee80211_crypto_decap`,
  +104 `sta_rx_eapol`, +132 `hostap_input`, +200 `wifi_softap_start`, +204 `wifi_softap_stop`,
  +208 `wifi_softap_set_config`. This confirms the slot contents the cross-check scans assumed.
  Who reads each slot is still the scans' finding; the slot table lists contents, not readers.
- **`esp_mesh_quick_funcs` (item 2): pending.** The table is filled in libmesh, so only the
  libnet80211 + libpp + libmesh run can enumerate it. That run (fixed tool, CPython) was still
  running at this commit.
- **Contexts (item 3): the context table cannot settle these rows.** Every function that matters
  here comes out `ext` (callable from any task): `hostap_input`, `cnx_node_join`,
  `ieee80211_hostap_attach`, `wifi_softap_start`, `ieee80211_hostapd_beacon_txcb`,
  `sta_rx_eapol`, `sta_input`, `wifi_connect_process` and `esp_wifi_set_ap_key_internal`. Only 3
  functions are `task:ppTask`-only.
  - The cause is the entry list. `entries.py` makes a function an external entry when its name
    appears anywhere in the ESP-IDF tree, including other chips' ROM linker scripts. For example,
    `sta_input` and `sta_rx_eapol` appear in esp32c2/esp32s31 ROM scripts.
  - `ext` then flows down every call edge from those entries. ppTask dispatch (ROM `ppTask` →
    `g_config_func`, receive slots) never gets the chance to make these functions ppTask-only.
  - Settling §1 by context table needs a narrower, C3-specific entry list. The 2026-12-22 ruling
    allows one; see the next item.
- **Contexts with the C3 entry list (item 3, run npN).** `entries.py --target esp32c3` (ruling
  2026-12-22; `../pointsto/CHANGES.md`, controls in `../pointsto/controls-entries/`) cuts the
  libnet80211 + libpp entry list from 892 to 492 names ([pt/entries-c3-np.txt](pt/entries-c3-np.txt)).
  `sta_rx_eapol` and `sta_input` are no longer entries. `esp_wifi_set_ap_key_internal` stays one,
  because ESP-IDF's hostapd calls it. Run npN is run npD2 with only the entry list changed
  ([pt/run-nar.sh](pt/run-nar.sh)). It settles in 15 passes and writes
  [pt/npN.ctx.json](pt/npN.ctx.json) and [pt/npN.slots.json](pt/npN.slots.json).
  - Counts, npD2 → npN: functions with `ext` 1,901 → 1,754; ppTask-only 3 → 26; leaky address-taken
    functions 478 → 396 of 553.
  - **The rows still don't settle.** Every function §1 relies on is still `ext`:
    `hostap_input`, `cnx_node_join`, `ieee80211_hostap_attach`, `wifi_softap_start`,
    `wifi_softap_set_config`, `ieee80211_hostapd_beacon_txcb`, `pm_stop`, `sta_rx_eapol`,
    `sta_input`, `wifi_connect_process` and the IPC handlers. `ieee80211_crypto_encap`,
    `ieee80211_output_process` and `pp_process_hmac_waiting_txq` are {esp_timer, ext, ppTask}.
  - **The cause is no longer the entry list.** It is how function atoms become leaky (`FESC`, the
    run's `out` listing). There are 264 such atoms, and four groups account for most of them:
    1. **Dispatcher arguments: 140 functions.** `ieee80211_ioctl_process` +0xa6 calls `msg->fn(msg)`.
       ESP-IDF code posts its own handlers through `esp_wifi_ipc_internal` (eloop, wpa_auth, the
       roaming and NAN apps), so the target set holds X. The call is then unresolved, and the shared
       IPC message object escapes with every handler stored in it: 100 functions, among them
       `wifi_connect_process` and the softap and config handlers. `ieee80211_timer_do_process` +0x90
       (26) and `pp_timer_do_process` +0xa4 (14) do the same.
    2. **The `net80211_funcs` pointer is ROM data, and its value before `net80211_funcs_init` is not
       modelled.** A load returns the heap table plus X. The eight stores in
       `net80211_softap_funcs_init` therefore also go through X (`store-through-untracked`), which
       makes `hostap_input`, `wifi_softap_start`, `wifi_softap_stop` and `wifi_softap_set_config`
       leaky. The table contents are unchanged: they are the census-grade ones above.
    3. **Registration tables in escaped objects: 45 functions.** `ppRegisterTxCallback` +0x36 (12,
       including `ieee80211_hostapd_beacon_txcb`), `pm_beacon_offset_funcs_init` (17), and
       `ieee80211_recv_action_register` / `ieee80211_send_action_register` (16).
    4. **The rest:** 21 `indirect-ext-content`, 20 `stack-escape` and a few single sites.
  - Settling §1's readers by context table needs precision work in the points-to tool, not a
    further entry-list change:
    - (1) an outside callee reached through a ppTask dispatcher gets the argument, but nothing in
      ESP-IDF's handlers reads `msg->fn`; this needs an ext-table model of the posted handlers;
    - (2) needs the initial value of ROM-bss data words (NULL until `net80211_funcs_init`);
    - (3) needs the reason the registered tables count as escaped.
    These are design choices for the tool's owners (a ruling). Until then §1 stays at cross-check
    grade for its readers.
- **The `wpa_funcs` pointer, `g_ic`+436.** [ff-gic436.txt](ff-gic436.txt) gives the anchor-aware
  census of its loads and stores: 2 writers, 73 field loads in 30 functions, and 48 indexed `g_ic`
  loads in 25 functions.

## Reproduce

```sh
# listings: objdump -dr / readelf -rW of the 17 pinned archives plus the ESP-IDF libraries above
python3 -B cg.py idf anc esp_wifi_set_ap_key_internal
python3 -B cg.py idf ctx wpa_remove_ptk sm_WPA_PTK_PTKINITDONE_Enter wpa_group_config_group_keys \
  cnx_node_join ieee80211_hostap_attach ieee80211_hostapd_beacon_txcb cnx_update_bss_more \
  hostap_recv_mgmt ieee80211_auth_construct ieee80211_hostap_send_beacon_process ieee80211_send_probereq
python3 -B cg.py idf ctx ieee80211_crypto_encap pp_process_hmac_waiting_txq
python3 -B cg.py idf desc ieee80211_output_do
python3 -B romslotscan.py rom_rev0.s rom_rev3.s rom_rev101.s
```
