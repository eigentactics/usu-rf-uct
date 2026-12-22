<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# The whole `wpa_funcs` table (pt-wpafuncs, step 19)

Lane: claude/pt-wpafuncs, from pt-maclist's tip (61c331b7). This change declares `struct wpa_funcs`, the table
held at `g_ic+436`, in [../cb_tables.json](../cb_tables.json) as a whole: all 28 slots instead of the six slots
declared one at a time before (0, 12, 28, 48, 60, 88). It changes data only. `ptsto.py` is unchanged. This
section is written for independent review. No retail instruction text appears here or in the outputs.

## 1. The table in the default sdkconfig (ESP-IDF v6.1.1)

`struct wpa_funcs` is defined at `components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h:138-167` and
holds 28 pointers (112 bytes). `esp_supplicant_init` (`esp_wpa_main.c:524`) allocates it with os_zalloc at
`:532` and fills it. It then calls the installers at `:564-571`, and registers it at `:582`
(`esp_wifi_register_wpa_cb_internal`). Every field write happens before registration.

| off | field | function (definition) | installed at | condition (default) |
|---|---|---|---|---|
| 0 | wpa_sta_init | wpa_attach (esp_wpa_main.c:136) | esp_wpa_main.c:537 | none |
| 4 | wpa_sta_deinit | wpa_deattach (esp_wpa_main.c:196) | :538 | none |
| 8 | wpa_sta_connect | wpa_sta_connect (esp_wpa_main.c:243) | :540 | none |
| 12 | wpa_sta_connected_cb | wpa_sta_connected_cb (esp_wpa_main.c:313) | :541 | none |
| 16 | wpa_sta_disconnected_cb | wpa_sta_disconnected_cb (esp_wpa_main.c:318) | :542 | none |
| 20 | wpa_sta_rx_eapol | wpa_sm_rx_eapol (src/rsn_supp/wpa.c:2106) | :539 | none |
| 24 | wpa_sta_in_4way_handshake | wpa_sta_in_4way_handshake (wpa.c:3090) | :543 | none |
| 28 | wpa_ap_init | hostap_init (esp_hostap.c:61) | :551 | ESP_WIFI_SOFTAP_SUPPORT (y) |
| 32 | wpa_ap_deinit | hostap_deinit (esp_hostap.c:337) | :552 | SoftAP (y) |
| 36 | wpa_ap_join | hostap_sta_join (esp_wpa_main.c:407) | :546 | SoftAP (y) |
| 40 | wpa_ap_remove | wpa_ap_remove (esp_hostap.c:614) | :547 | SoftAP (y) |
| 44 | wpa_ap_get_wpa_ie | wpa_ap_get_wpa_ie (esp_wpa_main.c:150) | :548 | SoftAP (y) |
| 48 | wpa_ap_rx_eapol | wpa_ap_rx_eapol (esp_wpa_main.c:162) | :549 | SoftAP (y) |
| 52 | wpa_ap_get_peer_spp_msg | wpa_ap_get_peer_spp_msg (esp_wpa_main.c:184) | :550 | SoftAP (y) |
| 56 | wpa_config_parse_string | wpa_config_parse_string (src/utils/common.c:310) | :555 | none |
| 60 | wpa_parse_wpa_ie | wpa_parse_wpa_ie_wrapper (esp_wpa_main.c:301) | :556 | none |
| 64 | wpa_config_bss | **NULL** (assigned NULL at :558) | :558 | none |
| 68 | wpa_michael_mic_failure | wpa_michael_mic_failure (wpa.c:2982) | :559 | none |
| 72 | wpa3_build_sae_msg | wpa3_build_sae_msg (esp_wpa3.c:245) | esp_wpa3.c:430 via :565 | CONFIG_WPA3_SAE = ESP_WIFI_ENABLE_WPA3_SAE (y) |
| 76 | wpa3_parse_sae_msg | wpa3_parse_sae_msg (esp_wpa3.c:407) | esp_wpa3.c:431 via :565 | the same |
| 80 | wpa3_hostap_handle_auth | wpa3_hostap_handle_auth (esp_wpa3.c:779) | esp_wpa3.c:865 via :564 | CONFIG_SAE && SoftAP = ESP_WIFI_SOFTAP_SAE_SUPPORT (y) |
| 84 | wpa_sta_rx_mgmt | ieee80211_handle_rx_frm (esp_common.c:218) | esp_common.c:303 via :571 | none |
| 88 | wpa_config_done | wpa_config_done (esp_wpa_main.c:275) | :560 | none |
| 92 | owe_build_dhie | owe_build_dhie (esp_owe.c:20) | esp_owe.c:43 via :567 | CONFIG_OWE_STA = ESP_WIFI_ENABLE_WPA3_OWE_STA (y) |
| 96 | owe_process_assoc_resp | owe_process_assoc_resp (wpa.c:3342) | esp_owe.c:44 via :567 | the same |
| 100 | wpa_sta_clear_curr_pmksa | wpa_sta_clear_curr_pmksa (wpa.c:3114) | :561 | none |
| 104 | wpa_config_reload | wpa_config_reload (esp_wpa_main.c:237) | :562 | none |
| 108 | wpa_parse_wpa_ie_scan_only | wpa_parse_wpa_ie_scan_only_wrapper (esp_wpa_main.c:306) | :557 | none |

