<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app board rounds: prepared images and runbook (2026-12-21)

The desk pass (`README.md`, "Proposed rounds") left 280 flash and 355 ROM-bound outstanding
bodies with board routes. This prepares rounds 1-4 of that list so the board agent can run them
without design work. Nothing here has run on a board yet.

| Round | Image (`C3_BLE_VHCI`) | Peer | Radio |
|---|---|---|---|
| 1 VHCI sweep | `sweep` | none | none: no enable is ever sent with enable=1 |
| 2 DTM | `dtm` | none | DTM on RF channels 39 (2480 MHz) and 12 (2426 MHz) only: 14 TX tests of 150 ms, -24 dBm |
| 3 advertising, legacy PDUs | `extadv` | none | non-connectable, non-scannable legacy advertising on 37-39, about 5 s in all |
| 3b extended/periodic advertising | `peradv` | none | **do not run before a ruling** (below) |
| 4 connection | `conn-central`, `conn-peripheral` | the other role's peer image | one link, about 25 s per session, 2 sessions; data channels 22-34 (Wi-Fi channel 11's band) never used |

Rounds 5 (lifecycle) and 6 (ROM-override) are not separate images: the sweep ends with
`esp_bt_controller_disable`/`deinit`, and each round is built as `removed-romov` too, which is round 6
for that workload.

## The images

One source, `targets/esp32c3/baseline/main/ble_vhci_rounds.c`, built by
`tools/check-ble-workload.sh` with `C3_BLE_VHCI=<round>`:
- **Domain.** `sdkconfig.defaults` plus `sdkconfig.ble-vhci`: `CONFIG_BT_ENABLED=y` with the default
  host (Bluedroid) linked but never started (coordinator 2026-12-21, BT domain). The app drives the
  controller only through `esp_vhci_host_register_callback`, `esp_vhci_host_check_send_available` and
  `esp_vhci_host_send_packet` (`esp_bt.h`). Linking a host is what makes `bt.c` enable the five ESP
  vendor commands the sweep sends. The script checks the built sdkconfig (Bluedroid, no NimBLE).
- **TX power.** `C3_BLE_TX_DBM` selects the controller's default level (script: -24..0 dBm only). The
  source refuses to compile above 0 dBm, sets every BLE power type to that level at start, reads each
  back (`BLE VALUE tx_power_type<N>`), and fails before sending any command if a readback is above
  0 dBm. Use -24 dBm for DTM and -12 dBm for the rest (both boards on the bench).
- **Addresses.** Fixed static-random test addresses `C3:50:00:00:00:0x`. Round 4 uses low-duty
  directed advertising (`ADV_DIRECT_IND`) to the central's test address and an initiator that names
  only the peripheral's address, so neither board scans, accepts a scan request or connects to
  anything else. No round scans.
- **Keys.** Round 4's LTK, EDIV and Rand are drawn from the central's controller (LE Rand) each
  session, sent to the peripheral over the test link, and never stored or printed. The sweep's
  resolving-list IRKs are fixed patterns (0x5a.., 0xa5..), not any device's keys.
- **Console.** The usual BLE workload markers: `=== BLE diagnostic start ...`, `BLE HCI <step> st=0x..`
  (each command's status, or `ev=0x..` for an awaited event), `BLE VALUE` (deterministic values),
  `BLE INFO` (counts that depend on the air, not compared), `BLE PASS vhci_<round>`, and the
  completion line. `tools/ble-board-pair.py --adv-only --pass-marker vhci_<round>` runs them and
  compares `BLE HCI` lines (`hci_lines_match`) and the `BLE PASS`/`BLE VALUE` lists across images.
  Only statuses are compared: no address, random value or packet count is.

### Build (no board needed)

```sh
. ~/esp/esp-idf/export.sh            # over non-login ssh: put the toolchain on PATH first
python3 -B targets/esp32c3/gen/regen-data.py
for r in sweep extadv peradv conn-central conn-peripheral; do
    C3_BLE_VHCI=$r C3_BLE_TX_DBM=-12 tools/check-ble-workload.sh retail removed removed-romov
done
C3_BLE_VHCI=dtm C3_BLE_TX_DBM=-24 tools/check-ble-workload.sh retail removed removed-romov
# the peer images (retail controller; they repeat their role until reset)
C3_BLE_VHCI=conn-central    C3_BLE_VHCI_PEER=ON C3_BLE_TX_DBM=-12 tools/check-ble-workload.sh retail
C3_BLE_VHCI=conn-peripheral C3_BLE_VHCI_PEER=ON C3_BLE_TX_DBM=-12 tools/check-ble-workload.sh retail
```

Images: `local/ble-check/vhci-<round>[-peer]/<variant>/c3_diagnostic.bin`. Every reconstructed
variant passes the script's audits (link_owners, blob_bytes `--require-no-code`, placement,
archive-out, data_verify, bt_regions, graded_built).

**Coverage shards** (`C3_BLE_COV_SHARDS`, new): the controller's C runs from IRAM, so its coverage is
collected over N images, `<variant>-cov<K>of<N>`, each instrumenting shard K of libbtdm_app.a's
reconstructed sources (`coverage_sources.py libbtdm_app.a@K/N`; romov variants also
`rom-override-bt@K/N`). Shards require `C3_BT_HELD_JSON`, the coordinator's untracked BT held list:
held bodies are left uninstrumented in every shard (`coverage_sources.py held=PATH`), so no round can
record reach for one. Example:

```sh
C3_BLE_VHCI=sweep C3_BLE_TX_DBM=-12 C3_COVERAGE=ON C3_BLE_COV_SHARDS=4 C3_BT_HELD_JSON=<held list> \
    tools/check-ble-workload.sh retail removed removed-romov
```

