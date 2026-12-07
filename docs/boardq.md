<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Board queue (`boardq.py`)

Shared ESP32-C3 rigs take board runs from a queue instead of each agent
taking locks by hand. A rig is one board, one test-AP interface and optionally a
monitor-mode sniffer, on a rig host running `boardq.service`.

**Status (2026-12-07).** This page documents the queue tool (`tools/boardq.py`) and general rig
notes. The development lab's own rig table, history and measurements were removed on 2026-12-07.
The lab has not used the queue since 2026-12-04, and no evidence published after that date cites a
queue job. The helper
scripts `rig-provision.sh` and `rig-build.sh` and the `explore/s3-port` branch named below are not
in this repository.

## Running a workload through the queue

```sh
source ~/esp/esp-idf/export.sh
C3_BOARDQ=$RIG_HOST_2 C3_ROUNDS=2 C3_AP_PSK=... C3_PROBE_PSK=... C3_SOFTAP_CLIENT=ON \
  tools/check-wifi-workloads.sh
```

With `C3_BOARDQ` set (a rig host, or `local` on the rig host itself) and no
arguments, the script picks the least-loaded rig (or `C3_RIG`), builds both
images with that rig's channel, SSID and BSSID, queues them, waits, fetches the
results to `local/cumulative-check/boardq/<job>/` and runs the usual audits on
every round where both images passed. The images are copied at submission, so
you can keep editing and rebuilding while the job waits.

Exit status: 0 for `pass` or `noisy`, 1 for `fail`, 75 for `inconclusive` or
`cancelled`. Read `noisy` results before relying on them.

## How a job is judged

- A round captures retail and source once; even rounds run source first, so
  drift in the RF environment hits both images.
- A rig failure (busy lock, AP start, host joining the board's SoftAP,
  flashing, a vanished serial port) makes the attempt inconclusive. It is
  retried and never counts as a test result.
- If any image fails in a valid round, the job extends to `--max-rounds`
  (default rounds+4), and the verdict compares failure counts: `fail` when
  source failed at least twice more than retail, otherwise `noisy`.
- `stats` reports per rig and workload the retail and source pass rates, the
  inconclusive attempts, board seconds, queue waits and each rig's busy
  fraction. The retail pass rate is the noise baseline for that workload.

Each round directory holds the serial logs, `outcome.json`, `run.json`, and
`air.pcap` when the rig has a sniffer (monitor mode on the rig's channel,
512-byte snaplen, radiotap headers).

## Commands

```sh
boardq.py --host $RIG_HOST_2 status                 # rigs, running and queued jobs
boardq.py --host $RIG_HOST_2 pick                   # least-loaded up rig
eval "$(boardq.py --host $RIG_HOST_2 rig-env p11)"  # build settings for a rig
boardq.py --host $RIG_HOST_2 submit --rig p11 --retail R.bin --source S.bin --workload LABEL [...]
boardq.py --host $RIG_HOST_2 wait JOB               # blocks; progress on stderr
boardq.py --host $RIG_HOST_2 fetch JOB DIR
boardq.py --host $RIG_HOST_2 cancel JOB
boardq.py --host $RIG_HOST_2 stats [--rig p11] [--since 2026-11-27T00:00:00]
```

A rig that fails `--rig-failures` (default 4) attempts in a row is marked down;
its queued jobs wait. On the rig host, `boardq.py rig-up RIG` clears it.

## Rig hosts

`tools/boardq-install.sh [COMMIT]` (run on the rig host) installs a frozen
copy of `tools/` at that commit under `~/.local/share/c3-boardq/tool/`, and
a system unit running as the user. Rigs live in
`~/.local/share/c3-boardq/rigs.json` (see `boardq-rigs.example.json`); each
needs a timer-firmware image (`boardq.py install-restore RIG IMAGE`), which the
runner flashes once a rig's queue drains.

Direct runs (`check-wifi-workloads.sh PORT IFACE`, `hybrid_board.py`) still
work and share the runner's locks; the runner waits up to ten minutes for them.

### ESP32-S3 rigs

A rig may set `"chip": "esp32s3"` (default `"esp32c3"`, so older rigs are unchanged) and
`"flash_size": "4MB"` (optional, one of esptool's sizes).

- `accept` reads every job image's header (`esp_image.py`: magic 0xE9, chip id at bytes 12-13,
  flash size in byte 3) and refuses an image built for another chip, or for more flash than the
  rig's board has, before the job reaches the queue. `install-restore` checks the timer image
  the same way. A C3 image submitted to an S3 rig is refused with "built for esp32c3, not esp32s3".
