<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Task-context census: hostapd → esp_wifi_set_ap_key_internal, and transmit → ieee80211_crypto_encap

Author: n80-proofs2, 2026-12-21. This census answers the two context questions behind the open rows
of [ESCAPES-gic.md](ESCAPES-gic.md) and the `esp_wifi_set_ap_key_internal` writer row of a
further, untracked draft. For review.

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

**Re-check (2026-12-22, with §4).** §4 enumerates the mesh quick-funcs table at census grade.

- Slot +16 holds only `esp_mesh_map_stop_beacon`. Its only reader is
  `ieee80211_hostap_send_beacon_process` +0x78.
- That reader has two callers, both direct:
  - `ieee80211_send_beacon`, an ieee80211 timer handler (`g_timer_info`, dispatched by
    `ieee80211_timer_do_process`, which is ppTask-only in run npN);
  - `esp_mesh_pm_tbtt_timeout_process`, the only content of slot +120.
- Slot +120's only reader is `pm_mesh_set_next_tbtt` +0x34. Its callers are `pm_tbtt_process` and
  the wdev table (`wdev_funcs_init` heap table, +624), i.e. the libpp wdev/pm callbacks (`pm_on_tbtt`,
  `pm_on_tsf_timer`, `pp_timer_tbtt`, `pp_timer_beacon_monitor_tbtt`, `ppTask`).

So the mesh-slot residual is now one question: do the wdev-table and pp-timer callbacks that reach
`pm_tbtt_process` / `pm_mesh_set_next_tbtt` run only on ppTask? This is the same class of
question as §2's open part, the libpp wdev callbacks behind `pp_process_hmac_waiting_txq`. Run
npN gives these two functions {ext, ppTask}, with no esp_timer and no isr. The `ext` comes from
the leaky-function escapes in §3, not from a resolved non-ppTask caller.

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
and the mesh-slot residual. After the re-check above, that residual is the libpp wdev/pp-timer
callbacks that reach `pm_mesh_set_next_tbtt`. Its `_free` (+0x64) and its store (+0x66) then fall under Corollary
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
- **`esp_mesh_quick_funcs` (item 2): done, see §4.**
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

## 4. `esp_mesh_quick_funcs`: every slot, its contents and its readers

`esp_mesh_quick_funcs` is a 176-byte `.bss` struct of libnet80211 `ieee80211_mesh_quick.o`.
Inside that member it is reached through `.LANCHOR0`. libmesh's `esp_mesh_quick_funcs_init` fills
it, and `esp_mesh_quick_funcs_deinit` clears it with `memset`.

**Table: [mq-slots.txt](mq-slots.txt)** (`mqslots.py` over an anchor-aware `fieldflow.py --loads
--follow` of the whole struct, over the 17 pinned archives).

- **Writers.** There are 43 field stores, all in `esp_mesh_quick_funcs_init`, one per slot. Each
  stores one function address. Slot +160 is never stored, so it stays zero. The only other write is
  the deinit `memset`.
- **Readers.** There are 65 field loads; each slot's readers are listed in the table. Slot +16
  (`esp_mesh_map_stop_beacon`) has one reader, `ieee80211_hostap_send_beacon_process` +0x78. Slot
  +120 (`esp_mesh_pm_tbtt_timeout_process`) has one reader, `pm_mesh_set_next_tbtt` +0x34.
- **The table's address escapes once.** `net80211_data_ptr_init` stores it in the ROM data cell
  `g_esp_mesh_quick_funcs_ptr`.
  - No flash code loads that cell (`fieldflow.py --pointer` run; [ff-meshq16.txt](ff-meshq16.txt)).
  - In ROM, the cell is loaded three times per revision (rev0, rev3, rev101): `pm_on_beacon_rx`
    reads +148, and `sta_input` reads +40 and +28 ([rom-mqslots.txt](rom-mqslots.txt),
    `romslotscan.py --cell -1808`). None of these is +16 or +120. The ROM scan is linear, so this
    part is cross-check grade.
- **Three fieldflow rows in `ieee80211_parse_beacon` are artefacts.** The rows are DERIVED 0x148 and
  0x546, and ESCAPE_RET 0x80. fieldflow takes every local label as a target of the function's
  switch `jr`. With the real targets (the relocations of `.rela.rodata.ieee80211_parse_beacon`, 11
  labels), the register that holds the table is only a load base (+8, +76, +80..+104). It never
  reaches the arithmetic or the return ([jtcheck.py](jtcheck.py), output in ff-meshq16.txt).
  - Control: `--all-labels` reproduces the three rows.
  - Positive control: starting from the flag-word definition finds the return read.
