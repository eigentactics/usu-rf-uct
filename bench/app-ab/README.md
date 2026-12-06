<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# App A/B: an ordinary ESP-IDF app on retail and on our Wi-Fi stack

`build.sh` builds any ESP-IDF app twice: **retail** (the pinned Espressif blobs) and **ours**
(the reconstructed C, with the retail bodies removed from the archives). `run_ab.py` then runs
both images alternately on one rig board against the rig's test AP and compares them.

## Build

```sh
source ~/esp/esp-idf/export.sh
C3_APP_SDKCONFIG=local/app-ab/v6a.sdkconfig \
  bench/app-ab/build.sh bench/app-ab/apps/http-station local/app-ab/http-station
```

How it works:
- The app's own top-level `CMakeLists.txt` is not used. `build.sh` generates a wrapper project
  in `OUT_DIR/project`: `targets/esp32c3/baseline/CMakeLists.txt` with its relative paths made absolute, plus
  `ours.cmake`, with the app's `main/` (and `components/`) symlinked in.
- Both images build from that one wrapper and differ only in the Wi-Fi variant flags that
  `check-wifi-workloads.sh` passes for `retail` and `removed`:
  - `C3_RATE_HELPERS` = the integration registry;
  - `C3_GETTER_PILOT=removed`, the queue wrappers and the bulk scan API;
  - the free/clear BSS sources;
  - `C3_SUPPORT_DIR=targets/esp32c3/baseline/main`, so `integration.cmake` finds `rate_helpers/` while the
    app owns `main`.
- The diagnostic's probes are off in both images: `C3_RATE_PROBE=OFF`, so there is no
  `-finstrument-functions`, and there is no coverage.
- `ours.cmake` adds the scan-queue sources that `targets/esp32c3/baseline/main/CMakeLists.txt` adds to the
  diagnostic.
- The sdkconfig is three layers, identical for both images:
  1. `sdkconfig.base` (console, flash, the project partition table, no PHY calibration storage);
  2. the app's `sdkconfig.defaults`;
  3. `C3_APP_SDKCONFIG` (rig SSID and PSK, a TX power cap, ...).
- The ELF keeps the name `c3_diagnostic.elf`, so the project's audit tools run unchanged.

Proof that "ours" runs no retail Wi-Fi code (both checks run on every build, and the build fails otherwise):
- `link_owners.py OUT/ours`: every linked ledger function comes from libmain (0 retail-owned).
- `blob_bytes.py OUT/ours --require-no-wifi-code`: walks every input section in the linker map
  and counts the bytes each prebuilt archive contributes. The Wi-Fi, PHY and coex archives must
  contribute **0 code bytes**. Some retail data remains: rodata, data and bss from libnet80211,
  libphy and libespnow (about 4.5 KB, listed per archive).

Measured on $BUILD_HOST (32 cores, no ccache), app `http-station`:

| Build | retail | ours |
|---|---|---|
| clean | 15.6 s | 29.2 s (5,517 extra C files in libmain) |
| no-op | 0.7 s | 0.8 s |
| one app source file touched | 1.9 s | 5.1 s |
| sdkconfig change (full rebuild in the same dir) | 14.9 s | 25.1 s |

The `.bin` is 880 KB retail and 922 KB ours.

## Run

`run_ab.py` runs on the rig host with the rig's python, which has pyserial and esptool. It
takes the same advisory locks as `capture-passive-pair.py` and the boardq runner. Mark the rig
`down` first so the runner leaves it alone.

```sh
. ~/.local/share/c3-boardq/rigs/v6a/psk.env        # C3_AP_PSK
$RIG_PYTHON -B bench/app-ab/run_ab.py --port /dev/serial/by-id/<your-board> \
  --interface wlp12s0 --channel 6 --ssid usu-test --bssid 02:43:33:56:6a:01 \
  --image retail=OUT/retail/c3_diagnostic.bin --image ours=OUT/ours/c3_diagnostic.bin \
  --rounds 2 --security wpa2 sae --output local/app-ab/runs/NAME
python3 -B bench/app-ab/report.py local/app-ab/runs/NAME
```

