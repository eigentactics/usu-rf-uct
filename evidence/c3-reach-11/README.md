<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 11: Wi-Fi light sleep, with the console on UART0

This round runs the station through Wi-Fi light sleep, which is the power-management path of
`libpp` (`pm.o`, `hal_pwr.o`, `hal_tsf.o`). The workload is the `C3_LIGHT_SLEEP` phase of
`tools/leaf-campaign/reach_workloads.c`:
1. Minimum modem power save.
2. Four explicit light sleeps of 500 ms with a timer wake, each while associated.
3. 8 s of automatic light sleep (`esp_pm_configure`, tickless idle) while the host sends traffic.
4. Light sleep off, then 200 uplink frames, then power save off.

The board was a C3 SuperMini capped at 10 dBm, against the host test AP on channel 1 at 0 dBm.

## Why the console is on UART0

The C3's USB-Serial-JTAG does not survive light sleep (`SOC_USB_SERIAL_JTAG_SUPPORT_LIGHT_SLEEP` is
false). On USB alone, lines were lost during sleep, and in later rounds the link never came back, so
a hang and a dead link could not be told apart. Those rounds are not published.

These rounds were built with `C3_UART_CONSOLE=ON`: UART0 is the primary console, USB-Serial-JTAG the
secondary, in both images (checked in each built sdkconfig). A UART adapter wired to the board's
GPIO21 and GPIO20, and to ground only, read the console (`C3_CONSOLE_PORT`). Flashing stayed on USB.

Before the comparison over UART was trusted, the console was checked on each image
(`audits-and-parity.json`, `console_check`). UART carried every `CAND` line that an earlier USB-only
round of the same workload carried. It also carried the one line USB lost during a sleep window.
That USB-only round ran on another C3 and is not published.

## Rounds

The retail image ran first in each round, then the archive-out source image, with the same workload.
Each image booted once in every round.

| Round | Source image | Outcome | `CAND` lines |
|---|---|---|---|
| parity | archive-out, uninstrumented | both passed | 82 of 82 match |
| coverage (`light-sleep-20261207T034231/`) | `C3_COVERAGE` on libpp, libphy, libcoexist, libcore | both passed | 82 of 82 match |
| trace | `--wrap` trampolines (`tools/wrap_trace.py`) | both passed | 82 of 82 match |

The published file records the 82-line match for the parity and trace rounds and the light-sleep
lines for the parity round; the coverage round's match and the other rounds' light-sleep results
are from the unpublished serial logs. In every round, both images gave the same light-sleep results:
- all four explicit sleeps returned 0 with wake cause 10;
- the station stayed associated after explicit and after automatic light sleep;
- automatic light sleep enabled and disabled cleanly;
- 200 uplink frames went out afterwards.

## Instrumentation

The coverage build left out naked bodies and every body `tools/coverage_unsafe.py` flags, most of
`pm.o` among them. None of the bodies reached here is flagged, so this round has no
instrumented-despite-flag list.

The trace round wrapped the candidates of libpp, libphy, libcoexist and libcore that the coverage
build left out and that are still candidates. 58 trampolines were generated (57 candidates and the
negative control `phy_11p_set`) and the board reported 57 linked, so one of the 58 was not in the
image; `audits-and-parity.json` does not say which. Its results:
- **Entries.** Three bodies were entered, all as tail entries: `pm_sleep`, `pm_rx_data_process` and
  `rom1_txpwr_cal_track`. In each case the return address follows a call to a different function
  (`pm_wake_done`, `pm_on_data_rx` and `rom_wifi_track_tx_power`), which then jumped into the body.
  None had an attributable caller, so none counts.
- **Control.** The control's slot stayed empty. If the control's trampoline was the one not
  linked, that shows nothing; the record does not settle it (in c3-reach-08 and c3-reach-09 every
  generated trampoline was linked, so their controls were armed).
- **Registers.** No wrapped retail body reads a temporary register on entry (57 scanned).

Most of `pm.o` calls itself from inside its own object, and `--wrap` cannot see calls inside an
object. Those bodies stay candidates under this route.

## Images and audits

The images were built by `tools/check-wifi-workloads.sh` (`C3_REACH_WORKLOADS`, `C3_LIGHT_SLEEP`,
`C3_UART_CONSOLE`) from branch `claude/c3-reach` at 86824a5a, with the tool changes of e841af00 and bd2f3325. The coverage, parity and trace builds
alike (`audits-and-parity.json`):
- 1,604 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail Wi-Fi code;
- every retail radio archive out of the link;
- graded-built, shadow and data audits: 0 findings.

The shadow audit now leaves out symbols the linker script assigns. The UART console moved
`__global_pointer$` next to one of our objects, and the audit had attributed it by address.

## Result

6 candidates got a first caller from the light-sleep path and become whole:
- `hal_tsf.o`: `hal_is_sta_tsf_active`, `hal_get_time_to_sta_next_tbtt` and
  `hal_set_sta_light_sleep_wake_ahead_time`;
- `if_hwctrl.o`: `ic_is_sta_tsf_active` and `ic_update_light_sleep_wake_ahead_time`, called from
  ESP-IDF's sleep code through `esp_wifi_internal_*`;
- `coexist_api.o`: `coex_wifi_register_update_lpclk_callback`, registered at `esp_wifi_init` once
  power management is enabled.

`offchan_in_progress` in `lmac.o` was also reached. Its name is shared with another ledger body, so
it is not credited. libpp goes from 456 to 461 whole, libcoexist from 33 to 34, and the C3 total
from 2,277 to 2,283.