Paths are relative to `components/wpa_supplicant/esp_supplicant/src/` unless they start with `src/`, which means
`components/wpa_supplicant/src/`. The Kconfig defaults come from `components/esp_wifi/Kconfig`; the CONFIG_ macros
are mapped from them in `components/wpa_supplicant/CMakeLists.txt:308-322, 376-392`.

**Conditional and NULL slots.**

- Slot 64 is NULL in every configuration.
- Each conditional slot is NULL when its option is off: the SoftAP slots 28-52 when the `#ifdef` at `:545` is
  false; 72/76 through the inline at `esp_wpa3_i.h:19-23`; 80 through the inline at `esp_wpa3_i.h:67-70`; 92/96
  when the `#ifdef` at `:566` is false. All of these options are on in the default sdkconfig, so the file
  declares the functions.

**Other writers of the fields.** A census of `wpa_cb` in `components/` (every `->field =` and every other use)
finds one more writer, `esp_wifi_unregister_wpa3_cb` (`esp_wpa3.c:434-440`). It sets slots 72/76 to NULL.
Nothing calls it: there is no caller in `components/`, and the 17 pinned archives contain no reference to it.
The only other writes to the table are the zeroing allocation and the installers above. The holder's writers in
libnet80211 (register and unregister) are unchanged from step 4.

## 2. What each callee does with its arguments (`ext` entries)

Each entry has `basis: source` and its provenance carries `file:line`. The six entries that already existed
(wpa_attach, wpa_sta_connected_cb, hostap_init, wpa_ap_rx_eapol, wpa_parse_wpa_ie_wrapper, wpa_config_done) are
unchanged. In the table:

- "retained" means the pointer was modelled as retained.
- "cons." marks a conservative choice: the callee copies the bytes, or hands the pointer back to libnet80211.