- **AP power:** by default (`--ap-tx-power rig`), `run_ab.py` looks up the boardq rig whose AP
  interface is `--interface` in `$BOARDQ_HOME/rigs.json`. It fixes the card at that rig's
  `ap_tx_power_dbm` (`iw phy … txpower fixed`, restored to `auto` afterwards), records it in
  `summary.json` (`ap_tx_power`), and fails closed:
  - the run aborts if `iw` fails, or if the reported power differs from the request by more than
    0.5 dB;
  - an interface that is no rig's aborts unless `--ap-tx-power N` or `none` is given;
  - a rig without the field leaves the card at its default, and the summary says so.

  Before 2026-12-03, `run_ab.py` ignored `ap_tx_power_dbm`, so app-ab APs ran at the card's
  default (the AR9271s report 20–30 dBm) and were heard across the lab. See
  [rig-linkq-01](../fixtures/rig-linkq-01/README.md).
- **`--after-load-line REGEX`** (with `--after-load-s`, default 15): keep recording serial after
  the load until a matching line arrives. For example, `'^PWR '` captures ps-station's power
  report for the load window.
- **AP:** an nmcli AP like `capture-passive-pair.py`'s (cloned BSSID, channel, `band bg`,
  CCMP), but with `ipv4.method shared`, so NetworkManager's dnsmasq serves DHCP on 10.42.0.0/24.
  - WPA2-PSK uses `pmf disable`, as the rig does.
  - WPA3-SAE uses `key-mgmt sae` and `pmf required`. The mt7921e on $BUILD_HOST supports this, and
    the board reports `authmode=6` (WPA3_PSK).
  - One image serves both modes: the threshold is WPA2 and `sae_pwe_h2e` is BOTH.
- **Each run:**
  1. erase NVS (0x9000+0x6000), so neither image reads the other's Wi-Fi state;
  2. flash the app at 0x10000;
  3. read serial until `APP ip=`;
  4. run the load (defaults: 200 × `/hello`, 20 × 256 KiB `/blob`, 50 × 4 KiB `/echo`), with
     every request on a new TCP connection and every byte verified;
  5. record `iw station dump`, `ethtool -S` and mac80211 debugfs (`sudo -n`) before and after
     the load;
  6. with `--stats after`, `GET /stats`, which makes the board print `esp_wifi_statis_dump()`.
- **Order:** images alternate in the order given, within each security mode.
- **After the run:** the board is left on the last image. Restore it with
  `capture-passive-pair.py --restore-only`.

## First results (2026-11-28, rig v6a, channel 6)

Evidence: `evidence/app-ab-01/`, one directory per session, holding `report.md`,
per-run `run.json` and serial logs, and AP driver counters.
- **Functional parity:** every request in every run succeeded, and every byte matched: 8 runs
  in `ab1` plus 6 diagnostic runs. There were no disconnects, resets or panics, and both images
  associate over WPA2-PSK and WPA3-SAE.
- **Performance gap:** ours is consistently and substantially slower. The gap is far beyond
  round-to-round noise.

`ab1`: 2 rounds × 2 security modes, alternating retail, ours, retail, ours. Load: 200 × /hello,
20 × 256 KiB /blob, 50 × 4 KiB /echo. TX power 20 dBm, power save at the default (min modem).
Two runs per cell are shown as "a / b".

| security | image | hello p50 ms | hello p90 ms | blob KiB/s (median of run) | echo p50 ms | AP `rx_dropped` |
|---|---|---|---|---|---|---|
| WPA2 | retail | 26.8 / 27.0 | 42.4 / 37.0 | 332 / 344 | 41.8 / 41.3 | 2,335 / 2,035 |
| WPA2 | ours | 45.9 / 45.5 | 71.4 / 71.0 | 106 / 131 | 108 / 93 | 17,271 / 13,963 |
| SAE | retail | 27.6 / 27.1 | 38.6 / 36.7 | 340 / 329 | 42.6 / 43.4 | 2,091 / 2,200 |
| SAE | ours | 44.4 / 45.1 | 68.8 / 67.2 | 139 / 125 | 94.0 / 87.8 | 12,839 / 13,749 |

