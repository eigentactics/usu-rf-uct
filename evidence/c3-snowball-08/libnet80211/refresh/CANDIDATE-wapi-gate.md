<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# CANDIDATE-wapi-gate: sites gated on the WAPI ops table g_ic+628 (not yet a proof)

Author: n80-refresh (libnet80211 fan-out), 2026-12-21. **Not submitted for review**: the lemma below
does not close cleanly with today's tools; this note records how far it gets and what is left, so the
next lane starts from here. Basis it would use: the 2026-12-21 ruling "gates whose only nonzero
source is compiled-out code" (precedent review 46), which needs a writer census ruling out every
other source.

## Sites

Each body loads the word at `g_ic`+628 (the WAPI callback table) and tests it for NULL. On the
non-NULL arm it loads one table slot, tests it and calls it; that second test (and anything after the
call) runs only on the first test's non-NULL arm. hook-audit2 labelled the cases reaching the
non-NULL arms beyond-domain (receipts' `beyond_domain_sites`, [census.json](census.json)).
17 sites in the six bodies below, plus 4 sites in one held body (held (private); see coordinator;
count only).

| Body | First test | Dependent sites | Base register of the +628 load |
|---|---|---|---|
| `cnx_connect_op` | 0xd4 (load 0xd0) | 0xd8 | `s1` = `g_ic` (0x4 HI20, 0x12 LO12) |
| `cnx_sta_leave` | 0x148 (load 0x144) | 0x14c | `s2` = `g_ic` (0x92, 0x9e) |
| `ieee80211_assoc_req_construct` | 0x3a2 (load 0x39e) | 0x3a6 | `s1` = `s8` (0x72), `s8` = `g_ic` (0x66) |
| `ieee80211_parse_wapi` | 0x38 (load 0x30) | 0x3c, 0x48, 0x4e, 0x52, 0x70 | `a5`/`s0` = `g_ic` (0x28, 0x2c, 0x34) |
| `scan_add_ssid_do.constprop.0` | 0x1bc (load 0x1b8, HI20/LO12 `g_ic+0x274`) | 0x1c0, 0x1d0 | the relocation addend itself |
| `sta_rx_eapol` | 0x192 (load 0x18e) | 0x198 | `s3` = `g_ic` (0xf0, 0xfe) |

If the lemma held, `cnx_connect_op`, `cnx_sta_leave` and `ieee80211_parse_wapi` would become `strong`.

## Lemma wanted (L-WAPI)

In every in-domain execution, every load of `g_ic`+628..631 returns 0.

## What is settled

1. **Initial value.** `g_ic` is `.bss.g_ic` in libnet80211.a (760 bytes), zero at boot;
   `wifi_init_process` clears it again (BULK memset, zero).
2. **Direct writers** ([census-gic628.txt](census-gic628.txt), globflow over libnet80211.a with the
   ROM linker-script names): exactly `ieee80211_register_wapi_cb` +0x16 (stores its argument, through
   the relocation `g_ic+0x274`) and `ieee80211_unregister_wapi_cb` +0x28 (stores 0).
3. **The only non-zero direct writer is compiled out of the default build.**
   - `ieee80211_register_wapi_cb` is referenced only by `R_RISCV_CALL` from libwapi.a `wapi_sm_init`
     +0x1be (plus its own call to the unregister function); no relocation in the 17 pinned archives
     forms its address.
   - `wapi_sm_init` is called only by `esp_wifi_internal_wapi_init` (libwapi.a).
   - `esp_wifi_internal_wapi_init` has no caller or address reference in the 17 archives. In ESP-IDF
     v6.1.1 its only caller is `esp_supplicant_init` (`esp_wpa_main.c:584..586`) under
     `#if CONFIG_ESP_WIFI_WAPI_PSK` (Kconfig default `n`, `esp_wifi/Kconfig:683..686`), and it is
     declared only in `esp_private/wifi.h:535` (not public API, ruling 2026-12-19).
   - None of these names is in the C3 ROM linker scripts. No ROM instruction in rev0/rev3/rev101
     stores with an immediate displacement 628..631, and the two `addi …,628` forms in each ROM are
     MMIO (0x60033xxx) in `wdev_mac_special_reg_load/store` (a cross-check, not a census).
4. **INDEXED rows that store zero** (harmless for this lemma whatever their index):
   `cnx_node_alloc` 0xee, `cnx_node_remove` 0x98, `esp_wifi_set_ap_key_internal` 0x66 (both rows),
   `hostap_recv_mgmt` 0xafc (`sw zero`), `wifi_station_set_config_local_2.constprop.0` 0x456
   (`sb zero`); `ieee80211_mt_key_clear_mask` 0x1e is a read-and-clear of one bit, so it keeps a zero
   word zero.
5. **INDEXED/BULK rows bounded below +628:** `ieee80211_set_appie` 0x13a writes `g_ic`+84+type with
   type ≤ 10 (the two entry ranges: `a0` ≤ 10, or `a0`−11 ∈ 0..3).

## What is left (why this is not a proof)

- **INDEXED, non-zero values, index not yet bounded:**
  - `ieee80211_mt_key_set_mask` 0x1a sets a bit at `g_ic`+456+4·`a0`; +628 is `a0` = 43. `a0` comes
    from libespnow (`mt_set_lmk`, a peer byte); needs libespnow's bound on that index.
  - `ieee80211_ccmp_decrypt` 0x194/0x196 store the receive PN at bases +428/+432 plus an unbounded
    index (receive path; the index is a key slot).
- **BULK rows:** `scan_profile_check` 0x640 copies the WEP key returned by the supplicant's
  `wpa_config_parse_string` (wpa_funcs+56) to `g_ic`+492 with its returned length; reaching +628
  needs a length ≥ 136 (the configured password is 64 bytes, but the length is a parse of a possibly
  unterminated field). `wifi_connect_process` 0x2b6 copies 6 bytes to `g_ic`+720+6·`s0`; needs
  `s0` ≥ 0 shown.
- **Three INDEXED rows are held (private); see coordinator.** They are withheld from
  census-gic628.txt.
- **Escapes.** The census has the same 30 escape groups (97 sites, 81 distinct rows) as the proofs2
  `g_ic` census. ESCAPES-gic.md (claude/n80-proofs2, pending review) settles the time-independent
  classes (NL, NR, NS, NJ, T, M, V, R, K). For an always-true invariant, its 7 P rows (settled there
  by task and window) need a different argument, and its 2 O rows (`free_bss_info` 0x54,
  `ieee80211_crypto_encap` 0x72) stay open. Five of the P/O rows are `_free(a0)`: freeing a pointer
  into `g_ic` would itself be retail UB, which would need a named window (UB-window ruling) or the
  heap points-to lemma.
- **Other archives and ROM bodies.** libpp.a (6 relocations) and libespnow.a (2) reference `g_ic`;
  the globflow runs including them, and the 17-archive plus ROM-body run, did not finish in 45 minutes
  on a build host (as in globals/README.md), so their rows are not in the census.

## Domain notes for whoever finishes it

- The lemma is an all-time invariant, so the review-62 deinit/re-init race does not matter: every
  store in the census that can reach +628 must be shown to store 0 or to miss +628..631.
- Kconfig boundary: `CONFIG_ESP_WIFI_WAPI_PSK=n` (default). With WAPI enabled the arms are reachable;
  libwapi's whole entries came from opt-in WAPI images (snowball 04).
- This is a link-time gate, not a runtime `wifi_init_config_t` field (ruling 2026-12-20).

## Commands

    G=evidence/c3-snowball-08/libnet80211/globals
    python3 -B $G/globflow.py --lst LST --idf $IDF_PATH \
      --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a \
      --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld --target g_ic:628-631 --json gic628.json
    python3 -B $G/report.py gic628.json      # then withhold the held rows

LST is made as in globals/README.md (`objdump -dr --no-show-raw-insn` of each pinned archive).