- **Points-to comparison.** pt run npm3 is the fixed tool, libnet80211 + libpp + libmesh, with the
  loose entry list ([pt/npm3.slots.json](pt/npm3.slots.json)). It lists 29 of the 43 slots of this
  object, and each of the 29 matches the census exactly (one function each). Four of them (+52,
  +56, +84, +172) are also flagged as possibly holding X.
  - The other 14 slots are missing from npm3's table.
  - 41 mesh functions also appear in unrelated objects through untracked stores (for example
    `beacon_timer`+156). This is libmesh imprecision in the tool.
  - So the census above, not npm3, is the slot table of record. A narrowed npm run was stopped: it
    would not settle contexts (§3), and the census does not depend on it.

## 5. Context table with the leaky-escape rulings, step by step

These runs implement the rulings "n80-proofs2 contexts" and "contexts 2" (COORDINATOR-NOTES). The
tool changes are in `../pointsto/CHANGES.md`; the runs, inputs and tables are in [pt/](pt/).

- **Step 0 (npS0): libmesh inside the model.** libnet80211 + libpp + libmesh, with the C3 entry
  list `entries-c3-npm2.txt` (500 entries).
  - ROM-script names count only for ROM-overridden bodies.
  - The 18 coex-GPIO-debug mentions are excluded, and ppTask stays excluded.
  - libmesh's tasks become roots: mesh_nwk_task_main and four others. `ieee80211_hostapd_beacon_txcb`,
    `pm_stop` and `ieee80211_hostap_send_beacon_process` are no longer entries; they are now `ext`
    only through leaky chains.
- **Step 1 (npS1m): `--dispatch pt/dispatch-c3.json` and `--ctx-guard ieee80211_ioctl+0x1d4=task:ppTask`.**
  - The IPC census site applies: the 106 handlers from [ipc-census.txt](ipc-census.txt), and X is
    replaced by the census.
  - `ieee80211_ioctl_process` drops from {ext, three mesh tasks, ppTask} to **{ppTask}**.
  - Every IPC handler and every function they reach gains `task:ppTask`, including
    `wifi_connect_process`, `wifi_set_config_process`, `_do_wifi_start`, `wifi_softap_start`,
    `hostap_input`, `sta_input` and `sta_rx_eapol`. Before, they had no context or only `ext`.
  - They keep `ext`, because they are still leaky.
  - The two timer-table sites are void: smeared stores put non-function atoms (`g_ic`, `eb_space`)
    into the tables. The pp_timer direct-index site was not reached.
  - Counts, step 0 → step 1: functions with `ext` 2,104 → 2,103; single-task-only 179 → 180;
    leaky 438 of 621 in both. Per-function table: [pt/delta-s0-s1.txt](pt/delta-s0-s1.txt); run
    lines: [pt/s01-report.txt](pt/s01-report.txt).
- **Step 2 (npS2m): `--rom-elf` rev3, `--rom-bound` (the 143 names the retail link binds to ROM,
  regenerated from the C3 diagnostic ELF) and `--rom-init` (A-ROMBSS).** Run lines:
  [pt/s2-report.txt](pt/s2-report.txt); deltas: [pt/delta-s1-s2.txt](pt/delta-s1-s2.txt). It
  took 3 h 10 min and 74 GB.
  - It fixes what it was meant to fix. The `net80211_softap_funcs_init` stores no longer go through
    X, so `hostap_input`'s leak now comes from elsewhere (an unresolved call in ROM
    `ic_ebuf_recycle_rx`).
  - **Overall it is a regression for contexts.** ppTask-only functions fall from 50 to **0**, leaky
    functions rise from 438 to 531, and `ext` rises from 2,103 to 2,173.
    - With ROM bodies analysed in place of the 143 ROM-bound flash copies, `ppTask` itself
      (ROM-bound) comes out leaky. So does every function it reaches: `ieee80211_ioctl_process`,
      `pm_tbtt_process`, `pm_mesh_set_next_tbtt`.
    - A new group of 193 functions leaks first at ROM `ppRecycleRxPkt` (`field-of-escaped`). They are
      exactly the functions `wdev_funcs_init` stores into the pp_wdev_funcs table, and `ppTask` is one of
      them (`FESC ppTask field-of-escaped` at ROM `ppRecycleRxPkt`, out.npS2m). (Corrected 2026-12-22,
      ctx-fix, from pt-rompp: this section said ppTask's leakiness was not an FESC atom; it is.)
    - pt-rompp traced the regression to a `--rom-elf` modelling gap (ROM lui bases lost at branch
      targets and calls), fixed by its opt-in `--rom-lui-flow` (claude/pt-rompp, under review 90). No
      ROM-mode context run here uses it until that review approves it.
  - Step 2 is therefore not stacked under step 3. Step 3 is run on step 1's configuration (step 3b
    below); the `--rom-elf` interaction is open, for the pt-ppbases/eb owners.
  - This run used the old OS-adapter table, as did steps 0 and 1.

