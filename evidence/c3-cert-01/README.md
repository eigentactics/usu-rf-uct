<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 cert-test reach 01: libbtbb.a's last three bodies

**Image configuration: non-default Kconfig.** Every image in this round sets
`CONFIG_ESP_PHY_ENABLE_CERT_TEST=y`. The baseline `sdkconfig.defaults` already does, and the
build script checks it in the built sdkconfig. That option links `librftest.a` and `libbttestmode.a`.
A non-default-Kconfig image is acceptable for reach, as ROM-override images are (coordinator,
2026-12-23).

Snowball 01 left three libbtbb bodies as `cert-test-only` (`evidence/c3-snowball-01/dispositions.json`):
`bt_bb_v2_version`, `force_coex_timer0_wifi_pti_v2` and `force_coex_timer0_wifi_v2`. Their only
callers are in `libbttestmode.a`, which only a cert-test build links. This round reaches all three on
a board. With them, every libbtbb body that has a caller in some C3 configuration is `whole`:
22 `whole`, plus the 13 `no-c3-caller` bodies (dead code) of snowball 01.

| Body | Caller (traced, attributable `jal`) | Chain from the workload |
|---|---|---|
| `force_coex_timer0_wifi_v2` | `bt_testmode_init` | `esp_phy_rftest_init` → `rftest_init` → `bt_testmode_init` |
| `force_coex_timer0_wifi_pti_v2` | `bt_testmode_init` | the same, argument 0 |
| `bt_bb_v2_version` | `bt_version_print` | `rftest_init` → `rf_version_print` → `bt_version_print` |

Every call on these chains is unconditional.

`bt_bb_v2_version` was snowball 01's negative control. The normal BLE controller passes 0 to
`bt_bb_v2_init_cmplx`, and its slot stayed empty there. Here it fills from the cert-test caller.
`bt_testmode_init` also calls `bt_bb_v2_init_cmplx(0)`, which does not reach `bt_bb_v2_version`.

## Workload: `C3_CERT_LOCAL=ON` (new, opt-in)

`targets/esp32c3/baseline/main/ble_cert_local.c` runs the start-up of ESP-IDF's
`examples/phy/cert_test`, without its console:

```c
esp_wifi_power_domain_on(); esp_phy_rftest_config(1); esp_phy_rftest_init();
```

It then sets the PHY's maximum Wi-Fi TX power to 40, in 0.25 dBm units, so 10 dBm. This is
`phy_set_most_tpw`, the setter behind `esp_wifi_set_max_tx_power`. The workload reads the value
back, idles 3 s, reads it back again, and fails on anything above 40.

**Radio:** the workload issues no cert-test TX command: no packets, tone or continuous TX. The BT
controller and Wi-Fi are never started. The only emission is the PHY calibration inside
`rftest_init` (`phy_init`), as at any radio start-up. The BLE Kconfig TX level is 0 dBm, as in every
BLE workload image, and is checked in the sdkconfig.

```sh
. ~/esp/esp-idf/export.sh
sdk/fetch-and-verify.sh && python3 targets/esp32c3/gen/regen-data.py
export C3_BLE_ADV_ONLY=ON C3_CERT_LOCAL=ON
tools/check-ble-workload.sh retail removed                      # retail + removed-plain
python3 -B tools/wrap_trace.py --elf <removed-plain>/c3_diagnostic.elf --archive libbtbb.a --archive libphy.a \
    --stems <source stems of the 36 cert-test-only candidates> --first-caller --out <wrap dir>
C3_WRAP_TRACE_DIR=<wrap dir> tools/check-ble-workload.sh removed  # removed-traced
python -B tools/ble-board-pair.py --port /dev/serial/by-id/<board> --adv-only --pass-marker cert_local \
    --no-restore --image retail=... --image removed-plain=... --image removed-traced=... --output local/...
python3 -B tools/wrap_trace_report.py <traced elf> <traced serial log> <wrap dir>/wrapped.json \
    --output coverage.json --tail-chains
python3 -B tools/reach_receipts.py promote --fixture c3-cert-01 --archive libbtbb.a --date 2026-12-23 --label c3-cert-01
```

The board's own partition table had no app at 0x10000, so the project's bootloader and partition
table were flashed once before the round. The board's as-found flash was saved first, and the full
4 MB image is restored afterwards and verified by read-back.

## Audits (`audits-and-limits.json`)