Controls, one round each:

| control | image | hello p50 ms | blob KiB/s | echo p50 ms | AP `rx_dropped` |
|---|---|---|---|---|---|
| power save off (`psnone1`) | retail | 26.3 | 365 | 42.2 | 2,106 |
| power save off | ours | 45.6 | 104 | 119 | 23,488 |
| TX power 10 dBm (`tx10`) | retail | 26.8 | 319 | 43.7 | 2,243 |
| TX power 10 dBm | ours | 42.0 | 183 | 72.2 | 6,539 |

**What the counters show.** These come from the 5 × 256 KiB load (`stats4`). On the board,
`esp_wifi_statis_dump` reports the LMAC TX attempts on the BE queue and the HMAC `sta_tx`
frames. The AP figures are deltas of the mt7921e/mac80211 `ethtool -S` counters.

| | retail | ours |
|---|---|---|
| board HMAC frames sent | 1,155 | 1,100 |
| board LMAC TX attempts (BE) | 1,677 (1.45 per frame) | 3,050 (2.77 per frame) |
| board RTS sent | 343 | 1,045 |
| AP MPDUs received from the board (`rx_fragments`) | 1,577 | 2,300 |
| AP MPDUs dropped as redundant (`rx_dropped`) | 425 | 1,203 |
| AP `rx_duplicates` | 0 | 0 |
| A-MPDUs received by the AP | 728 | 520 |
| board TX rate seen by the AP | MCS3–4 | MCS7 short GI, every run |

At 10 dBm (`tx10`, full load) the ratio is the same: 16,778 LMAC attempts for 6,028 frames
(2.78 per frame) in ours, against 9,496 for 6,243 (1.52) in retail.

**Interpretation.** It is not yet localized.
- The AP receives ours' frames, so they are not RF-corrupted. It then discards most of them:
  they arrive inside a BlockAck session, after the AP already has them.
- So ours retransmits MPDUs that the AP has already acknowledged, and its rate control never
  backs off from MCS7 short GI.
- Both point at TX-completion, BlockAck-bitmap or rate-control feedback handling in the
  reconstructed lmac/pp path. They do not point at power save (unchanged with PS off) or at the
  SuperMini USB RF problem (unchanged in ratio at 10 dBm).
- Next step: hybrid bisection, with retail pp TX-completion members against C, using this app
  as the oracle. The per-frame LMAC attempt count is a cheap, sharp metric for it.

**Side observations:**
- With `--stats both`, the first new connection about 0.5 s after the blob loop sometimes timed
  out (20 s) on **both** images (`stats1` to `stats3`). The normal load, with no idle gap, never
  did. It is not an A/B difference, and its cause is unknown.
- `esp_wifi_statis_dump`'s power-save `bcndly` column holds implausible values in both images
  after a load. Before any load it read 63 in retail and 0x80000043 in ours. The column is
  unreliable as a comparison.

## Hybrid A/B: bisecting a difference to retail bodies

`hybrid.py` builds a diagnostic image from a `build.sh` output in which chosen libpp.a and
libnet80211.a members, or single ledger functions, keep their **retail** code and everything else
stays C. Hybrids are diagnostic only and never ship.

```sh
python3 -B bench/app-ab/hybrid.py OUT --name pp-all --keep-archive pp
python3 -B bench/app-ab/hybrid.py OUT --name lmac --keep pp:lmac.o pp:hal_mac_tx.o
python3 -B bench/app-ab/hybrid.py OUT --name cal --keep-function ppCalTxAMPDULength
python3 -B bench/app-ab/hybrid.py OUT --name rest --keep-archive pp --except pp:pp.o
```