- The runner passes `--chip` (and `--flash-size`) to `capture-passive-pair.py`. It checks the
  images again before touching the board, uses the chip in every esptool call (esptool itself
  refuses a board of another chip), and compares the board's detected flash size with the rig's.
- `rig-env` exports `C3_RIG_CHIP` and `C3_RIG_FLASH_SIZE`.
- The TX power cap works unchanged: the S3's `phy_init_data` has the same per-rate ceilings as
  the C3's (`esp_phy/esp32s3/phy_init_data.c`).
- Timer firmware: the project's own `main/main.c`, unchanged, built with
  `sdkconfig.s3.defaults` (same `timer_check`; the S3 system timer is the same 16 MHz unit).
  It prints `cores=2` and `model=9`.

  ```sh
  idf.py -B build-s3 -D IDF_TARGET=esp32s3 -D SDKCONFIG=build-s3/sdkconfig \
      -D SDKCONFIG_DEFAULTS=sdkconfig.s3.defaults build
  RIG_CHIP=esp32s3 tools/rig-provision.sh MAC project   # bootloader, table, timer app
  boardq.py install-restore k1s1 build-s3/esp32c3_prime.bin
  ```

- Workload: `targets/esp32s3/apps/s3-txrx` on `explore/s3-port` has a rig mode built by its
  `rig-build.sh` from the rig's `rig-env`. It scans the rig channel for the AP's BSSID,
  associates in HT20 (WPA2 with the rig's PSK), holds the link for 10 s, disconnects and scans
  again, then prints the status line. It refuses channel 11 and anything above 10 dBm.

### TX power cap

A rig may set `"max_tx_power_dbm": N` (an integer from 10 to 20). Our ESP32-C3 Super Minis on
an ordinary USB data cable corrupt about half their frames at the default 20 dBm and are clean
at 10 dBm ([rf-debug/README.md](../bench/rf-debug/README.md)), so such rigs run at 10 dBm.

- `rig-env` exports it as `C3_MAX_TX_POWER_DBM` (empty for a rig without the field).
- `check-wifi-workloads.sh` writes `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=N` into both the retail
  and the reconstructed build's sdkconfig and checks it after the build. esp_phy compiles it
  into `phy_init_data`, which retail and reconstructed images share, so A/B stays equal. A
  rig without the field builds exactly as before, at 20 dBm.
- `accept` on the rig host reads that table from every image of a job and refuses the job
  when an image has none or one louder than the cap. The powers found are recorded in
  `job.json` as `max_tx_power_dbm`. Rigs without the field take any image.

### AP power

A rig may set `"ap_tx_power_dbm": N` (an integer from 0 to 20). While a capture runs,
`capture-passive-pair.py --ap-tx-power N` fixes the test AP card's radio power with
`iw phy PHY set txpower fixed`, records the driver's reported value in the capture metadata
(`ap_tx_power`), and restores `auto` afterwards. The point is isolation between rig hosts that can
hear each other: a 20 dBm rig AP is heard by the other hosts' boards.

Whether a card honours the setting depends on its driver (measured with rig-counter boards,
`rf-debug/rig-counter`, at 20 and 0 dBm):

| AP card (driver) | Obeys `iw phy` |
|---|---|
| AR9271 (ath9k_htc) | yes, about 17 dB of range. **The `iw dev` form is ignored** |
| QCA9377 (ath10k_pci) | yes, about 13 dB of range |
| MT7921U (mt7921u) | **no**: reports a constant 3 dBm |
| RTL8814AU (rtw88_8814au) | **no**: reports the request, transmits unchanged |

Only obedient cards should carry `ap_tx_power_dbm`.

### Rig notes

- **MT7921 APs never advertise buffered frames in the TIM.** With the board in power save, an
  mt7921e AP holds unicast frames for it but leaves its AID bit clear in every beacon (retail and
  ours alike), so after about 20 s idle the board is unreachable until it next transmits. ath9k_htc
  APs set the bit and the board wakes within one beacon. Run idle- and wake-sensitive tests
  (`run_ab.py --idle-cycles`, soak/reconnect recovery, long `/delay` gaps) on an ath9k_htc rig, or
  build with `CONFIG_APP_WIFI_PS_NONE=y` (which no longer tests power save).
- **USB 3 ports can deafen a card:** an MT7921U on a 5 Gb/s port failed rig acceptance and passed
  on a USB 2 port. Put AP and sniffer cards on USB 2 ports or extensions.
- **OWE pairs** use `C3-<Rig>-OWE-Open` and `C3-<Rig>-OWE` at BSSIDs `…:11` and `…:12`, compiled in
  through `rig-env`. The pair needs a card that can run two AP interfaces: ath9k_htc works;
  mt76x0u/x2u reject a second BSSID that shares the first octet with the primary (`EBUSY`);
  mt7921 supports one AP; rtw88_8814au shows no interface combinations. A sniffer is never shared
  between rigs because nothing locks it.
- Each rig's throwaway PSKs are in `~/.local/share/c3-boardq/rigs/<rig>/psk.env` on its host.
- The primary AP card stays managed by NetworkManager but idle, with no saved Wi-Fi profiles bound
  to it. `capture-passive-pair.py` drives it with `nmcli`, which needs a polkit rule allowing the
  rig user to control NetworkManager. Sniffers may be listed as unmanaged in a NetworkManager
  `conf.d` file. `owe_pair.py` takes its card from NetworkManager for each run.

Bring up a new board with `tools/rig-provision.sh MAC backup|counter|txcheck|project`, run on the
board's host from the repository root.

- `backup` saves the original first 64 KiB under `local/boards/<MAC>/`.
- `project` flashes the project's bootloader and partition table, which has a 2.5 MB factory
  app. Vendor tables hold only 1 MB (or 1.25 MB per OTA slot), so the diagnostic boot-loops
  on them.
- `txcheck COUNTER_MAC CHANNEL DBM` flashes only the stock softAP example's app at that
  channel and power, counts it for 30 s on the counter board (`rf-debug/scripts/rigcount.py`),
  then erases nvs/phy_init and puts the timer firmware back. A board passes at 8 beacons/s or
  more (nominal 9.77) with under 5% of its frames, and of all strong frames, failing FCS.
  Host sniffer cards are not used: the rtw88 Alfa is nearly deaf to 1 Mbps CCK, and the
  mt7601u and AR9271s drop most frames in monitor mode.
- `counter` flashes the counter firmware itself (only onto the counter board).

## Leases (hand reservations) and the gate

Anything that touches a rig or a registered board outside the queue (flashing, a serial session,
an app A/B, a bisection, RF debugging) takes a **lease** first and returns it afterwards:

    boardq.py --host $RIG_HOST hold S2 --by agent-a --for 2h --reason "silicon conformance"
    boardq.py --host $RIG_HOST renew S2 --by agent-a --for 1h      # from now; only the holder
    boardq.py --host $RIG_HOST release S2 --by agent-a --note "idle image restored"
    boardq.py --host $RIG_HOST hold S2 --by agent-b --for 1h --reason ... --wait 1800   # queue for it
    boardq.py status --all-hosts                                     # every rig, board, lease, gate state

`reserve` is the same command as `hold`. Units are named by rig or board name, board MAC, or
serial port.

**The gate makes leases firm.**
- `serve` runs a gate thread. It holds every gated, unleased port open with `TIOCEXCL`, so any
  other open fails with `EBUSY` (`Device or resource busy`). If you see that error, you need a
  lease.
- The gate lets go of a port while it is leased, and while the rig's runner is capturing.
- Its view is in `gate.json` and on the `status` line `gate (...)`. A unit shown `UNGATED`
  had its port opened by something without a lease when the gate tried to take it.
- A board with its own long-running owner (a logger) is listed with `"gate": false`.
- Restore the rig's timer firmware (or the board's idle image) before releasing.