Both reconstructed images, plain and traced, pass the same audits:
- link owners: 222 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 retail radio code bytes;
- every `out` archive is out of the link, libbtbb.a and libphy.a among them;
- `librftest.a` and `libbttestmode.a` (`not-pursued`) link as edited archives. Every linked body
  comes from the C. 41,768 bytes of retail librftest data and bss remain, with no code and no
  rodata;
- placement, data-verify, bt-regions and graded-built: PASS, with 0 findings.

## Board round `kconfig-cert-test-init-trace-20261223T170433`

One ESP32-C3 SuperMini (rev v0.4), three images in order: retail, removed-plain, removed-traced
(`--first-caller` slots).

| Image | Outcome | Steps | PHY max TX read-back |
|---|---|---|---|
| retail | passed | power_domain_on, rftest_config, rftest_init, tx_rule_init, tx_rule_idle, cert_local | 40, 40 |
| removed-plain | passed | the same | 40, 40 |
| removed-traced | passed | the same | 40, 40 |

The step lists and value lines match (`pass_markers_match`). The retail and removed-plain console
output after boot is identical apart from the variant name. That includes the PHY and libbtbb
version lines, which `bt_bb_v2_version` produces.

Trace: 6 wrapped, 6 linked, 5 seen, all 5 attributable by a plain `jal`, and no traced body reads
t0-t6 on entry. Besides the three libbtbb bodies, two libphy `cert-test-only` bodies were reached:
`phy_set_freq` ← `phy_2480m_opt` and `phy_version_print` ← `rf_version_print`. They are kept for
the libphy batch and not promoted here. `phy_11p_set` was linked and wrapped but not entered.

