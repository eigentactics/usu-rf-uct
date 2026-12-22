<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# wifi_softap_set_config: five arms reached only by out-of-domain cases

Author: claude/a1222-n80, 2026-12-22, from audit fork n80a's findings, re-checked. **Review 71** (REVIEW-71.md) approved 0x24, 0x430, 0x8da and 0x51e, with the wording fixes applied here. 0x146 (§2) is revised for the next review and stays conditional. Archive: pinned C3
`libnet80211.a` (`ce1d11b7…1290`), member `ieee80211_ioctl.o`. The SoftAP slot arms (0x41a, 0x446,
0xa6c) are in PROOF-a1222-softap-slots.md.

| § | Site | Arm claimed infeasible | Labelled cases |
|---|---|---|---|
| 1 | 0x24 `bnez a0` | fall-through (config pointer NULL) | 0 |
| 2 | 0x146 `bnez a5` (a5 = wpa_funcs+80) | fall-through (slot NULL) | 5, 104 |
| 3 | 0x430, 0x8da (pbkdf2_sha1 slot of wpa_crypto_funcs) | NULL arms | 22, 41, 138 |
| 4 | 0x51e (band compare) | taken to 0x50a (band ≠ 1) | 18 |

## 1. Entry: a0 is never NULL

- **Census.** Over the 17 pinned archives, the only relocations naming the body outside its own
  section are the HI20/LO12 pair in net80211_softap_funcs_init (+0x4a/+0x4e). That function stores the
  address at net80211_funcs+208 (+0x52). There is no call, and no ROM linker-script binding.
- **Readers of +208.** A load tracer seeded at every load of `net80211_funcs` finds exactly one read
  of table+208: wifi_set_config_process +0x574. It covers flash libnet80211 and the rev0, rev3 and
  rev101 ROM ELFs, and finds no ROM read at +192..+211.
- **The call.** That reader calls the slot at +0x58c with a0 = s0 + 20 (+0x584), where s0 is its
  message. ieee80211_ioctl rejects a NULL message before posting (PROOF-ioctl-null-msg, approved), so
  s0 is a live heap request and s0 + 20 ≠ 0.

## 2. wpa_funcs+80 is set in the default build

- 0x146 is reached only after 0x13a, with the SAE feature-caps bit set. It loads g_ic+436 (the wpa_funcs
  table) and then slot +80.
- **Writers of g_ic+436.** The direct writers are esp_wifi_register_wpa_cb_internal and the
  unregister function (review 53). Review 71 reopened that fact: 13 INDEXED rows of the g_ic census
  are not yet bounded away from +436..+439. See CENSUS-a1222-gic436.md. **This section is
  conditional on that census closing.**
- **The registered table.** ESP-IDF registers only esp_supplicant_init's table. esp_wpa_main.c:564
  calls `esp_wifi_register_wpa3_ap_cb`, which sets `wpa3_hostap_handle_auth` (esp_wpa3.c:865).
- **Build conditions.** That call is compiled under `CONFIG_SAE && CONFIG_ESP_WIFI_SOFTAP_SUPPORT`.
  CONFIG_SAE is defined when `CONFIG_ESP_WIFI_SOFTAP_SAE_SUPPORT` is set (wpa_supplicant
  CMakeLists.txt:321), which defaults to y (Kconfig:324), as do its dependencies
  ESP_WIFI_ENABLE_WPA3_SAE and ESP_WIFI_SOFTAP_SUPPORT.
- **Slot offset.** The slot is +80 (index 20 of the pointer-only struct). Fork n80a computed it and
  review 71 re-derived it.
- **Window (init side).** g_ic+436 is NULL before esp_supplicant_init, which runs inside esp_wifi_init.
  Calls before esp_wifi_init returns are out of domain (2026-12-22 a1222-n80 ruling). Handlers also
  need init state 3 (PROOF-a1222-softap-slots §4).
- **Window (deinit side).** wifi_deinit_internal runs esp_supplicant_deinit, which clears g_ic+436,
  before esp_wifi_deinit_internal stores state 4. A set_config(AP) from another task in that window
  is a Wi-Fi API call running concurrently with esp_wifi_deinit, which is out of domain (2026-12-22
  review-71 ruling).
- **Window (independent fallback).** Even inside the window, a NULL g_ic+436 makes the slot load read
  address 0x50. Review 70's approved [P-abort-PMP] covers loads below 0x20000000: the load traps
  deterministically, so the execution aborts before 0x146 and does not take the NULL-slot arm.

## 3. pbkdf2_sha1 is set

The arms load the `pbkdf2_sha1` slot (+12) of the wpa_crypto_funcs table and test it for NULL. The
2026-12-18 domain ruling pins that table to ESP-IDF's `g_wifi_default_wpa_crypto_funcs`, which sets
`.pbkdf2_sha1` (wpa_supplicant/src/crypto/crypto_ops.c:40).

## 4. Band

0x51e compares the result of `chm_get_band_from_chan` (stubbed in the fixture) with the constant 1.
Its only definition is `li a0,1; ret` (wl_chm.o), which is not ROM-bound. The same fact was approved
for wifi_set_channel_process 0x170 (review 57). The result is always 1, so the arm needing another
value is infeasible.

## Twins

- Case 11 (hexstr2bin stubbed −1 on 64 hex digits) is labelled. Its twin, 64 non-hex characters,
  reaches 0x3a4's arm in domain.
- Case 22's twin, with pbkdf2_sha1 present, reaches 0xa5c's arm in domain.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=wifi_softap_set_config --disassemble=wifi_set_config_process $A
sed -n 555,570p $IDF_PATH/components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c
sed -n 860,868p $IDF_PATH/components/wpa_supplicant/esp_supplicant/src/esp_wpa3.c
grep -n pbkdf2_sha1 $IDF_PATH/components/wpa_supplicant/src/crypto/crypto_ops.c
```
