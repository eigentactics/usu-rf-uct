<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# S3 libphy A/B on hardware: runbook

Our reconstructed ESP32-S3 libphy (and the full radio stack) against Espressif's retail blobs, on two
board/AP setups in parallel, with a passive board-to-board listener. Most of libphy runs at boot (RF
calibration) and on channel or TX power changes, so besides the usual HTTP load the harness measures
those paths directly.

## Setups

| setup | host | board | AP card | channel | SSID | rigs.json entry |
|---|---|---|---|---|---|---|
| K | $RIG_HOST | `s3-board-a` (02:00:00:00:00:05) | `ap-card-a` (`wlx02000000001d`), 0 dBm | 1 | `c3p-s3-board-a` | `s3-board-a` |
| P | $RIG_HOST_2 | `s3-board-b` (02:00:00:00:00:09) | `ap-card-b` (`wlx02000000001e`), 0 dBm | 6 | `c3p-s3-board-b` | `s3-board-b` |
| listener | $BUILD_HOST | `s3-listener` (02:00:00:00:00:1C) | - | hops 1,6,9 | - | - |

Each setup's throwaway PSK is in `~/.local/share/c3-boardq/rigs/<rig>/psk.env` (mode 600). It only
reaches sdkconfig fragments and images (mode-700 build directories) and run_ab.py's environment.
Never use channel 11 (reserved). Boards are capped at 10 dBm (`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`,
and the app refuses /txpower above 10); APs run at 0 dBm; the station is forced to HT20.

## What is measured

All images are `bench/app-ab/apps/coex-station` built with `CONFIG_APP_PHY_HOOKS=y` and calibration
storage on (`build.sh`). run_ab.py does, per run (one image flashed, NVS erased first):

| phase | flag | what it records |
|---|---|---|
| load | `--hello/--blob/--echo` | the usual HTTP load, every byte verified: KiB/s, latency; board RSSI of the AP (status line), AP-side signal of the board (`iw station dump`) |
| TX power | `--phy-txpower 2 6 10` | per step: `/txpower?dbm=N` read-back, AP-side `signal`/`signal avg` sampled every 0.5 s under traffic, board RSSI, KiB/s; restores 10 dBm |
| channels | `--phy-channels 6 9` | the AP (same profile/BSSID) moves to each channel and back to `--channel`: AP up -> board `APP connected` / `APP ip=` (host clock), -> reachable; then KiB/s, both RSSI views, the board's channel and bandwidth |
| boots | `--phy-boots N` | N chip resets (USB-Serial-JTAG RTS through the logging handle; `--phy-boot-reset soft` uses esp_restart), alternating full calibration (stored data erased first) and partial calibration (from the stored data; `--phy-boot-cal`). Per boot on the board's clock: `esp_wifi_start` duration (PHY enable + calibration), connected, IP; host reset -> IP line; reset reason; the `phy_init` log; the stored calibration blob (`GET /phycal` -> `cal-K.bin`) |

Every phase's wall-clock bounds go to `run.json` `phases` (with `board_mac`), which
`phy_listen.py join` uses to attribute the listener's frames to (image, phase).

The listener (`targets/esp32s3/apps/s3-phy-listen`, receive-only promiscuous, never transmits) logs
every intact frame from the two test boards' MACs with RSSI, noise floor, rate/MCS and bandwidth,
hopping 1/6/9 at 1 s dwell, plus per-dwell all/FCS-failed counts (`F`, `W`, `M` lines; see its README).

## 1. Build the image set (on each rig host, about 6 min each)

```sh
# each host: update the branch worktree (push agent/s3-phy-ab or its successor there first)
cd ~/code/wt-s3-phy-ab && git reset --hard <branch>
export PATH=$HOME/.local/bin:$PATH
# $RIG_HOST
targets/esp32s3/phy_ab/build.sh ~/scratch/phy-ab/final c3p-s3-board-a ~/.local/share/c3-boardq/rigs/s3-board-a/psk.env none
# $RIG_HOST_2
targets/esp32s3/phy_ab/build.sh ~/scratch/phy-ab/final c3p-s3-board-b ~/.local/share/c3-boardq/rigs/s3-board-b/psk.env none
```

