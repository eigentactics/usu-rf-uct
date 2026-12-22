<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# net80211_funcs SoftAP slots +192..+208 are never NULL

Author: claude/a1222-n80, 2026-12-22. **Approved** (all six sites) by infeasible review 71 (REVIEW-71.md); §3 and §4 revised as it asked. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`).

## Sites

| Body | Site | Slot tested for NULL | Labelled cases |
|---|---|---|---|
| wifi_mode_set | 0x34, 0xb8, 0xce | +192 (wifi_create_softap), +196 (wifi_destroy_softap) | 1, 4, 6 |
| wifi_softap_set_config | 0x41a, 0x446, 0xa6c | +204 (wifi_softap_stop), +200 (wifi_softap_start) | 33, 34, 44 |

In each, the NULL arm is claimed infeasible. This corrects the "or zero" in PROOF-wifi_mode_set
step 1 (review 53): zero holds only in a build without SoftAP support.

## Argument

1. **The table.**
   - `net80211_funcs` (a word; in `esp32c3.rom.ld` at 0x3fcdf86c) is written only by:
     - net80211_funcs_init +0x3e, with the result of the OS-adapter calloc (osi+352);
     - net80211_funcs_deinit +0x1e, with zero, after freeing the table.
   - The flash census: every relocation naming the symbol, then the stores through registers loaded
     from it.
2. **The fill.**
   - net80211_funcs_init returns early only when the calloc fails (+0x42, returns 257 and esp_wifi_init
     fails).
   - Otherwise it runs straight-line stores, then calls net80211_softap_funcs_init (+0x22e). That
     function stores wifi_create_softap, wifi_destroy_softap, wifi_softap_start, wifi_softap_stop and
     wifi_softap_set_config at table+192, +196, +200, +204 and +208 (`addi a5,a5,128`, then
     `sw …,64/68/72/76/80(a5)`).
   - ESP-IDF replaces net80211_softap_funcs_init with an empty stub only under
     `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (wifi_init.c:606). That option defaults to y (Kconfig:455).
   - The default build therefore links the library version.
3. **No other store reaches +192..+211.**
   - Flash: a linear tracer over libnet80211 follows registers loaded from `net80211_funcs` through
     `addi`/`mv`, killing them on redefinition and at calls except callee-saved registers. Every
     `sw/sh/sb` through such a register at table+192..+211 is in net80211_softap_funcs_init. The
     tracer finds all five of its stores, which is the positive control.
   - net80211_funcs_init's own stores end at table+188.
   - The table pointer is passed to a callee only by net80211_funcs_deinit (to free).
   - ROM: the same tracer runs over the rev0, rev3 and rev101 ROM ELFs, seeded at each load from
     0x3fcdf86c. It finds no store through the table pointer at any offset. Review 71's retargeted
     romflow found more escape rows than this lane's tracer: 4 functions in rev3 and 4 in rev101, in
     ROM data-path bodies (names withheld). All are registers still holding the table pointer at an
     indirect call after a slot load. None is an argument and none is a store.
4. **Window (closed).** The slots are zero only between +0x3e and the end of
   net80211_softap_funcs_init, inside esp_wifi_init_internal +0xd2. wifi_mode_set is called only from
   wifi_set_mode_process and wifi_start_process, and wifi_softap_set_config only through slot +208.
   All of these are ioctl handlers.

   ieee80211_ioctl dispatches handlers (other than ops 0 and 38) only after reading init state 3 under
   wifi_api_lock. The state stores below were re-derived by review 71.

   | Function | Offset | Action |
   |---|---|---|
   | esp_wifi_init_internal | +0xd2 | fills the table |
   | esp_wifi_init_internal | +0xe0 | stores state 2 |
   | esp_wifi_init_internal | +0x13e | stores state 3, only after the init ioctl |
   | esp_wifi_deinit_internal | +0xc4 | stores state 4, before its deinit ioctl |
   | esp_wifi_deinit_internal | +0x11c | calls net80211_funcs_deinit, after the state 4 store |

   All the init and deinit stores are made under the lock. Messages accepted earlier are queued
   ahead of the deinit message. Together with the 2026-12-22 lifecycle rulings (calls before
   esp_wifi_init returns, or concurrent with esp_wifi_deinit, are out of domain), no handler reads
   the slots while they are zero.

So every in-domain read of the five slots sees the stored function address. The NULL
arms are infeasible.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=net80211_funcs_init --disassemble=net80211_softap_funcs_init \
  --disassemble=net80211_funcs_deinit --disassemble=esp_wifi_init_internal $A
grep -n 'net80211_softap_funcs_init' -B2 -A4 $IDF_PATH/components/esp_wifi/src/wifi_init.c
grep -n 'config ESP_WIFI_SOFTAP_SUPPORT' -A2 $IDF_PATH/components/esp_wifi/Kconfig
```