- **Code:** a kept member stays whole in the edited archive (`C3_PP_KEEP_RETAIL_MEMBERS`,
  `C3_KEEP_RETAIL_MEMBERS`; single bodies via `..._FUNCTIONS`), and every C source defining one
  of its global functions is dropped (`C3_DROP_SOURCES`).
- **Data:** retail code reaches its own globals through section anchors (`.LANCHOR`), not the
  symbol, so the retail definition must be the only copy. C sources defining a kept member's
  global data stay in the build with those symbols weak (`#pragma weak` via `-include`,
  `C3_HYBRID_WEAK_SOURCES`); the retail definitions win and the C links to them. C-only globals
  in those sources (retail statics) are listed in `hybrid.json` as possibly split state.
  (`--weaken-data` does the opposite and splits state: pp-all then never got an IP.)
- **Imports:** symbols the kept code imports, weak references included (`wifi_assert`), are forced
  from libmain with `-u` link items (`C3_HYBRID_UNDEFINED`).
- **Audit (every build):** the retail-owned ledger bodies must be exactly the kept ones that are
  linked, and every retail Wi-Fi code byte must come from a kept member or kept function's
  section. The result and the image hash go to `OUT/hybrid/NAME/hybrid.json`.
- `build.sh` copies `targets/esp32c3/baseline/CMakeLists.txt` into the wrapper project; `hybrid.py` refuses a stale
  copy. Rerun `build.sh` after changing it.

`txstats.py SESSION` turns a `run_ab.py --stats after` session into the bisection metric: LMAC
BE TX attempts per HMAC frame, RTS, blob throughput and AP drops per run and per image. Use a
short load (`--hello 0 --blob 5 --echo 0`) and always include retail and ours in each batch:
ours alternates between two failure modes from run to run, so one run proves little.

`build.sh` takes `C3_APP_DEFINES` for diagnostic ours variants, for example
`C3_WIFI_IRAM_PLACEMENT=OFF`; the placement audit is skipped only for that variant.

First use: [evidence/tx-bisect-01](../fixtures/tx-bisect-01/README.md).

## Round 2: SoftAP, soak and scan-heavy apps

Evidence and results: [evidence/app-ab-02](../fixtures/app-ab-02/README.md).

- **`apps/http-softap`.** The board is the AP: WPA2-PSK, or WPA3-SAE with
  `CONFIG_APP_SOFTAP_SAE`, on `CONFIG_APP_SOFTAP_CHANNEL`. It serves the same endpoints plus
  `/delay?ms=N`, whose reply reaches a dozing host station through the board's PS buffering.
  - `run_ab.py --softap` takes the rig card out of its AP role and joins the board as a
    station, with no default route or DNS from the board, and a profile locked to the board's
    BSSID.
  - The station's power save is set by `--sta-powersave` (default `enable`). `{security}` in an
    `--image` path selects the per-mode image.
- **`--soak-min N`.** A time-based load (5 × hello, 1 × `--soak-blob-kb` blob, 5 × echo,
  every byte verified), with statistics per `--window-s` window: latency percentiles, blob
  KiB/s, goodput, board reconnect events and heap.
  - `--restart-at MIN...` takes the rig AP (or, with `--softap`, the host station) away for
    `--restart-down-s`. The load keeps running.
  - Failures between a restart and the first success after it count against that outage; any
    other failure fails the run.
  - Every request goes to `requests.jsonl`, and a 5 s `iw station dump` sampler to
    `stations.jsonl`. `soak_report.py` tabulates the result.
- **`--pcap FILTER`.** tcpdump of the rig interface per run (`sudo -n`).
- **`apps/http-station` with `CONFIG_APP_SCAN_PERIOD_MS`.** The scan-heavy variant: a scan
  every period while connected, alternating active and passive, one `APP scan` line each,
  summarized in `report.py`.
- **`apps/http-station-pmdiag`.** Ours only: `--wrap` counters on the STA beacon/TIM wake path.

