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

## 3. Census-grade replacement of the slot scans (in progress)

The coordinator ruled that, for proof use, the register-tracked slot scans in §1 and §2 must be
replaced by pt-channels' slot and context tables (`ptsto.py --channels --slots-out
--contexts-out`). Status at this commit:

- **The `wpa_funcs` pointer, `g_ic`+436.** [ff-gic436.txt](ff-gic436.txt) gives an anchor-aware,
  CFG-based census of every store and load of the word (`fieldflow.py --loads --follow`, the
  reviewed lemma-Q tool):
  - 2 writers, `esp_wifi_register_wpa_cb_internal` and `esp_wifi_unregister_wpa_cb_internal`;
  - 73 field loads in 30 functions;
  - 48 indexed `g_ic` loads in 25 functions that may overlap the word.

  The table it points to is ESP-IDF's, outside every analysed set. So the slot table cannot name
  its readers; the census of loads of the pointer stands in for that. Each reader's task context
  comes from the context table.
- **`net80211_funcs` and `esp_mesh_quick_funcs` fillers.** pt-channels' run D (libnet80211 +
  libpp) and this lane's run (libnet80211 + libpp + libmesh) are both still running; neither
  table had been written at this commit. Run D can only show the `net80211_funcs` table: the mesh
  quick-funcs table is filled in libmesh. The libmesh run is needed for that table.
  - This lane's run: [ptsto-npm.sh](ptsto-npm.sh), with the entry list
    [entries-npm.txt](entries-npm.txt). It uses pt-channels' run-D options and ptsto.py/channels.py
    at claude/pt-channels af299e1b.
- **Until then, §1 stays at cross-check grade.**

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