## Runbook (board agent only)

Bench rules as in the fan-out brief: full 4 MB read-back and verify against the saved image before
and after every round, restore afterwards; C3 TX read back (the images print it); no Wi-Fi is
started by these images; our own boards only; kill by recorded PID.

**Single-board rounds (1, 2, 3).** On the measured board, for each round, retail first:

```sh
python -B tools/ble-board-pair.py --port /dev/serial/by-id/<measured board> --adv-only --pass-marker vhci_sweep \
    --image retail=local/ble-check/vhci-sweep/retail/c3_diagnostic.bin \
    --image removed=local/ble-check/vhci-sweep/removed/c3_diagnostic.bin \
    --image removed-romov=local/ble-check/vhci-sweep/removed-romov/c3_diagnostic.bin \
    --restore <timer app> --output local/ble-board/vhci-sweep-1
```

Pass: every scenario `passed`, `hci_lines_match` and `pass_markers_match` true. Then the coverage
shards (`--image removed-cov1of4=...` and so on, with `--linger 10`) and
`tools/coverage_report.py <shard ELF> <serial log>` per shard.

**Connection round (4).** Two boards. Flash the peer board (after its own read-back)
with the *other* role's peer image and leave it running, then run the measured role on the measured board as
above with `--pass-marker vhci_conn_central` (or `vhci_conn_peripheral`). The peer repeats its role,
so one flash serves every scenario of a role. Then swap: peer gets the other peer image, the measured board the
other role. Restore the peer's as-found image afterwards. Each measured image runs two sessions
(the central's first with LE Create Connection, the second with LE Extended Create Connection).

Per session, in order:
- central: a create-connection to an unused address, cancelled (Connection Complete 0x02); connect;
  after 1 s, Read Remote Version and LE Read Remote Features (the peripheral has already run its own
  feature exchange in the first second); channel-map, RSSI, TX-power, PHY and authenticated-payload
  reads; LE Set Data Length 251; LE Set PHY 2M, coded S8, 1M; LE Connection Update to 50 ms; host
  channel classification also dropping data channels 0-10 (under Wi-Fi channel 1), reads, then back.
  The central's classification keeps data channels 22-34 (2450-2474 MHz, Wi-Fi channel 11, the
  production mesh) out of the connection's map from the start;
- ACL messages (host flow control on) hand the turn to the peripheral: it reads, requests a
  parameter update twice (the central's host rejects the first with 0x3B and accepts the second),
  LE Set PHY 2M and LE Set Data Length 200, then replies DONE;
- the central starts encryption three times: the peripheral's host rejects the first LTK request,
  accepts the second, and the third is a key refresh (pause/resume); both sides set a 1 s
  authenticated payload timeout and idle about 3 s (LE ping); disconnect (0x13).

**Round 3b `peradv`: hold.** Extended advertising with AUX PDUs and periodic advertising runs 8 held
bodies of the advertiser's AUX path (3 of them flash bodies, so their C runs in the `removed` image).
Built for completeness; do not run it until the coordinator rules.

**Held bodies run as ordinary traffic (count only).** Any connection runs 4 held ROM-bound bodies
of the connection-setup and connection-event receive paths. In `retail` and `removed` images they
run from mask ROM; in `removed-romov` our C runs them. The round does not target them, and the
coverage shards never instrument them, but the `removed-romov` connection round needs the
coordinator's ruling before it runs. No other round is known to reach a held body: the sweep and
round 3 never scan, never use extended-scan, periodic-sync or periodic-advertiser-list commands, and
never send the P-256 commands (which drive held ECC code); round 3 uses only non-connectable,
non-scannable legacy PDUs. `tools/test_ble_vhci_rounds.py` guards the opcode set.

## Expected bodies per round

`rounds.json` (from `rounds.py`, regenerate with `python3 -B evidence/c3-snowball-08/libbtdm_app/rounds.py`)
lists, per round, the outstanding bodies from `desk-1.json` the round targets (the handlers of the
commands it sends and the bodies those commands drive) and the rest of its desk routes (incidental),
split into flash (reached in `removed`) and ROM-bound (reached only in `removed-romov`):

| Round | targeted flash | targeted ROM | route flash | route ROM |
|---|---:|---:|---:|---:|
| sweep | 94 | 34 | 34 | 43 |
| dtm | 13 | 11 | 0 | 0 |
| extadv | 22 | 12 | 22 | 25 |
| peradv (held-adjacent) | 17 | 14 | 26 | 23 |
| conn (both roles) | 54 | 146 | 11 | 7 |

480 of the 635 outstanding live bodies appear in some round; the other 155 are controller-core
bodies (scheduler, sleep, NVDS, flash, coex hooks) that every round may reach incidentally, plus
the scanning-side route bodies no round exercises. "Targeted" is the expectation, not a result:
the coverage shards decide.

Not sent, by design: the P-256 commands (held ECC code), the two ESP vendor commands for preferred
peripheral latency and event duration (no public header gives their opcodes), and Espressif's
internal test vendor commands (no-c3-caller).

## A fix found on the way

The reconstructed `bt_controller_txpwr_index_2_level` (reached through `esp_ble_tx_power_get`)
reads `cs_bt_pwr_tbl_idx2lvl_fpga`, a local table in `rf_txpwr.o`. The flash-only controller's data
manifest transcribed it, but the IRAM controller's entry omitted it, so every reconstructed image
that called `esp_ble_tx_power_get` failed to link. No earlier workload called it.
`targets/esp32c3/gen/data-manifest.json` now lists it; `data_verify` passes (185 rows whole, 0 fail)
in the removed sweep image.