`build.sh` needs `ninja` on PATH (`uv tool install ninja` if the host has none). Images in `~/scratch/phy-ab/final/images/none/` (all relinks from the one IDF build of that mode,
via `targets/esp32s3/build_radio.py`; its audit fails the build on retail code for a replaced function,
anything misplaced or a ROM shadow; audits are copied next to the images):

| image | contents |
|---|---|
| `retail.bin` | every Espressif blob |
| `ours_phy.bin` | our libphy, strong ledger entries only (`--phy --phy-set strong`) |
| `ours_phy_all.bin` | EXPERIMENTAL: our libphy, all accepted entries (`--phy-set all-accepted`, INCLUDES_NON_STRONG_CODE) |
| `ours_full.bin` | our pure-C MAC + our libcoexist (`s3-oracle-fix-02/c3-source-trial-coexist.json`) + strong libphy |
| `ours_full_all.bin` | EXPERIMENTAL: ours_full with the all-accepted libphy |

`IMAGES="retail ours_phy"` builds a subset; extra BLE modes: append `adv` and/or `scan` (one IDF build
each; BLE none is the clean PHY comparison, `adv` also exercises the BT side of libphy under coex).
Record `images/none/images.sha256` and the audits with the evidence. Images contain the setup's PSK:
copy them only between the setup's own directories.

If the coordinator built the images elsewhere, drop them in as
`~/scratch/phy-ab/final/images/none/{retail,ours_phy,ours_phy_all,ours_full,ours_full_all}.bin` on each
host; they must be built for that setup's SSID/PSK and with `CONFIG_APP_PHY_HOOKS=y` (run_ab refuses a
run whose image has no `/phy`, as inconclusive).

## 2. Start the listener ($BUILD_HOST)

```sh
ssh $BUILD_HOST
cd ~/scratch/s3-phy-listen      # phy_listen.py + listener bins (or ~/code/wt-s3-phy-ab)
P=/dev/serial/by-id/<your-board>
PY=~/.espressif/python_env/idf6.1_py3.14_env/bin/python
# if s3-listener is not running the listener (e.g. restored to idle):
$PY -m esptool --chip esp32s3 --port $P --after hard-reset write-flash 0x0 bootloader.bin 0x8000 partition-table.bin 0x10000 s3_phy_listen.bin
nohup $PY phy_listen.py record --port $P --output ~/scratch/phy-ab/listen-final --channels 1,6,9 --dwell-ms 1000 \
    > ~/scratch/phy-ab/listen-final.out 2>&1 &
```

Stop it with `kill -INT <pid>` after the runs. Hosts must be NTP-synced (they are: `timedatectl`).

## 3. Main A/B, both setups in parallel (about 50 min)

