<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `hal_crypto_set_key_entry` 0x24: every key buffer is 4-byte aligned (default sdkconfig)

Approved by independent review 18 (`../infeasible-review-18/REVIEW.md`). The reviewer also built a
pure-default ESP-IDF v6.1.1 project to confirm the callers and offsets. This version folds in its
notes. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18.

**Scope: assumes the default sdkconfig, with WAPI (`CONFIG_ESP_WIFI_WAPI_PSK`) and 802.11r
(`CONFIG_ESP_WIFI_11R_SUPPORT`) off. Key alignment in those configurations is not established.** Both
options default to n (`components/esp_wifi/Kconfig`), and neither is set in the retail build's
`config/sdkconfig.h`.

## Site

`hal_crypto_set_key_entry(a0, key=a1, len=a2, …)` (libpp):
- 0x14 `andi a5,a1,3`.
- 0x24 `beqz a5,.L13`. The fall-through (0x28, key not 4-byte aligned) is the arm claimed
  infeasible.

## The key pointer's only path in

Direct-call graph over all C3 archives; none of these functions is ROM-bound or has its address taken.
- `hal_crypto_set_key_entry` ← only `wDev_Insert_KeyEntry`. That function receives the key in `a5`
  (0x26 `mv s3,a5`) and passes it on as `a1` (0x38 `mv a1,s3`).
- `wDev_Insert_KeyEntry` ← only `ic_set_key`, which passes `a5` through unchanged (0x26 tail call).
- `ic_set_key` ← `esp_wifi_set_ap_key_internal`, `esp_wifi_set_key_internal`, `mt_set_lmk` and
  `ppInstallKey`.

## Every caller's key is 4-byte aligned

| Caller | Key passed to `ic_set_key` | Alignment |
|---|---|---|
| `esp_wifi_set_ap_key_internal` (libnet80211) | a stack buffer at `sp+16` (0xe6 `addi a5,sp,16`); the caller's key is copied into it first | `sp` is 16-byte aligned (psABI) |
| `esp_wifi_set_key_internal` | — | no caller in the archives or in ESP-IDF |
| `mt_set_lmk` (libespnow) | `*(peer+20) + 168` (0xf2 `lw a5,20(s0)`, 0x10c `addi a5,a5,168`) | `peer+20` holds either a `_wifi_malloc(192)` result (adapter slot 360, in `mt_add_peer`/`mt_mod_peer`) or 0. The application's LMK is copied into that block. The allocator aligns to 4 (TLSF `ALIGN_SIZE` 4), and 168 ≡ 0 (mod 4); 0 + 168 is aligned too. |
| `ppInstallKey` (libpp) | its own `a6` argument (`mv s6,a6` … `mv a5,s6` at 0xaa) | from its callers, below |

`ppInstallKey`'s callers:

| Caller | `a6` (key) | Alignment |
|---|---|---|
| `cnx_connect_op` (libnet80211) | `&g_ic + 0x1ec` (0x13a, `HI20`/`LO12_I` `g_ic+0x1ec`) | `.bss.g_ic` has section alignment 4, and 0x1ec ≡ 0 (mod 4). In review 18's retail ELF `g_ic` is at 0x3fc9a498; the argument rests on the section alignment, not on that address. |
| `esp_wifi_set_sta_key_internal` (libnet80211) | the 7th argument from ESP-IDF `wpa_install_key` (`esp_wpa_main.c`), which passes the supplicant's key pointer | see below |
| `wapi_set_key` (libwapi) | — | not linked: WAPI is off by default, and `wapi_set_key` is absent from the retail link map |

Supplicant key pointers, from the retail build's compiled `wpa.c.obj` (the 8th argument `a7` of
`wpa_sm_set_key`, which `wpa_install_key` forwards):
- `wpa_supplicant_install_ptk` 0x50 and `wpa_supplicant_activate_ptk` 0x3a: `a7 = s0 + 132`, where
  `s0` is the `struct wpa_sm *` argument (a structure with `int` members, so word-aligned) and
  132 ≡ 0 (mod 4).
- `wpa_supplicant_install_gtk`:
  - 0x4e `a7 = s2 = gd + 16` (0x10 `addi s2,a1,16`). `struct wpa_gtk_data` begins with `int`
    members, so it is word-aligned, and 16 ≡ 0 (mod 4).
  - 0xaa `a7 = sp + 16`, a 16-byte-aligned stack buffer.
- The 802.11r call sites (`wpa_ft.c`) are not compiled under the default sdkconfig.

Facts checked by review 18:
- **Key material from the peer is always copied into `gd->gtk`** (by `memcpy`, RC4 or AES unwrap;
  `wpa.c` lines 1070, 1750, 1795, 1814). No pointer at a frame offset reaches the key argument.
- **`wpa_sm_set_key` forwards the caller's own key pointer** to `wpa_install_key`, not its copy in
  `key_sm->key`. So the pointers above are the ones that arrive.
- **`esp_wifi_set_igtk_internal`** does not reach `ic_set_key` or `ppInstallKey`.

So under the default sdkconfig every key pointer that reaches 0x24 is 4-byte aligned, and the
0x24 fall-through is never taken.

## Scope

- Retail code only; no memory corruption.
- Default sdkconfig as stated above: WAPI and 802.11r off.
- `esp_wifi_set_sta_key_internal` and `esp_wifi_set_key_internal` are global symbols, but they are
  declared only in the private `wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h`. They are not
  public API, so an application calling them directly is out of domain.
- Relies on the psABI's 16-byte stack alignment and on the compiler's word alignment of structures
  with `int` members.
