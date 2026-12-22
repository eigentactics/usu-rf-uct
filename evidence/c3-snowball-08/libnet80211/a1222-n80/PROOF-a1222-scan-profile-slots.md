<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# scan_profile_check 0x1ec, 0x2a4, 0x502, 0x586: wpa_funcs slots +56/+60 are never NULL (for review)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`ieee80211_scan.o`. The body keeps its strength_hold regardless (held value check; see coordinator),
so this proof only removes some of the debt.

## Sites

At each site the body has just loaded g_ic+436 (the wpa_funcs table, tested non-NULL one instruction
earlier), then loaded a slot and tested it for NULL:

| Site | Slot | NULL arm (claimed infeasible) | Labelled case |
|---|---|---|---|
| 0x1ec | +60 | to 0x36c | 23 |
| 0x2a4 | +60 | to 0x2ca | 17 |
| 0x502 | +60 | to 0x6b0 | 17, 23 |
| 0x586 | +56 | to 0x5b2 | 35 |

## Argument

These are exactly the facts the body's approved proof already states for site 0x618 (review 53,
`../strength-cnx/PROOF-scan_profile_check.md`):
- g_ic+436 is written only by esp_wifi_register_wpa_cb_internal and its unregister function;
- ESP-IDF registers only esp_supplicant_init's table, which fills +56 and +60 unconditionally
  (`esp_wpa_main.c`, the two assignments listed at lines 555–556, outside any `#if`).

So when g_ic+436 is non-NULL, as it is on every path to these sites, both slots hold ESP-IDF
functions. The NULL arms are infeasible. The cases that zero a slot are labelled.

## Not covered here (needs a ruling)

The table-NULL tests just before these sites (0x1e6, 0x2a0, 0x4fc, 0x582, and 0x47c, which depends on
them) are reached only by cases with g_ic+436 = 0. Those cases are 16, 22, 34 and 144–149, and they
are labelled fail-closed.

g_ic+436 is 0 only before esp_supplicant_init or after esp_supplicant_deinit. That is a window inside
esp_wifi_init (wifi_init.c: esp_wifi_init_internal, then esp_supplicant_init), or after deinit. The
question for the coordinator: can a beacon be profiled for a scan in that window? Fork n80a reads the
12-18 domain sentence ("a call entered after esp_wifi_init returned") as excluding it. If it is
excluded, these five sites become infeasible by the same register-writer facts, and a short proof can
follow. If it is included, the cases need the race named and the labels come off.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=scan_profile_check $A | grep -B2 -A2 -E 'lw\s+a5,(56|60)\(a5\)'
sed -n 545,560p $IDF_PATH/components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c
```