- **Step 3b (npS3b): step 1 plus the registration tables ([pt/dispatch-c3-s3.json](pt/dispatch-c3-s3.json),
  writer censuses in [pt/regcensus-s3.txt](pt/regcensus-s3.txt)), `--osi-tail` and the fixed OS-adapter table
  (pt-stack 195fa0f7).** 1 h 35 min, 29 GB. Lines: [pt/s3b-report.txt](pt/s3b-report.txt); deltas:
  [pt/delta-s1-s3b.txt](pt/delta-s1-s3b.txt).
  - **Applied:**
    - the IPC messages (106 registered handlers);
    - `g_timer_info` (26) and `mesh_timer_info` (7);
    - the pTxRx callbacks: 14 registered, plus outside handlers, because ESP-IDF registers its own
      receive callbacks.
  - **Voided by the in-run checks:**
    - the beacon-offset table: the census range stopped at +60, but the table is 68 bytes, and
      `pm_beacon_offset_get_params` sits in the slot at +64 that it missed;
    - the action-handler arrays: their initial entries `recv_inval`/`send_inval` are relocations in
      several anchors, and a registration entry names one table;
    - `g_pp_timer_info`: an exact-offset non-function atom.
    These three are fixable input gaps, not contradictions in the code.
  - **Counts, step 1 → 3b:** functions with `ext` 2,103 → 2,077; single-task-only 180 → 203; leaky
    438 → 431 of 621. ppTask-only stays 50.
  - **Every §1 target keeps `ext`** (CTXWHY in s3b-report). The origins fall into three groups:
    - **Entries by ruling (c).** `ampdu_dispatch` (→ `sta_input`, `sta_rx_eapol`, `pm_stop`) and
      `pm_on_tbtt` (→ `pm_tbtt_process`, `pm_mesh_set_next_tbtt`) are ROM-overridden bodies with a
      `table_init`. They are therefore external entries, callable from an unknown ROM context. So are
      `ieee80211_crypto_encap` and `pp_process_hmac_waiting_txq`.
    - **Leaky handlers.** The IPC handlers still leak through non-writer stores of the message
      contents: `ieee80211_ioctl`+0xb8 and libmesh `mesh_stop_recv`+0x156. These copy the message
      words, handler included, into escaped storage. `sta_rx_cb` leaks through the pTxRx dispatchers'
      outside call (a5 holds the target).
    - **The `net80211_funcs` initial value** (`hostap_input`, `wifi_softap_start`) and the ROM
      `ppRecycleRxPkt` callback store (`ieee80211_hostapd_beacon_txcb`).