**Leases end on their own.**
- `--for` is required, at most 24 h.
- 10 min after a lease runs out, the gate releases it (logged as `by: gate`,
  `forced_from: <holder>`).
- It then reflashes `boards/<name>/restore.bin` on a board, or has the runner restore a rig's
  timer firmware. A failed board restore marks the board down.
- `check NAME --by WHO` exits 0 when the unit is free or leased to you and still in date.

**Nothing waits forever.** Leases expire, `--wait` has a timeout and serves requests in arrival
order (dead waiters are skipped), and the gate never blocks on an agent. So agents cannot
deadlock on boards.

**Releasing someone else's lease** needs `--force`, which is logged.

**Records.**
- Each lease is logged in `rigs/<rig>/reservations.jsonl` or `boards/<board>/reservations.jsonl`.
- `stats` reports `reserved_seconds` and `reservations` per rig.
- `release` refuses a down mark that isn't a reservation (use `rig-up` for those).

**Boards that aren't rigs** go in `boards.json` next to `rigs.json`:

    {"boards": [{"name": "S2", "mac": "02:00:00:00:00:09", "chip": "esp32s3",
                 "python": "$HOME/.espressif/python_env/idf6.1_py3.12_env/bin/python",
                 "note": "S3 oracle silicon board"},
                {"name": "XIAO", "mac": "02:00:00:00:00:15", "chip": "esp32s3", "gate": false,
                 "note": "mesh-listen logger"}]}

The port defaults to the Espressif USB-JTAG `by-id` path for the MAC; give `"port"` for other
adapters.
