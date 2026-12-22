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

**Review 71: CONDITIONAL.** The argument is complete except for its first fact. The g_ic+436
writer set is reopened, because 13 INDEXED rows are not yet bounded away from +436..+439
(CENSUS-a1222-gic436.md).

These are exactly the facts the body's approved proof already states for site 0x618 (review 53,
`../strength-cnx/PROOF-scan_profile_check.md`):
- g_ic+436 is written only by esp_wifi_register_wpa_cb_internal and its unregister function;
- ESP-IDF registers only esp_supplicant_init's table, which fills +56 and +60 unconditionally
  (`esp_wpa_main.c`, the two assignments listed at lines 555–556, outside any `#if`).

So when g_ic+436 is non-NULL, as it is on every path to these sites, both slots hold ESP-IDF
functions. The NULL arms are infeasible. The cases that zero a slot are labelled.

## Table-NULL tests

The table-NULL tests just before these sites (0x1e6, 0x2a0, 0x4fc and 0x582, plus 0x47c, which
depends on them) are covered by PROOF-a1222-scan-profile-tablenull.md, which follows the a1222-n80
ruling. They carry the same census condition.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=scan_profile_check $A | grep -B2 -A2 -E 'lw\s+a5,(56|60)\(a5\)'
sed -n 545,560p $IDF_PATH/components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c
```