First put the project's bootloader and partition table (2.5 MB factory app, `targets/esp32c3/baseline/partitions.csv`) on
each board: run_ab.py flashes only the app at 0x10000, and the idle image's table has a 1 MB factory
partition, which the ~1.07 MB `ours_full*` images do not fit (the bootloader refuses the app and the run
ends `no_ip`; this happened in ab1's first attempt):

```sh
cd ~/scratch/phy-ab/final/images/none && $PY -m esptool --chip esp32s3 --port <port> --after hard-reset \
    write-flash 0x0 bootloader.bin 0x8000 partition-table.bin 0x10000 retail.bin
```

Home channels only (K on 1, P on 6), so the two setups can run at once. Images alternate in order
per round; 4 rounds x 5 images = 20 runs per setup, ~2.5 min each.

```sh
I=$HOME/scratch/phy-ab/final/images/none
COMMON="--rounds 4 --hello 200 --blob 20 --echo 50 --idle-before 10 --stats after \
  --phy-txpower 2 6 10 --phy-boots 6 \
  --image retail=$I/retail.bin --image ours_phy=$I/ours_phy.bin --image ours_phy_all=$I/ours_phy_all.bin \
  --image ours_full=$I/ours_full.bin --image ours_full_all=$I/ours_full_all.bin"
# $RIG_HOST
cd ~/code/wt-s3-phy-ab && targets/esp32s3/phy_ab/run.sh s3-board-a ~/scratch/phy-ab/ab-main $COMMON
# $RIG_HOST_2 (same command, its rig)
cd ~/code/wt-s3-phy-ab && targets/esp32s3/phy_ab/run.sh s3-board-b ~/scratch/phy-ab/ab-main $COMMON
```

(`run.sh` reads the rig's port, AP interface, channel, SSID, BSSID and python from rigs.json and the
PSK from psk.env; extra arguments go to run_ab.py.)

## 4. Channel sweeps, one setup at a time (about 2 x 15 min)

K and P share one RF domain and 2.4 GHz has only two clean channels without 11, so a sweep would
land on the other setup's channel. Run them sequentially (the listener keeps recording):

```sh
CH="--rounds 3 --hello 50 --blob 5 --echo 10 --phy-channel-blob 5 \
  --image retail=$I/retail.bin --image ours_phy=$I/ours_phy.bin --image ours_phy_all=$I/ours_phy_all.bin \
  --image ours_full=$I/ours_full.bin --image ours_full_all=$I/ours_full_all.bin"
# $RIG_HOST first: 1 -> 6 -> 9 -> back to 1
targets/esp32s3/phy_ab/run.sh s3-board-a ~/scratch/phy-ab/ab-chan $CH --phy-channels 6 9
# then $RIG_HOST_2: 6 -> 1 -> 9 -> back to 6
targets/esp32s3/phy_ab/run.sh s3-board-b ~/scratch/phy-ab/ab-chan $CH --phy-channels 1 9
```

Total wall time for sections 3-4: about 1.5 h (plus ~10 min of builds).

## 5. Analysis

```sh
# fetch (from the $DEV_HOST)
mkdir -p local/phy-ab && for h in $RIG_HOST $RIG_HOST_2; do rsync -a $h:scratch/phy-ab/ab-main $h:scratch/phy-ab/ab-chan local/phy-ab/$h/; done
rsync -a $BUILD_HOST:scratch/phy-ab/listen-final local/phy-ab/$BUILD_HOST/
# per setup and image: load, TX power steps, channel changes, boots, calibration blobs
python3 bench/app-ab/phy_report.py --label K=local/phy-ab/$RIG_HOST/ab-main --label P=local/phy-ab/$RIG_HOST_2/ab-main \
    --label K-chan=local/phy-ab/$RIG_HOST/ab-chan --label P-chan=local/phy-ab/$RIG_HOST_2/ab-chan --json local/phy-ab/report.json
# board-to-board: the listener's frames per (board, image, phase, channel)
python3 bench/app-ab/phy_listen.py join --listen local/phy-ab/$BUILD_HOST/listen-final \
    --runs local/phy-ab/$RIG_HOST/ab-main local/phy-ab/$RIG_HOST_2/ab-main local/phy-ab/$RIG_HOST/ab-chan local/phy-ab/$RIG_HOST_2/ab-chan \
    --board s3-board-a=02:00:00:00:00:05 --board s3-board-b=02:00:00:00:00:09 --json local/phy-ab/listen-join.json
```

What to compare (ours vs retail, per setup; retail's spread over rounds is the noise yardstick):
- **Boots:** `esp_wifi_start` duration for full and partial calibration; IP time is dominated by DHCP
  and the AP, not the PHY. Calibration blobs: retail's own full calibrations differ boot to boot, so
  compare per byte against retail's envelope (`bytes outside retail envelope`), not for equality.
- **TX power:** the AP-side signal per step should track the commanded power the same way (retail:
  ~9 dB from 2 to 10 dBm); read-back must equal the request.
- **Channels:** connected/IP/reachable times and per-channel KiB/s and RSSI.
- **Listener:** per-image RSSI of each board's frames at $BUILD_HOST (TX power and spectrum health on a
  third receiver), frames/s and the rate mix.
- **Load:** KiB/s; remember the pure-C MAC alone was 3-5% slower than retail on bulk throughput
  (coexist-parity-01 board-ab1), so compare `ours_full` against that as well as against retail.

## 6. Restore

```sh
# all three boards: the radio-silent idle image (prints only its MAC), bins in ~/scratch/s3-idle-id-bins on
# $RIG_HOST, $RIG_HOST_2 and $BUILD_HOST (built from $RIG_HOST:~/scratch/s3-idle-id)
cd ~/scratch/s3-idle-id-bins && $PY -m esptool --chip esp32s3 --port <port> --after hard-reset \
    write-flash 0x0 bootloader.bin 0x8000 partition-table.bin 0x10000 s3_idle_id.bin
# $BUILD_HOST: kill -INT the recorder first
# APs: run_ab removes its NM profile and restores card autoconnect and txpower auto on exit; check
nmcli -t device | grep wlx   # -> disconnected (NM-managed), no c3-prime-* connection active
```

## Retail validation (2026-12-05; the run's evidence directory is not published: it holds board MACs, host names and calibration blobs)

Retail only, image `coex-station` BLE none with the hooks, on both setups. 18 of 18 runs passed (plus one
smoke run per setup). `report.md` there has the full tables; the retail baselines and their spread:

| measurement | K (s3-board-a, ch1) | P (s3-board-b, ch6) |
|---|---|---|
| blob KiB/s, 3 runs (txpower+boots set) | 343 (334-351) | 435 (392-451) |
| AP-side signal of the board at 2 / 6 / 10 dBm | -51 / -46 / -43 dBm | -50 / -45 / -42 dBm |
| TX power read-back | exact at every step | exact at every step |
| board RSSI of the AP | -66 (load) .. -72 | -66 .. -74 |
| esp_wifi_start, full calibration (9 boots) | 53.4 ms (52.3-53.9) | 44.8 ms (43.8-45.7) |
| esp_wifi_start, partial calibration (9 boots) | 48.4 ms (47.4-50.3) | 41.3 ms (40.7-47.9) |
| board IP after reset (DHCP-bound) | 1.23-1.32 s | 1.19-1.82 s |
| calibration blobs (full) | 9 distinct, 179 of 1904 bytes vary | 8 distinct, 177 of 1904 bytes vary |
| channel change: AP up -> connected / reachable | 7.5-8.5 s / 8.7-9.7 s | 7.4-8.4 s / 8.5-9.6 s |

- Every reset was a single clean boot (reset reason 11, USB; one ROM banner per reset), so opening the
  S3 USB port does not add a second reset here.
- Full calibration costs ~4-5 ms more than partial on both boards; the boards differ by ~8 ms (silicon).
- Channel-change time is dominated by the station's reconnect cadence after the AP drops, not the PHY;
  compare it between images, not in absolute terms. KiB/s on channel 6 at K was lower (255 vs 342 on 1)
  because channel 6 is busy (the listener sees ~160 frames/s there, half of them FCS-failed).
- **Listener: s3-listener on $BUILD_HOST heard no frame from either test board** in ~11 minutes covering all 12
  validation runs (0 of the boards' frames; it does hear other transmitters: ~8 frames/s on 1 and 9,
  ~165/s on 6). The listener host is out of range of a 10 dBm S3 SuperMini on these benches. Until s3-listener
  moves (same floor, a few metres from both benches, or another listener host), run section 2 anyway
  but expect `phy_listen.py join` to be empty; the AP-side station dump is the TX power measure.
