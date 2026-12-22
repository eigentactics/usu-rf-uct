<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp hal_tsf.o desk pass (pp-desk-1, 2026-12-21)

**Scope:** the 61 `ledger/esp32c3.json` entries with archive libpp.a, member `hal_tsf.o` and a
coverage other than whole. This was a desk pass with no hardware. The entries are recorded in
`../dispositions.json`.

## Result

| Class | Bodies | Notes |
|---|---|---|
| no-c3-caller, already recorded (coordinator 2026-12-19) | 58 | Reconfirmed: no outside references, no C3 ROM entry, no ESP-IDF mention |
| no-c3-caller, new (transitive; coordinator 2026-12-21) | 1 | `tsf_hal_set_counter_value`; its only referrer, `tsf_hal_set_time`, is dead |
| disabled-by-esp-idf (coordinator ruling 2026-12-21) | 2 | `hal_set_sta_tbtt_interval`, `hal_set_sta_tbtt_ahead_time`; gated on coexistence |
| Board proposal | 0 | |
| Held (private) | 0 | Nothing here touches the private leads or the BA/ADDBA/RSN paths |

## The two coexistence-gated bodies

Each body has exactly one caller, a live `pm.o` body that is already whole:
- `pm_set_next_tbtt` +0x48 calls `hal_set_sta_tbtt_interval`;
- `pm_update_params` +0x98 calls `hal_set_sta_tbtt_ahead_time`.

Both call arms sit behind the OS-adapter slot `_coex_status_get` (`g_osi_funcs`+400). On the C3
that slot is `coex_status_get_wrapper`, which returns 0 unless software or external coexistence is
compiled in. Neither is compiled in under the default sdkconfig (BT n, external coexistence n).

`hal_set_sta_tbtt_ahead_time` has a second, non-coex trigger: `g_pm`+44/+48 differing from
`g_pm_cfg`+8/+16. The writer census in `dispositions.json` finds no writer that can make them
differ without coexistence. It covers libpp, anchor- and addend-aware, and ROM through
`g_pm_ptr`/`g_pm_cfg_ptr`.

**Open debt:** a full points-to lemma for the `g_pm` interior pointers passed to timer calls
(offsets +180 to +512).

**Ruling.** The coordinator approved these under COORDINATOR-NOTES "2026-12-21 ruling: gates whose
only nonzero source is compiled-out code". The question it settled: the 2026-12-20 wording grants
disabled-by-esp-idf where "the body's only callers are ESP-IDF code compiled out by a non-default
Kconfig". Here the caller is live. Only its gate's
nonzero source, the OS-adapter wrapper's body, is compiled out. The gate is not a runtime
config-field gate: the domain pins `osi_funcs`. Precedents:
- review 46 approved `pm_coex_tbtt_process` 0x7c as infeasible on the same wrapper argument;
- the 2026-12-20 (G) libnet80211 coex-callback dispositions rest on the same Kconfig gate.

**Alternative, kept for reference if coexistence images are ever ruled in domain: board scenario "coex-tbtt".**
- **Image:** the STA image with `CONFIG_BT_ENABLED=y` and NimBLE, which gives
  `CONFIG_ESP_COEX_SW_COEXIST_ENABLE=y` by default. Default power save (`WIFI_PS_MIN_MODEM`).
- **Sequence:** associate to our AP on ch1/ch6. Then start BLE advertising at 0 dBm, so that the
  coexistence status becomes nonzero while the STA dozes. Then stop BLE, so the status changes
  back.
- **Expected chains:**
  - `pm_tbtt_process` → `pm_set_next_tbtt` → `hal_set_sta_tbtt_interval`, once the coexistence
    scheme's overall period differs from `g_pm`+12 (initially 1);
  - `pm_tbtt_process` → `pm_update_params` → `hal_set_sta_tbtt_ahead_time`, on the first TBTT after
    the coexistence status changes. The coexistence path compares `g_pm_cfg`+12 (3500) or +32
    against the value that `pm_update_next_tbtt` stored on the other path (`g_pm_cfg`+8, 3000).
- **Fit:** lane 2 (c3-coex) already builds BLE+Wi-Fi coexistence images.

## Files

- `refscan-61.json`: `../refscan.py` over the 61 names (11 pinned archives).
- `refscan-callers.json`: `../refscan.py` over the two callers, with control `ppTxPkt`.
- `romidf-61.json`: `../romidf_check.py` over the 61 names, with controls `ppRecycleRxPkt` and
  `esp_wifi_statis_dump`.
- `rom-census.txt`: the ROM census from `rom_wdev_slots.py` (comment-free `pp_wdev_funcs` slot
  readers, after review 56's `romslots2_n80.py`) and `rom_ptr_stores.py` (stores through
  `g_pm_ptr`/`g_pm_cfg_ptr`), over `objdump -d` of the esp-rom-elfs 20260528 C3 rev0/rev3/rev101
  ELFs. Each has a positive control. The listings themselves are not shipped.

**Regenerate:**

```sh
export IDF_PATH=~/esp/esp-idf
# put riscv32-esp-elf on PATH, then:
python3 ../refscan.py refscan-61.json NAMES...
python3 ../romidf_check.py romidf-61.json NAMES...
riscv32-esp-elf-objdump -d ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf > /tmp/rom3.dis
python3 rom_wdev_slots.py /tmp/rom3.dis 616 620
python3 rom_ptr_stores.py /tmp/rom3.dis -1800 12,15,44,48
python3 rom_ptr_stores.py /tmp/rom3.dis -1804 8,12,16,32
```
