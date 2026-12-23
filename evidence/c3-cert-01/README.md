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