The round directory has the reduced `run.json` (image SHA-256s, workload flags including the
Kconfig), `outcome.json`, and `coverage.json` (`wrap_trace_report.py --tail-chains`, with the
traced ELF's SHA-256).

## Ledger

`bt_bb_v2_version`, `force_coex_timer0_wifi_pti_v2` and `force_coex_timer0_wifi_v2` go from
`candidate` to `whole`, each with a trace receipt in `tools/reach-receipts/`. Their workload id
names the cert-test Kconfig. Grades, sources and strength are unchanged.

## Time

Census and plan: about 25 min, from retail relocations. Workload option: about 15 min. Builds:
about 6 min for retail and removed, and about 3 min for traced. Board round: 1.5 min. Reduction,
receipts and README: about 20 min.

# Part 2: libphy's 33 `cert-test-only` bodies

The same image and workload, with two opt-in steps (`C3_CERT_STEPS`) and a separate power-check
reference image. Every image is the non-default `CONFIG_ESP_PHY_ENABLE_CERT_TEST=y` build.

| Outcome | Bodies |
|---|---|
| `whole`, trace receipt from the init or RX round | 5: `phy_set_freq`, `phy_version_print`, `RFChannelSel`, `tx_pwctrl_background`, `ram_tx_pwctrl_background` |
| `no-c3-caller` (dead code): only roots are the factory-ATE entries | 24 |
| `rig-gap`: reached only from the cert TX command, whose power this rig cannot verify | 2: `phy_set_rate`, `target_power_backoff` |
| left `cert-test-only` (`candidate`) | 2: `phy_11p_set`, `rom_phy_freq_mem_backup` |

The dispositions are in `evidence/c3-snowball-08/libphy/dispositions-supersede-cert01.json`, with
coordinator rulings of 2026-12-23. That file also gives the reason for each body left out.

## Census

`tools/caller_census.py --archive libphy.a` (also librftest.a and libbttestmode.a, kept out of the
tree under `local/`) plus a relocation call graph forward from every entry point in
`esp_phy_cert_test.h`.
- **Init** (`esp_phy_rftest_init`) reaches `phy_set_freq` (via `phy_2480m_opt`) and
  `phy_version_print` (via `rf_version_print`).
- **Wi-Fi RX** (`esp_phy_wifi_rx`) reaches `RFChannelSel`, `tx_pwctrl_background` and
  `ram_tx_pwctrl_background`, through `rftest_set_chan`.
- **Wi-Fi TX** (`esp_phy_wifi_tx`) is the only route to `phy_set_rate` and
  `target_power_backoff`.
- **The other 24** are reachable only from `run_rftest_case` or `esp_en_retest`, or from the
  unreferenced `get_rx_tone_pwr`. These are headerless exports on the baseline CMake
  `rftest_ate_only` list, used only by Espressif's factory ATE firmware. No ESP-IDF v6.1.1 source
  or example and no pinned archive calls them. The ESP-IDF word matches for some of the 24 are other
  chips' ROM linker scripts, or the 802.15.4 debug component of the `ieee802154_cli` and `ot_rcp`
  examples, which do not build for the ESP32-C3.

## RX round `kconfig-cert-test-rx-trace-20261223T172841`

`C3_CERT_STEPS=rx`: after init, the workload runs `esp_phy_test_start_stop(3)`, then
`esp_phy_wifi_rx(1, PHY_RATE_1M)` in a task at the example's priority 2 for 3 s, then cmdstop.
This is receive-only. The RX counts the firmware prints are not kept.

Retail, removed-plain and removed-traced all passed with identical steps and values. The PHY max TX
read-back was 40 qdBm at init, after RX and at idle. The audits are as in part 1:
- 249 linked ledger bodies, 0 retail-owned;
- 0 retail radio code bytes;
- graded-built PASS.

Trace: 6 wrapped, 5 seen, all 5 attributable:
- `RFChannelSel` and `tx_pwctrl_background` ← `rftest_set_chan` (`jal`);
- `ram_tx_pwctrl_background` ← `tx_pwctrl_background`, by tail jump (`--tail-chains`);
- `phy_set_freq` and `phy_version_print`, as in part 1.

`phy_11p_set` was linked and wrapped but not entered. `chip_v7_set_chan` calls it only when a
PHY-parameter byte that no cert-test entry sets is non-zero.

## Wi-Fi TX: the power check failed to observe the burst (`tx-power-check.json`)

The coordinator allowed one bounded burst per image only with an on-air power check against a
10 dBm esp_wifi reference, read count-only on our own card. The burst was esp_phy_wifi_tx on ch1 at
1 Mbps with backoff 48 (0.25 dB units). The 1 Mbps target is 80 qdBm, which is 20 dBm
(`CONFIG_ESP_PHY_MAX_TX_POWER=20`, capped at 0x50 in `phy_init_data`). 20 dBm − 12 dB = **8 dBm**.

- **Session A** (retail, tx_num 10). The analyzer first reported 20 matching frames, 13 dB below
  the reference, and this was read as an overshoot of the 10-packet limit. **Both readings are
  withdrawn.**
  - The analyzer then grouped matching frames up to 1 s apart into one burst.
  - Session B showed that the card does not see our test frames at all.
  - So these 20 frames are unattributable, and were probably another 1 Mbps sender.
- **Session B** (retail, tx_num 5): the board's own probe requests were received at −40 dBm, but
  there were 0 matching frames among 4,570. The check stopped there. Removed-plain and
  removed-traced never transmitted.

Two cert TX bursts ran, both from the retail image. Their on-air level is **unverified**: 8 dBm by
arithmetic, with a firmware PHY max read-back of 40 qdBm. Following the ruling, `phy_set_rate` and
`target_power_backoff` are `rig-gap`, and this lane runs no more cert TX. `tools/cert_tx_rssi.py`
now splits bursts at gaps over 0.1 s and records each burst's duration. Its test includes the
sparse-frame case that misled session A.

The power check used:
- `C3_CERT_STEPS=ref`: a retail-only image that does three active scans of channel 1 at
  `esp_wifi_set_max_tx_power(40)`, read back;
- `tools/cert_tx_rssi.py`: counts and levels only, from a monitor-mode stream on our own card;
  frames and addresses are not stored.

# Part 3: librftest.a (218) and libbttestmode.a (217)

| | librftest | libbttestmode |
|---|---:|---:|
| `whole`, trace receipt from the cfg+RX round | 47 | 25 |
| `no-c3-caller` (dead code) | 146 | 181 |
| `superseded-by-esp-idf` (dead code) | 2 | 0 |
| `rig-gap`, reached only from cert TX commands | 16 | 11 |
| left `candidate` | 7 | 0 |

The dispositions are in `dispositions/dispositions-librftest.json` and
`dispositions/dispositions-libbttestmode.json`, under the coordinator rulings of 2026-12-23. Each
body lists its census callers and roots.

## Census and classes

Census for both archives: `tools/caller_census.py`, run over every pinned C3 archive, ESP-IDF
v6.1.1 `components/` and `examples/`, and the C3 ROM scripts and ELFs. Then a relocation call graph
run forward from every `esp_phy_cert_test.h` entry point sorts each body into one class.

**Reached on a no-TX path** (init, configuration, Wi-Fi RX, BLE RX): 53 + 25 bodies. 72 were
entered; see the round below.

**TX-only:** 16 + 11. These are reachable only from `esp_phy_wifi_tx`, `esp_phy_ble_tx` or the
tone commands. They take `rig-gap`, because cert TX needs a power read-back this rig cannot give
(part 2).

**Unreached:** 149 + 181. Their roots are:
- the factory-ATE dispatchers `run_rftest_case` and `run_bt_testmode_case`;
- other ATE entries: `esp_en_retest`, `crystal_test`, `esp_wr_cal_data`;
- unreferenced headerless functions, such as the BT test-mode handlers `rw_bt_v9_tx`/`_rx`;
- or no caller at all.

None of these roots has an ESP-IDF reference or a C3 ROM name, and no unreached body is referenced
from a data section. Exceptions:
- `esp_crc8` is ROM-bound. `esp32c3.rom.api.ld` provides it, and the ROM ELFs carry it. It stays a
  candidate.
- `phy_enter_critical` and `phy_exit_critical` are *weak* in librftest `wifi.o`. ESP-IDF's
  `phy_init.c` defines both strongly in every build that links esp_phy, so they are
  `superseded-by-esp-idf`.
- `wifi_init`, `cpu_reset`, `erase_flash` and `timer_stop` have ESP-IDF word matches, but none is a
  reference: an object name in `esp_wifi/linker.lf`, or register and struct field names. They stay
  in the dead set, and each record notes why.

## Round `kconfig-cert-test-cfgrxble-trace-20261223T181451` (and `...-rxble-trace-20261223T180816`)

`C3_CERT_STEPS="cfg;rx;blerx"` runs these steps after init:
1. `esp_phy_tx_contin_en(false)` and `esp_phy_cbw40m_en(false)`. These are configuration calls
   that transmit nothing.
2. Wi-Fi RX on ch1 for 3 s, then cmdstop.
3. BLE RX, `esp_phy_ble_rx(1, 0x71764129, 1M)`, the example's defaults, for 3 s, then cmdstop.
4. `esp_phy_get_rx_result()`. Its values are not printed.

The PHY max TX read-back is 40 qdBm after every step. Retail, removed-plain and removed-traced all
passed, with identical steps and values. Audits: 277 linked ledger bodies, 0 retail-owned, 0 retail
radio code bytes, graded-built PASS. The earlier `rxble` round, without `cfg`, passed the same way
and entered 67.

**Wrap trace instead of C3_COVERAGE.** 129 of the 435 bodies are coverage-unsafe pass-throughs
(`tools/coverage_unsafe.py`). Every reconstructed body is its own object, so `--wrap` sees every
cross-object call. Results:
- 77 wrapped, 77 linked, 72 seen, all attributable;
- 5 entered by a tail jump, attributed under `--tail-chains`;
- no traced body reads t0-t6 on entry.

Callers that are cert-test entry points (`esp_phy_rftest_init`, `esp_phy_wifi_rx`, ...) are called
by the workload. That is the public-API pattern of ESP-IDF's `examples/phy/cert_test`.

**Negative control.** No `no-c3-caller` or `rig-gap` body of either archive was linked or entered in
either round, so the census's "no cert-test path" is consistent with the board images.

**Not entered** (they stay candidates): `HT40LenAddrGet`, `init_param_read`, `remove_head_newline`,
`spi_flash_attach`, `spi_flash_op`, and `phy_11p_set` (libphy). Their branches are not taken on
these paths. `esp_phy_getstopcmd` is entered, through `GetStopCmd`, but cannot be traced (see
below).

**A wrap-trace fault, found and fixed.** The first traced image of the `rxble` round faulted with
MEPC 0 inside `do_rx_poll` → `GetStopCmd`:
- `GetStopCmd` calls `esp_phy_getstopcmd` through a *weak* reference.
- `--wrap` rewrote that reference to `__wrap_esp_phy_getstopcmd`, but a weak reference does not pull
  the trampoline object out of the component archive, so it resolved to 0.
- The image crash-looped in Wi-Fi RX, with no TX, until I reflashed the plain image.

`tools/wrap_trace.py --weak-refs-from BUILD_DIR` now skips names that the prior build's objects
reference only weakly, and has a test. Both reported rounds use it.