| slot | function | nargs | pointer arguments | return |
|---|---|---|---|---|
| 4 | wpa_deattach | 0 | - | scalar (bool) |
| 8 | wpa_sta_connect | 1 | bssid: read, copied, and handed back to libnet80211 (esp_set_assoc_ie :260, esp_wifi_sta_connect_internal :270); retained (cons.) | scalar |
| 16 | wpa_sta_disconnected_cb | 1 | none (reason code) | void |
| 20 | wpa_sm_rx_eapol | 3 | src_addr, buf: parsed and copied; retained (cons.) | scalar |
| 24 | wpa_sta_in_4way_handshake | 0 | - | scalar |
| 32 | hostap_deinit | 1 | data: the hostap_init block, freed by hostapd_cleanup; retained (cons.) | scalar |
| 36 | hostap_sta_join | 1 | join: not written and not kept itself. The pointers it holds are handed on (`cesc`). The callee writes through them: `*join->sm` gets NULL or a supplicant sta_info (:447, :504; untracked, as hostap_init's return is), and `*pmf_enable` and `*pairwise_cipher` are written too (`wdeep`, data) | scalar |
| 40 | wpa_ap_remove | 1 | bssid: only compared (sta_info.c:106-114); read only | scalar |
| 44 | wpa_ap_get_wpa_ie | 1 | ie_len: 4 bytes written (data) | untracked (supplicant wpa_ie or NULL) |
| 52 | wpa_ap_get_peer_spp_msg | 3 | sm: read; spp_cap, spp_req: 1 byte each written (data) | void |
| 56 | wpa_config_parse_string | 2 | value: read; len: 4 bytes written (data) | untracked (fresh allocation or NULL) |
| 68 | wpa_michael_mic_failure | 1 | none | scalar |
| 72 | wpa3_build_sae_msg | 3 | bssid: copied and handed back to libnet80211 (esp_wifi_sta_get_ie, esp_wpa3.c:57/:64); retained (cons.). sae_msg_len: 4 bytes written | untracked (payload of the supplicant's commit/confirm wpabuf, or NULL) |
| 76 | wpa3_parse_sae_msg | 4 | buf: retained (cons.) | scalar |
| 80 | wpa3_hostap_handle_auth | 5 | buf, bssid: copied into a queued allocation (:794, :810-813); retained (cons.) | scalar |
| 84 | ieee80211_handle_rx_frm | 8 (the u64 tsf takes a6/a7) | frame, sender: parsed and copied into scan/RRM/WNM state; retained (cons.) | scalar |
| 92 | owe_build_dhie | 1 | none | untracked (supplicant wpabuf or NULL) |
| 96 | owe_process_assoc_resp | 4 | rsn_ie, dh_ie: retained (cons.; interface only) | scalar |
| 100 | wpa_sta_clear_curr_pmksa | 0 | - | void |
| 104 | wpa_config_reload | 0 | - | void |
| 108 | wpa_parse_wpa_ie_scan_only_wrapper | 3 | the same as slot 60: wpa_ie retained (data->pmkid may point into it); data: [0, 36) written, wval ptr | scalar |

**Callbacks into libnet80211.** Several callees call libnet80211 functions, for example:

- esp_wifi_sta_connect_internal;
- esp_wifi_get_hostap_private_internal;
- esp_wifi_ap_deauth_internal;
- esp_wifi_sta_get_ie;
- esp_wifi_unset_appie_internal;
- esp_wifi_send_mgmt_frm_internal;
- esp_wifi_register_eapol_txdonecb_internal.

These are entry roots of the run: `entry_refs.tsv` lists every ESP-IDF reference, and each of these names is in
it. A pointer handed back through one of these calls is marked retained (or `cesc` for join's members), so the
entry's X | ESC parameters cover it.

**Supplicant-owned returns.** A returned pointer to supplicant-owned memory is `untracked`, the same choice as for
hostap_init.

**Embargoed parsers.** RSN/WPA IE parsing (slots 60, 96, 108) is declared by interface only, as the F-06 rule
requires.

## 3. Cross-check against the code that loads the slots

### Flash: [slotflow.py](slotflow.py), output [slots-gic436.txt](slots-gic436.txt)

`slotflow.py` derives from lemma-Q's `fieldflow.py`. It is a forward may-analysis over each function's CFG with
stack spills, and it follows tagged arguments into direct callees. It runs over `objdump -dr` of all 17 pinned
archives.

- **What it tags.** It tags `g_ic`-derived registers (G) through relocations. The section anchor `.LANCHOR5` and
  `.bss.g_ic` count only inside `ieee80211.o`. A word load of G+436 gives the table pointer (T), and a load
  through T gives slot K's function pointer (F).
- **What it reports.**
  - slot loads, slot calls and tail calls;
  - stores into the table;
  - copies of T to memory, and returns of T;
  - holder loads and stores.

**Results.**

- **46 holder-load sites, all in libnet80211.** That is exactly the LOAD_FIELD set of the earlier independent
  census `../../proofs2/ff-gic436.txt`.
- **27 of the 28 slots are loaded.** Only slot 24 is never loaded. pt-getie's "about 23" came from a census that
  read the listed immediate as well as the LO12 addend. This tool had the same bug in its first version, and it
  then missed exactly the 9 sites that load the holder through `%lo(g_ic+436)`.
- **No store into the table, no copy of the table pointer to memory, no return of it.**
- **Holder stores:** only register and unregister.

Call sites per slot (function+offset):

| slot | called at |
|---|---|
| 0 | wifi_station_start+0x4c |
| 4 | wifi_station_stop+0xc0 |
| 8 | cnx_do_handoff+0x2e2 |
| 12 | cnx_auth_done+0x4fc |
| 16 | cnx_do_handoff+0x120; ieee80211_sta_new_state+0x3fc, +0xc40 |
| 20 | sta_rx_eapol+0x214 |
| 28 | ieee80211_hostap_attach+0xca |
| 32 | wifi_softap_stop+0x1be |
| 36 | cnx_node_join+0x250 |
| 40 | cnx_node_remove+0x60 |
| 44 | ieee80211_alloc_proberesp+0x96, ieee80211_beacon_alloc+0x90, ieee80211_beacon_construct+0x1b6 |
| 48 | hostap_input+0x682 |
| 52 | cnx_node_join+0x270 |
| 56 | scan_profile_check+0x58c |
| 60 | scan_add_ssid_do.constprop.0 +0x230/+0x25a/+0x280; scan_profile_check +0x1f8/+0x2ae |
| 64 | sta_rx_eapol+0x16a (NULL in every configuration: the call resolves to nothing) |
| 68 | sta_michael_mic_failure+0xe (tail call) |
| 72 | ieee80211_auth_construct+0x8a |
| 76 | sta_auth_sae+0x72 |
| 80 | hostap_recv_mgmt+0x86a |
| 84 | scan_add_ssid_do.constprop.0+0x33e, scan_parse_beacon+0x8ec, sta_recv_mgmt +0x11a/+0x6e4/+0xb3c |
| 88 | wifi_set_config_process+0x592 |
| 92 | ieee80211_add_dh_param+0x16 |
| 96 | sta_recv_assoc+0x46e |
| 100 | cnx_sta_leave+0x214, sta_retry_assoc+0x54 |
| 104 | wifi_set_config_process+0x4de |
| 108 | scan_add_ssid_do.constprop.0 +0x118/+0x154/+0x196 |

**Loads without a call.** Some loads are not followed by a call: sta_is_wpa3_enabled (72, 76),
wifi_softap_set_config and hostap_recv_mgmt (80), scan_profile_check+0x500 (60). These are NULL tests of the
slot. In the default configuration those slots are non-NULL, which matches the declaration.

**Other rows in the output.**

- **`T_ESCAPE_ARG`.** These are stale argument registers at slot calls that take fewer arguments. For example, at
  wifi_station_start+0x4c a4 still holds the table, and slot 0 takes none. Unregister's free of the table is also
  in this class. The declared nargs governs what ptsto passes.
- **`MAYBE_SLOT`.** These are loads through a `g_ic` word read at an unknown offset: the key table (+160) and the
  vendor-IE table (+4/+8). None of them reaches a call (no `MAYBE_SLOT_CALL`).

**Controls ([slots-controls.txt](slots-controls.txt)).**

- **Other holders.** At holders 440, 444 and 628 the tool reproduces the slot sets declared for wpa2_funcs
  (0/4/12/16), wps_funcs (0/8/12) and wapi, and their holder writers.
- **Agreement with ff-gic436.** The 46-site agreement above is the second control.

### ROM: [romwpa.py](romwpa.py), output [romwpa436.txt](romwpa436.txt)

`romwpa.py` is `../../ptapply/romflow.py` (review 68's tracker) with three additions:

- a word load of `g_ic+436` gives T;
- a load through T is reported as a slot read;
- a call through a register loaded from a slot is reported as a slot call.

It also reports loads of `g_ic` at an unknown offset.

**Results.**

- **No ROM revision (rev0, rev3 or rev101) loads `g_ic+436` or reads a slot.**
- **No ROM store to `g_ic+436..439`.** This matches step 4.
- **Unknown-offset loads are only the cipher key-table loads** in ieee80211_crypto_encap/decap, `g_ic+320+4*idx`
  ([../../ptapply/PROOF-esc-crypto_encap.md](../../ptapply/PROOF-esc-crypto_encap.md)). The loaded word is
  dereferenced at +160, which is beyond the 112-byte table, so even an unbounded index would not make it a slot
  read.

Positive control: with holder 16, the tool finds 4 ROM loads of `g_ic+16` and field reads through them.

## 4. Other supplicant callback tables reachable from g_ic

The registration functions in libnet80211 that store a table pointer into `g_ic` are:

- `esp_wifi_register_wpa_cb_internal`, +436;
- `esp_wifi_register_wpa2_cb_internal`, +440;
- `wifi_set_wps_cb_process`, +444;
- `ieee80211_register_wapi_cb`, +628.

All four are declared. The other `esp_wifi_driver.h` registrations take one function, not a table
(`esp_wifi_register_tx_cb_internal`, `esp_wifi_register_eapol_txdonecb_internal`). `struct wps_sm_funcs` is
internal to the supplicant. `struct nan_secure_dp_funcs` (`esp_private/wifi.h:207`) has no reference in the C3
libnet80211. DPP and EAP use no table that libnet80211 holds; EAP's is wpa2_funcs. Nothing is left to declare.

## 5. Pass-1 measurement (C3)

**Setup.**

- Options: the full step-18 set, that is step 17's options plus `--range-copies-heap --gfield g_ic:440:4`, with
  `--max-passes 1`.
- Seeds: both runs start from the same pt-maclist resolutions and each is run twice; the figures are from the
  second run.
- Host: the largest build host, nice 15, with a 16 GB address-space limit. Each run took 28-41 s.

"base" is cb_tables.json at 61c331b7, and "whole" is this change.

| | base | whole |
|---|---|---|
| vap+312 / +324 | 257 / 255 | 257 / 255 |
| node+0 | 255 | 255 |
| `g_ic+16` / `+436` / `+440` | 18 / 22 / 22 | 18 / 22 / 22 |
| eb +4 / +64 / +76 | 24 / 23 / 20 | the same |
| ESC types | 24 | 24 |
| CBTABLE wpa_funcs | applied | applied |
| `RCHEAP` sites | 64 | 64 |
| functions still dirty | 2656 | 2655 |
| `indirect-unresolved` escape sites | 21 | 19 |

**First escapes.**

- **`g_ic` does not escape in pass 1** in either run.
- **vap and node** first escape at `esp_wifi_sta_get_ie+0x70` (`return-to-external`, then field-of-escaped),
  unchanged since step 15.
- **The undeclared wpa_funcs slots are no longer unresolved.** In the base run they were two first escapes:
  - slot 108 at `scan_add_ssid_do.constprop.0+0x118` (the function symbol `wpa_parse_wpa_ie_wrapper` escaped there);
  - slot 56 at `scan_profile_check+0x58c` (the first escape of `s_wifi_nvs`).
- **`s_wifi_nvs`** now first escapes at `esp_wifi_ap_get_prof_pmk_internal+0xc` (`return-to-external`).
- **The remaining unresolved calls in libnet80211 proper** are two:
  - `cnx_sta_associated+0xf0`: a tail jump whose target is wpa2_funcs slot 4 or wps_funcs slot 12. Both are
    declared, but ptsto resolves a target set of two different externals as unknown.
  - `wifi_internal_ioctl_process+0x64`.

  Every other unresolved call is in libmesh/smartconfig/espnow or in the ROM `ppProcTxCallback` (TxRxCxt, step
  18's next root).

**Next first escapes, the step-18 roots.** In pass 1 these are vap/node at `esp_wifi_sta_get_ie+0x70` and
TxRxCxt at `ppProcTxCallback`. For pass 2, step 18 found that `g_ic` escapes at
`ieee80211_hostap_attach+0xcc` through its own smear (the holder has no `smear_census`). Declaring the whole
table does not change that mechanism, and pass 2 was not re-run here (see step 18 for its memory needs).

## Reproduction

```sh
# flash census (any host; about 20 s)
for p in $(awk '{print $2}' sdk/c3-radio-archives.sha256); do
  riscv32-esp-elf-objdump -dr --no-show-raw-insn ~/esp/esp-idf/$p
done > all.dis
python3 -B slotflow.py --holder 436 all.dis=g_ic,ieee80211.o:.LANCHOR5,ieee80211.o:.bss.g_ic
# ROM census
riscv32-esp-elf-objdump -d --no-show-raw-insn esp32c3_rev3_rom.elf > rom3.s
python3 -B romwpa.py rom3.s 436 439 436
```

For the pass-1 run, see `../README.md` ("Reproduction") with `--cb-tables cb_tables.json` and the step-18 options
above.
