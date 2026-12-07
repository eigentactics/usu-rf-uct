<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 (RV32IMC) target

| Path | What |
|---|---|
| `baseline/` | The diagnostic ESP-IDF project and the reconstructed C: `main/rate_helpers/` (Wi-Fi, PHY, coexistence, most controller bodies, with recovered-layout headers), `main/btdm_flash_helpers/`, `main/ble_mesh_helpers/`, plus the scan-path bodies at `main/*.c` |
| `candidates/` | A few ledger sources kept outside `baseline/` |
| `gen/` | `regen-data.py` writes the retail data objects into `gen/data/` from your SDK (see `gen/README.md`) |
| `timer-app/` | The minimal platform app: boots ESP-IDF with no radio libraries and prints chip identity, uptime and a system-timer cross-check (`timer_check=pass`) |

## Build

```sh
. $IDF_PATH/export.sh                 # ESP-IDF v6.1.1, checked by sdk/fetch-and-verify.sh
targets/esp32c3/gen/regen-data.py
tools/check-wifi-workloads.sh         # builds local/cumulative-check/{retail,removed} and audits them
tools/check-ble-workload.sh           # the BLE controller variants (the flash-only ones do not build at present, docs/ble-workload.md)
```

The diagnostic also has a fenced libnet80211 implementation switch:

```sh
idf.py -C targets/esp32c3/baseline -B local/c3-net80211-retail -D C3_NET80211=retail build
idf.py -C targets/esp32c3/baseline -B local/c3-net80211-c      -D C3_NET80211=c build
idf.py -C targets/esp32c3/baseline -B local/c3-net80211-rust   -D C3_NET80211=rust build
```

`retail` uses the pinned ESP-IDF archive. `c` assembles all 1,222 reconstructed ledger bodies.
`rust` builds `libnet80211_rust.a` from the separately graded Rust object for every available port
and an explicit generated C bridge for the rest. Configuration prints and records the Rust/bridge
counts. Every Rust object must reproduce its receipt hash before the archive is created, and
`audit_c3_net80211.py` rejects wrong final-image owners, missing required weak fallbacks, any
surviving retail section, or Rust panic machinery. Tier 2 builds and audits this Rust selection.

`check-wifi-workloads.sh` with no arguments builds the retail image and the "removed" image
(which leaves the archives marked `out` in `tools/archive-out/archives.json` out of the link
entirely, so the C must supply their bodies), then runs the ownership, placement, data and shadow
audits. With two arguments
(`/dev/serial/by-id/<your-board>` and the interface of a test AP you control) it also runs the
paired workload on a board. The AP identity defaults (`C3_AP_SSID`, `C3_AP_BSSID`,
`C3_SCAN_CHANNEL`) are project test values; override them for your own setup.

The diagnostic firmware prints the beacons it hears as hex. Those logs contain other people's
SSIDs and BSSIDs; keep them out of anything you publish.