- **Step 3c (npS3c, ctx-fix): step 3b with the three voided registration inputs fixed and the
  `closed_words` rule on the IPC words.** Inputs: [pt/dispatch-c3-s3c.json](pt/dispatch-c3-s3c.json)
  (changes listed in `../pointsto/CHANGES.md`, "ctx-fix"); command [pt/run-s3c.sh](pt/run-s3c.sh);
  1 h 34 min, 28.6 GB, 16 passes. Lines: [pt/s3c-report.txt](pt/s3c-report.txt); deltas:
  [pt/delta-s3b-s3c.txt](pt/delta-s3b-s3c.txt) (§1 names) and
  [pt/changed-s3b-s3c.txt](pt/changed-s3b-s3c.txt) (every changed function); `pt/ctxdelta.py` makes both.
  - **Inputs.**
    - Beacon-offset table: the census now covers all 68 bytes ([pt/regcensus-pbo68.txt](pt/regcensus-pbo68.txt));
      the two slot-64 writers are added. Dispatchers and load-only rows are unchanged.
    - Action arrays: one registration per direction, each naming its five tables (`"table"` may now be a
      list), so the initial `recv_inval`/`send_inval` entries are registered.
    - `g_pp_timer_info`: `"closed"`. Its address is formed only in `pp_timer_do_process` (4 relocations
      of the member's anchor, all there; no other relocation in the 17 archives, no ESP-IDF source, no C3
      ROM script names it), where it is only a load base. The run reports the model's aliasing stores into
      it instead of voiding: five store sites in `pm_beacon_offset_get_average` and
      `pm_beacon_offset_get_expect` (`REGALIAS`), each storing the escape set. Neither function names the table;
      they store through pointers the model has lost. The step-3b entry `pp_timer_do_process+0x90` was
      the OS-adapter free call, not a table call, and is dropped.
    - IPC messages: `"closed_words"` ([RULE-closed-words.md](RULE-closed-words.md), for independent review).
  - **Every dispatcher site applies** (25 of 25; in step 3b 18 of 26 were void and one was not reached).
  - **Counts, step 3b → 3c:** functions with `ext` 2,077 → 2,049; single-task-only 203 → 231;
    **ppTask-only 50 → 78**; leaky 431 → 399 of 621. No function gains `ext`; 28 lose it. The 28 are
    the 14 `g_pp_timer_info` handlers (`pp_timer_*`) and 14 pm functions they call; all become
    ppTask-only.
  - **The closure leak of the IPC handlers is gone, but they still leak elsewhere.** In step 3b, 101
    functions first leaked at `mesh_stop_recv`+0x156 (closure of the escaped message type); in step 3c,
    one does. The handlers now leak first at:
    - `mesh_add_option`+0x116, `copy-to-untracked` (100 functions, `wifi_connect_process` among them). This is
      a memcpy to untracked memory whose source pointer is assembled from bytes of a mesh option entry. The
      model's source set holds objects whose words hold the handlers, so the copied content carries them.
      That is a copy of message content into storage outside the registered words, which the rule
      deliberately does not cover (control `dcwcopy.S`).
    - `ieee80211_public_action_send_mesh_awake`+0xb6, `indirect-ext-content` (`wifi_set_config_process`).
    - `wifi_softap_set_config`, `wifi_softap_start`, `hostap_input`: `net80211_softap_funcs_init`
      (the `net80211_funcs` initial value, step 2's question), unchanged.
  - **No §1 function loses its `ext` context** (CTXWHY rows in s3c-report). The origins:
    - entries by ruling (c), unchanged: `sta_input`, `sta_rx_eapol`, `pm_stop` (via `ampdu_dispatch`),
      `pm_tbtt_process`, `pm_mesh_set_next_tbtt` (via `pm_on_tbtt`), `ieee80211_crypto_encap`,
      `pp_process_hmac_waiting_txq`, `esp_wifi_set_ap_key_internal`;
    - leaky: `hostap_input`, `wifi_softap_start`, `wifi_softap_set_config` (`net80211_funcs` initial value);
      `ieee80211_hostapd_beacon_txcb` (ROM `ppRecycleRxPkt` callback store); `wifi_connect_process`,
      `wifi_set_config_process`, `_do_wifi_start` (the two leaks above); `ieee80211_send_beacon` and
      `ieee80211_hostap_send_beacon_process` (`extern-content:misc_nvs_deinit` at `wifi_deinit_in_caller_task`);
      `esp_mesh_pm_tbtt_timeout_process` (`indirect-ext-content` at `wifi_softap_stop`+0x1be).
  - So §1 stays at cross-check grade. The next precision items are the `mesh_add_option` copy source (the
    24-byte allocation type `ipc` merges every 24-byte slot-372 allocation; splitting it by allocation site
    would separate mesh options from IPC messages) and the two `indirect-ext-content` sites.
- **Step 3d (npS3d, ctx-fix): step 3c plus `--rom-elf` rev3, `--rom-bound`, `--rom-init` and
  `--rom-lui-flow`** (review 90 approved; the tool is the claude/pt-rompp merge, before review 99's fail-closed
  change). Command [pt/run-s3d.sh](pt/run-s3d.sh). 3 h 23 min, 29.2 GB, 24 passes. Lines:
  [pt/s3d-report.txt](pt/s3d-report.txt); deltas: [pt/delta-s3c-s3d.txt](pt/delta-s3c-s3d.txt) and
  [pt/changed-s3c-s3d.txt](pt/changed-s3c-s3d.txt).
  - **The step-2 regression is gone.** `ppTask` is `task:ppTask` only and has no FESC row; the 193
    `wdev_funcs_init` atoms no longer leak at ROM `ppRecycleRxPkt`.
  - **Counts.** Analysed functions 2,700 → 2,727 (ROM bodies). ppTask-only 78 → **79**: `ap_rx_cb` and
    `sta_rx_cb` gain it; `pm_on_tsf_timer` loses it, because it has no context in ROM mode (as pt-rompp found,
    accepted per the 2026-12-22 ruling). Leaky functions: 396 of 622. Slot table: 436 slots hold functions, and
    1 may also hold X (step 3c: 72).
  - Of the 2,700 functions in both runs, 12 lose `ext` (among them `ap_rx_cb`, `sta_rx_cb` and the hal BA-session
    helpers). 25 gain it: libmesh timer handlers and their callees (`mesh_timer_*`, `*_timeout_process`), plus
    `wifi_ant_update_empty_func`. That cause has not been traced here.
  - Dispatchers: 23 apply. `ppProcTxCallback+0x5e` and `ppProcessRxPktHdr+0x1c` are not reached, because the
    retail link binds both to ROM, so the flash call sites are not analysed. REGALIAS: the same five pinned sites.
  - **No §1 function loses `ext`** (CTXWHY rows in s3d-report). Changes in origin:
    - `hostap_input` and `cnx_node_join` are now `ext` only through the ruling-(c) entry `ampdu_dispatch`. The
      `net80211_funcs` initial-value leak is gone (`--rom-init`).
    - `wifi_softap_start`, `ieee80211_hostap_attach` and `_do_wifi_start` are leaky via `wifi_set_country`'s chain.
    - `pm_stop` is now leaky via a `wifi_softap_stop` chain instead of an entry.
    - `ieee80211_hostapd_beacon_txcb` now leaks first at `pp_coex_tx_request+0x46` (`osi-content:_coex_wifi_request`).
    - The IPC handlers now leak first at `mac_rxbuf_init+0x56` (`store-through-untracked`, 100 functions,
      `wifi_connect_process` among them).
    - The rest are as in step 3c.
  - So §1 stays at cross-check grade in ROM mode as well. The remaining `ext` for §1 comes from:
    - ruling-(c) entries: `ampdu_dispatch`, `pm_on_tbtt`, `ieee80211_crypto_encap`, `pp_process_hmac_waiting_txq`,
      `esp_wifi_set_ap_key_internal`;
    - the IPC handler leak, now at `mac_rxbuf_init`;
    - the `indirect-ext-content` / `extern-content` sites of step 3c.

**§1 redo (from step 3b).** §1 cannot be settled by the context table yet. Its claim is that
`esp_wifi_set_ap_key_internal`'s callers run only on ppTask. In every configuration so far, the
chain's functions carry `ext` as well as `task:ppTask`. The `ext` comes from two sources that a
further entry or escape refinement inside this model cannot remove:
- ROM-overridden bodies count as entries under ruling (c). Their ROM callers' contexts are unknown
  unless the ROM callers are analysed, i.e. `--rom-elf`. That is step 2, whose ROM-ppTask
  leakiness is with another agent.
- Message contents copied into escaped storage.

§1 therefore stays at cross-check grade: the reviewed slot readers plus §4's census. The residual
recorded in the §1 re-check stands. Nothing in steps 0-3b contradicts the ppTask-only reading, but
no table shows it either. In every run `ieee80211_ioctl_process` is ppTask-only from step 1 on, and
the ppTask chains for the §1 functions are present (CTXWHY `task:ppTask` rows).

- **What still leaked after step 1.** Of 318 FESC atoms, the largest groups by first site are:
  - stores of IPC handlers into the escaped message objects (`field-of-escaped`; 101 first seen at
    `mesh_stop_recv`);
  - `indirect-ext-content` at a few unresolved sites (`clear_mac_queue` 43,
    `ieee80211_ampdu_stop_age_timer` 26, `cnx_owe_resync_data` 16, `pp_timer_resample` 14);
  - the registration tables (`pm_beacon_offset_funcs*` 27, `ppRegisterTxCallback` 12,
    recv/send action 16);
  - `net80211_softap_funcs_init` 8, which is step 2.
  The first group is the IPC posters' own stores. Registering them as census writers (the
  registration-table mechanism, step 3) removes it; so does the timer tables' census with their
  writers.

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
python3 -B romslotscan.py --cell -1808 rom_rev0.s rom_rev3.s rom_rev101.s
# §4 (meshq.dis = objdump -dr --no-show-raw-insn of libnet80211 ieee80211_mesh_quick.o)
python3 -B fieldflow.py --loads --follow meshq.dis=esp_mesh_quick_funcs,.LANCHOR0,.bss.esp_mesh_quick_funcs \
  all.dis=esp_mesh_quick_funcs,.bss.esp_mesh_quick_funcs 0 176 --json ffmqall.json
python3 -B mqslots.py ffmqall.json mesh_quick.o            # libmesh member
python3 -B jtcheck.py ieee80211_input.o ieee80211_parse_beacon 0xfe s0 [--all-labels]
```