## Round 3: ESP-NOW pair and receive-only sniffer

Evidence and results: [evidence/app-ab-03](../fixtures/app-ab-03/README.md). Both apps
use two rig boards at once and no AP.

- **`apps/espnow-pair` + `espnow_ab.py`.** Both boards run one image, driven over the console
  (`peer MAC open|enc`, `run P uni|bc COUNT LEN INTERVAL`, `stats`, `hello`). Board A sends
  sequenced, CRC-checked pings; board B counts loss, duplicates and reorder and echoes them; A
  records each RTT. A run reflashes both boards with one pairing (`--pair NAME=A_IMAGE:B_IMAGE`)
  and runs six phases: unicast open, unicast encrypted (PMK + LMK) and broadcast, paced at 250 B
  and in burst at 1,400 B (ESP-NOW v2). Pairings rotate within each round.
  - `--sniffer IFACE --channel N` records each run in monitor mode (`air.pcap`, receive only);
    `espnow_air.py RUNS` tabulates the frames each board sends per image: frame control,
    duration, rate, on-air length, the ESP-NOW vendor element, the CCMP header, retries and ACKs.
- **`apps/promisc-count` + `promisc_ab.py`.** Wi-Fi mode NULL, promiscuous with every filter
  on (management, control with all subtypes, data, misc, FCS-failed); the board never transmits.
  Every 10 s it prints counts by type and subtype, a 2 dB RSSI histogram, rate/MCS, AMPDU and
  the noise floor. `promisc_ab.py` runs retail on one board and ours on the other at the same
  time, then swaps, so the board's position cancels out of the image ratio.
## Round 4: Wi-Fi + BLE coexistence

Evidence and results: [evidence/app-coex-01](../fixtures/app-coex-01/README.md).

- **`apps/coex-station`.** http-station with NimBLE beside it: `CONFIG_APP_BLE_ADV` (connectable,
  100 ms), `CONFIG_APP_BLE_SCAN` (passive, 50% duty) or `CONFIG_APP_BLE_NONE`. Prints the board's
  own BLE counters (`APP ble ...`: controller adv TX count, scan reports, ISR errors) every 2 s.
- **"ours" with BT.** `build.sh` builds it unchanged: the registry already holds the controller
  bodies, so an app that enables BT links the reconstructed libbtdm_app and libcoexist too;
  `ours.cmake` adds the controller IRAM fragment (`btdm_iram.lf`).
- **`run_ab.py --idle-before S`** (a connected idle window before the load, for a BLE baseline)
  and **`--idle-cycles N`** (post-load idle/wake reachability probes). `serial.ble_lines` in
  `run.json` keeps the `APP ble` lines with host times. `coex_report.py` tabulates both sides.
- **`hybrid.py --keep-archive coex` / `--keep coex:MEMBER`** keeps retail libcoexist.a code.

## Round 5: IoT applications (HTTPS, MQTT, OTA, AP+STA NAT, BLE provisioning)

Evidence and results: [evidence/app-ab-05](../fixtures/app-ab-05/README.md).
Run on k6b ($RIG_HOST, ath9k_htc AP), and on $RIG_HOST_2 p1 for BLE.

- **Apps.** Four share `apps/iot-common/components/app_common` (symlinked as each app's
  `components/`): station bring-up with the http-station `APP` lines, a status line, the blob
  pattern and the test CA (`C3_APP_TLS_CA=ca.pem` at build time, identical for both images).
  - `apps/https-client` runs esp_http_client/esp-tls/mbedTLS: new-connection 1 KiB and
    256 KiB GETs, 64 KiB uploads, and a kept-alive series. Handshake time and throughput per
    request.
  - `apps/mqtt-client` uses esp-mqtt (`espressif/mqtt` 1.0.0): QoS 0/1/2 up, down and echo,
    sequence numbers and CRC, persistent session.
  - `apps/ota-client` uses esp_https_ota with its own `partitions.csv` (two OTA slots;
    `build.sh` now takes an app's own table): N download/verify/reboot cycles.
  - `apps/apsta-nat` is `WIFI_MODE_APSTA` with lwIP NAPT on the SoftAP and an HTTP server
    on both interfaces.
  - `apps/ble-prov` uses network_provisioning's (formerly wifi_prov_mgr's) BLE scheme,
    security 1.
