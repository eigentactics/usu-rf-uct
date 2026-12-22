<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# scan_profile_check 0x1e6, 0x2a0, 0x4fc, 0x582: g_ic+436 is non-NULL when a scan result is profiled (for review; census condition)

Author: claude/a1222-n80, 2026-12-22, following the 2026-12-22 a1222-n80 and review-71 lifecycle
rulings. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member `ieee80211_scan.o`. The body
keeps its strength_hold regardless (held value check; see coordinator).

## Sites

Each site is `lw a5,436(s1)` (s1 = g_ic), then `beqz a5`, with the NULL arm logging and skipping the
slot call. The NULL arm is claimed infeasible. Cases 16, 22, 34 and 144–149 (g_ic+436 = 0) are
labelled beyond domain.

| Site | NULL arm to |
|---|---|
| 0x1e6 | 0x36c |
| 0x2a0 | 0x2ca |
| 0x4fc | 0x6b0 |
| 0x582 | 0x5b2 |

Not claimed: 0x47c. Its taken arm was witnessed only by cases 16 and 17. Whether it is reachable
without a NULL table or slot is not settled here, so it stays one-way debt.

## Argument

1. **Writers of g_ic+436.** The direct writers are:
   - `esp_wifi_register_wpa_cb_internal` (+0x16), storing ESP-IDF's table;
   - its unregister function (+0x28), storing 0;
   - wifi_init_process's memset of g_ic, storing 0.

   This is review 53's fact, reopened by review 71. **Condition:** the 13 INDEXED rows and the
   escape rows of the g_ic census must be bounded away from +436..+439 (CENSUS-a1222-gic436.md).
2. **When it is non-NULL.** In wifi_init.c, esp_wifi_init runs esp_wifi_init_internal (the memset is
   in its init ioctl), then esp_supplicant_init, which registers the table. esp_wifi_deinit runs
   esp_supplicant_deinit (unregister) and then esp_wifi_deinit_internal. So g_ic+436 is 0 only:
   - inside esp_wifi_init before esp_supplicant_init;
   - inside esp_wifi_deinit after esp_supplicant_deinit;
   - after esp_wifi_deinit.
3. **No profile check runs then.**
   - scan_profile_check's only caller is scan_parse_beacon (fork n80a census). That runs on the Wi-Fi
     task while a scan or connection started through the public API is active.
   - Calls before esp_wifi_init returns are out of domain (a1222-n80 ruling), and so are calls
     concurrent with esp_wifi_deinit (review-71 ruling).
   - After deinit the scan APIs return not-initialised (a1222-n80 ruling).
   - esp_wifi_deinit requires Wi-Fi to be stopped first. wifi_deinit_internal checks this
     (wifi_init.c:208–227, as fork n80a cites), and stopping cancels the scan.

   **Premise for the reviewer:** a beacon received before the stop cannot be profiled after the stop
   returns. The queue drain on stop is not traced here.

So, given the census condition and that premise, every in-domain execution of these four loads reads
a non-NULL table pointer, and the NULL arms are infeasible.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=scan_profile_check $A | grep -A1 -E 'lw\s+a5,436\(s1\)'
grep -n 'esp_supplicant_init\|esp_supplicant_deinit\|esp_wifi_init_internal\|esp_wifi_deinit_internal' \
  $IDF_PATH/components/esp_wifi/src/wifi_init.c
```