- **`iot_ab.py APP`** (tls, mqtt, ota, apsta, prov) uses run_ab.py's AP, locks, flashing and
  serial log, and adds the host side of each app:
  - `tls_server.py`: an HTTP(S) server with per-request and per-handshake logs, plus
    `--make-certs`;
  - a private mosquitto with broker restarts;
  - the OTA partition table, written per run and put back afterwards;
  - for apsta, a second card in a network namespace as the SoftAP client, with
    `net_load.py` traffic forwarded through the board;
  - for prov, `esp_prov.py` over the host's BLE adapter.
  `iot_report.py` tabulates the sessions. `build_iot.sh` builds the four Wi-Fi apps in
  parallel.

## Round 6: CoAP (RFC 7252), own implementation on both ends

Evidence and results: [evidence/app-ab-06](../fixtures/app-ab-06/README.md). Run on
k6b ($RIG_HOST, ath9k_htc AP, which sets TIM bits for dozing stations).

- **`apps/coap-node`** is a CoAP subset written for the project. It is not libcoap or a
  registry component. It runs on raw lwIP UDP, entirely in the tcpip thread.
  - Resources:
    - `/.well-known/core` (link format);
    - `/sensor`, with Observe and a CRC-checked sequence, every `CONFIG_APP_COAP_OBS_CON_EVERY`-th
      notification CON;
    - `/echo`;
    - `/blob`, Block2 of `CONFIG_APP_COAP_BLOB_KB` blob bytes with an ETag CRC-32;
    - `/upload`, Block1, checked byte by byte on the board;
    - `/separate?ms=N`, an empty ACK followed by a CON response.
  - Messages: CON/NON, MID deduplication with cached replies, RFC 7252 4.8 retransmission of
    its own CON messages, ping/RST and 4.02 for unknown critical options.
  - Multicast: it joins 224.0.1.187 and (with lwIP IPv6) ff02::fd. It replies after a random
    leisure and never sends error responses to multicast.
  - `CONFIG_APP_COAP_CLIENT` runs CON GET /hello, CON PUT /sink and Block1 uploads against the
    host.
  - Console: `APP status ... coap_rx= coap_req= rtx_sent= rtx_recv= dup= obs_sent= mcast_rx= ...
    heap=`, plus `APP coap rtx` and `APP coap giveup` lines with the board's own timer values.
- **`build_coap.sh OUT RIG [server|server-psnone|client ...]`** builds the variants from
  `local/app-ab/RIG-coap.sdkconfig`.
- **`coap_ab.py`** uses the standard library only, including its RFC 7252/7959 codec, which
  `tools/test_coap_ab.py` tests.
  - `run --mode server` drives run_ab.py's AP, locks and flashing, alternating images with
    `--swap`. It runs conformance, CON latency, NON throughput, Block2, Block1, Observe (gaps,
    duplicates, reorders, jitter) and multicast discovery. `--ipv6` gives the AP an IPv6
    link-local address, so ff02::fd is probed too; this is a new `start_ap(ipv6_method=)`
    argument.
  - `run --mode client` is the host server. It withholds its own reply to a scheduled set of
    requests (`--drop-schedule 40:7=1,19=2,31=3`, `--giveup-at 100`). It checks every
    retransmission the board sends against RFC 7252 4.8: T0 is fitted in [2, 3) s, the timeout
    doubles, there are exactly MAX_RETRANSMIT retransmissions and none are spurious. Nothing is
    injected over the air.
  - `report` tabulates the sessions, and `rejudge` recomputes the client verdicts from the
    stored intervals.
