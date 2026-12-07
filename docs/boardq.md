<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Board queue (`boardq.py`)

Shared ESP32-C3 rigs take board runs from a queue instead of each agent
taking locks by hand. A rig is one board, one test-AP interface and optionally a
monitor-mode sniffer, on a rig host running `boardq.service`.

**Status (2026-12-06).** This page documents the queue tool (`tools/boardq.py`) and, under "Rigs",
the development lab as it stood on 2026-12-04. The lab has not used the queue since then, the rig
table is not maintained, and no evidence published after that date cites a queue job. The helper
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

### Rigs

*Snapshot of the development lab on 2026-12-04; not maintained. "up" and "DOWN" are the states on
that date.*

Each rig has its own SSID and locally administered BSSID, so rigs in radio
range never collide. The lab AP is on channel 11; neighbours are on 1 and 6.
Every rig host runs its own runner and spool, so submit to the host that has
the rig: `C3_BOARDQ=$RIG_HOST C3_RIG=k6b`. Without `C3_RIG`, `pick` chooses
only among that host's rigs.

| Rig | State | Host | Board (serial MAC) | AP | Sniffer | OWE pair | Ch | Max TX | SSID / probe SSID | BSSID |
|---|---|---|---|---|---|---|---|---|---|---|
| p11 | up | $RIG_HOST_2 | 02:00:00:00:00:06 | wlp4s0 (ath10k) | wlx020000000007 (mt7601u) | wlx020000000008 (ath9k_htc) | 11 | 20 dBm | C3-Explore-Test / -Probe | 02:43:33:45:58:01 |
| p1 | DOWN (3) | $RIG_HOST_2 | 02:00:00:00:00:10 | wlx020000000016 (mt7921u) | none | none | 1 | 10 dBm | usu-test / -Probe | 02:43:33:50:01:01 |
| p6 | up | $RIG_HOST_2 | 02:00:00:00:00:0d | wlx020000000017 (rtw88_8814au) | none | none | 6 | 10 dBm | usu-test / -Probe | 02:43:33:50:06:01 |
| k1s1 | up | $RIG_HOST | **ESP32-S3** 02:00:00:00:00:05 (S3 SuperMini "S1", 4 MB) | wlx020000000018 (ath9k_htc, direct port 7-1.3) | none | none | 1 | 10 dBm | usu-test / -Probe | 02:43:33:4b:51:01 |
| k6b | up | $RIG_HOST | 02:00:00:00:00:11 (hub, ferrite cable) | wlx020000000019 (ath9k_htc, on the hub, 7-1.2.4) | none | none | 6 | 10 dBm | usu-test / -Probe | 02:43:33:4b:6b:01 |
| v6a | up | $BUILD_HOST | 02:00:00:00:00:12 | wlp12s0 (mt7921e) | wlx02000000001a (mt7601u) | none | 6 | 20 dBm | usu-test / -Probe | 02:43:33:56:6a:01 |

Retired: k1a (2026-12-04; its board A, 02:00:00:00:00:0A, left for a ferrite test and S1 took
its spot and AP card as k1s1; `rigs.json.pre-k1s1` on $RIG_HOST, history kept in `rigs/k1a/`),
k11 and v6b (their boards are now p1 and p6), and k1 (2026-11-29; its board is
$RIG_HOST_2's counter and its card now serves k1a; `rigs.json.pre-retire-k1` on $RIG_HOST).

$RIG_HOST rigs (2026-11-29). All three $RIG_HOST boards have the project layout and timer
firmware and passed `rig-provision.sh txcheck` at 10 dBm on channel 6. Board B
(`02:00:00:00:00:11`, k6b) failed at 20 dBm even on its ferrite cable, so both rigs are capped
at 10 dBm. Both cards are NetworkManager-managed with no saved Wi-Fi profiles, as on the other
hosts. The runner was reinstalled at `66eb7a68`, which has the TX power cap. Acceptance at
`66eb7a68` used WPA2, the SoftAP client, extra workloads and the API smoke, with 2 rounds,
images built on $RIG_HOST with each rig's `rig-env`:

- k1a, job `20261129T185737-c67618`: **pass**. 2/2 valid rounds, 0 failures, 0 inconclusive,
  144 board seconds; restore `timer_check=pass`.
- k6b, job `20261129T185737-fe18c9`: **pass**. 2/2 valid rounds, 0 failures, 0 inconclusive,
  111 board seconds; restore `timer_check=pass`. SCANPROF was noisy only because nothing was evicted.
- Neither card re-enumerated during the gates. The hub card (`wlx020000000019`) dropped once
  earlier while the boards were being reflashed; if k6b starts logging AP-start failures, move it
  to a direct port.

k1s1 (2026-12-04, main `f4591a44`): S1, an ESP32-S3 SuperMini, replaced board A on k1a's AP card.
Provisioned with `RIG_CHIP=esp32s3 rig-provision.sh MAC project`, restore image installed from the
S3 timer build. Job `20261204T070806-5409c2` (s3-txrx rig mode, WPA2, 2 rounds): **pass**, 2/2
valid rounds, 0 failures, 0 inconclusive, 82 board seconds; restore `timer_check=pass`. Its S3
`txcheck` at 10 dBm on ch 1 passed with 0 of 312 frames failing FCS. With S1 in board A's spot, the
AP's data retry share fell from A's 45–58% to 6–9%
(`fixtures/rig-linkq-02/README.md`, not published).

The third $RIG_HOST board, `02:00:00:00:00:13` (on the hub), is a **peer board** for multi-board
tests such as ESP-NOW and BLE mesh. It is not in `rigs.json`, because boardq has no peer-board
field. It runs the timer firmware. Take it by hand together with a $RIG_HOST rig's reservation
and put the timer firmware back afterwards.

Other $RIG_HOST_2 boards:

- `02:00:00:00:00:0C` (ferrite USB cable) is the **standing receive-only counter**. It runs
  `rf-debug/rig-counter` (Wi-Fi mode NULL, promiscuous only) and must never run an AP or any
  other transmitting image. `rig-provision.sh MAC txcheck 02:00:00:00:00:0C CH DBM` uses it.
- `02:00:00:00:00:14` is a provisioned spare, not in `rigs.json`: project bootloader and
  partition table, timer firmware, and a passing TX check at 10 dBm on channel 6 (2026-11-28).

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
at 10 dBm ([rf-debug/README.md](../bench/rf-debug/README.md)), so p1 and p6 run at 10 dBm.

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
(`ap_tx_power`), and restores `auto` afterwards. The point is cross-host isolation: our rig hosts
share one house-scale RF domain, and a 20 dBm rig AP is heard by the other hosts' C3s.

Measured 2026-12-02 on channel 6, with rig-counter C3s at both ends (`rf-debug/rig-counter`).
"Near" is the AP's own host, about 1 m away; "far" is the other host, across the lab.

| AP card (driver) | Obeys `iw phy` | Near at 20 → 0 dBm | Far at 20 → 0 dBm |
|---|---|---|---|
| AR9271 (ath9k_htc) | yes. **The `iw dev` form is ignored** | −24 → −41 | −82 → not heard |
| QCA9377 (ath10k_pci) | yes, about 13 dB of range | −42 → −55 | −77 → −87 |
| MT7921U (mt7921u) | **no**: reports a constant 3 dBm | −41 | −72 at every setting |
| RTL8814AU (rtw88_8814au) | **no**: reports the request, transmits unchanged | −40 | −85 |

A rig C3 at its 10 dBm cap is heard across the lab at about −89 dBm (about 0.7 beacons/s).
So only obedient cards should carry `ap_tx_power_dbm`, and the MT7921U should not serve as a
rig AP on a host that shares a channel with another host.

Acceptance of the new rigs (2026-11-28, main `b14e205`, WPA2 + SoftAP client + extra + API
smoke, 2 rounds requested; images built on $BUILD_HOST_2 at 10 dBm):

- p6, job `20261129T044020-4c11f1`: **noisy**. Four valid rounds, one retail failure ("controlled
  AP missing from the background scan"), no source failures, three clean rounds audited.
- p1, job `20261129T044020-8a5b24`: **fail**, but from the rig link rather than the code (see 3).

DOWN reasons as of 2026-11-28 (each rig's `rigs/<rig>/down` on its host):

2. The diagnostic, retail and source alike, never associates: auth goes
   `init -> auth -> init` and then "no connected event". A sniffer in the same
   room hears no frames from the board, but does hear the rig AP answer other
   stations' probes. The stock IDF station example on the same board and AP
   card associates on the first try (WPA2-CCMP, cloned BSSID). Still open.
   $RIG_HOST's mt76x0u (wlx02000000001b) also wedged after an OWE attempt.
   It returns no scan results and needs replugging.
3. p1: the board's auth and association to the mt7921u AP time out (`auth -> init 0x200`,
   `assoc -> init 0x400`) in retail and source alike, and the mt7921u failed to join the board's
   SoftAP six times. 1 retail and 3 source failures in 5 valid rounds plus 9 inconclusive
   attempts make the verdict `fail`. The board is not the problem: it decodes at 9.75 beacons/s
   with no FCS failures at 10 dBm, and the AP is heard at -39 dBm. The common element is the
   mt7921u (a USB 3 port at 5 Gb/s). Try it on a USB 2 port or an extension away from the board,
   rerun the acceptance job, then `rig-up p1`.

**Known AP limitation: v6a's mt7921e never advertises buffered frames in the TIM**
(`fixtures/idle-wake-01/README.md`, not published; 2026-11-29). With the board in power save,
the mt7921e holds unicast frames for it but leaves its AID bit clear in every beacon (0 of
23,807 beacons sniffed, in retail and ours alike). mac80211 never marks the station
PS_STA either, so the device does the buffering and nothing updates the TIM. The frames go
out only when the board next transmits with PM=0, usually its periodic traffic about every
60 s. So after 20 s idle the board is unreachable for tens of seconds on v6a, in retail and
ours alike. The ath9k_htc rigs (k1a, k6b) set the bit, and the board wakes within 2 to 104 ms
of the first beacon that has it set: every probe came back in under 0.3 s. This is the AP, not
the board.
- Run idle- and wake-sensitive tests (`run_ab.py --idle-cycles`, soak/reconnect recovery, long
  `/delay` gaps) on k6b or k1a.
- If they have to run on v6a, build the app with `CONFIG_APP_WIFI_PS_NONE=y`, which makes the
  board reachable at once. It then no longer tests power save.
- Other AP settings won't help. The rig AP is NetworkManager's AP mode, which runs through
  wpa_supplicant (hostapd is installed but unused). A shorter DTIM changes nothing when the
  bit is never set, and `ap_max_inactivity` is not involved, because the station stays
  associated.
- p1's mt7921u probably behaves the same way (not tested).

$BUILD_HOST's ath9k_htc (wlx020000000019) cannot be brought up: `ip link set up`
fails with EMSGSIZE ("Message too long"). Rebinding its USB device logged a
kernel timer warning, so try another port or a reboot rather than rebinding.

An OWE pair uses `C3-<Rig>-OWE-Open` and `C3-<Rig>-OWE` at BSSIDs `…:11` and
`…:12`. Those SSIDs are compiled in through `rig-env`. A sniffer is never
shared between rigs because nothing locks it. The pair needs a card that can
run two AP interfaces. ath9k_htc works. mt76x0u/x2u reject a second BSSID that
shares the first octet with the primary BSSID (`EBUSY`), because the vif index
comes from bits 2-4 of that octet. mt7921 supports only one AP, and
rtw88_8814au shows no interface combinations. $BUILD_HOST is in another
room but still hears $RIG_HOST's boards at about -65 dBm. It is also the main
build host, so its runner only queues runs and never builds.

Each rig's throwaway PSKs are in
`~/.local/share/c3-boardq/rigs/<rig>/psk.env` on its host. To use them:
`eval "$(ssh HOST cat .local/share/c3-boardq/rigs/RIG/psk.env)"`.

The primary AP card must stay managed by NetworkManager but idle, with no
saved Wi-Fi profiles bound to it. `capture-passive-pair.py` drives it with
`nmcli`, which needs the polkit rule
`/etc/polkit-1/rules.d/49-the owner-networkmanager.rules`. Sniffers may be listed
as unmanaged in `/etc/NetworkManager/conf.d/80-c3-boardq-sniffers.conf`.
`owe_pair.py` takes its card from NetworkManager for each run.

Bring up a new board with `tools/rig-provision.sh MAC backup|counter|txcheck|project`.
Run the steps on the board's host from the repository root.

- `backup` saves the original first 64 KiB under `local/boards/<MAC>/`.
- `project` flashes the project's bootloader and partition table, which has a 2.5 MB factory
  app. Vendor tables hold only 1 MB (or 1.25 MB per OTA slot), so the diagnostic boot-loops
  on them. The boards that came back from $RIG_HOST and $BUILD_HOST carried the stock 1 MB table.
- `txcheck COUNTER_MAC CHANNEL DBM` flashes only the stock softAP example's app at that
  channel and power, counts it for 30 s on the counter board (`rf-debug/scripts/rigcount.py`),
  then erases nvs/phy_init and puts the timer firmware back. A board passes at 8 beacons/s or
  more (nominal 9.77) with under 5% of its frames, and of all strong frames, failing FCS.
  Host sniffer cards are not used: the rtw88 Alfa is nearly deaf to 1 Mbps CCK, and the
  mt7601u and AR9271s drop most frames in monitor mode.
- `counter` flashes the counter firmware itself (only onto the counter board).

Results of 2026-11-28 (counter `02:00:00:00:00:0C`, `local/boards/<MAC>/txcheck-*.json` on
$RIG_HOST_2):

| Board | Ch | Power | Beacons/s | Own frames FCS-failed | Strong frames FCS-failed |
|---|---|---|---|---|---|
| 02:00:00:00:00:10 | 1 | 10 dBm | 9.75 | 0 / 476 | 0% |
| 02:00:00:00:00:0d | 6 | 10 dBm | 9.79 | 0 / 420 | 0% |
| 02:00:00:00:00:14 | 6 | 10 dBm | 9.75 | 0 / 352 | 0% |
| 02:00:00:00:00:10 | 1 | 20 dBm | 0.0 | 0 / 0 | 0% (fails, as expected) |

## Leases (hand reservations) and the gate

Anything that touches a rig or a registered board outside the queue (flashing, a serial session,
an app A/B, a bisection, RF debugging) takes a **lease** first and returns it afterwards:

    boardq.py --host $RIG_HOST hold S2 --by coord-32 --for 2h --reason "silicon conformance"
    boardq.py --host $RIG_HOST renew S2 --by coord-32 --for 1h      # from now; only the holder
    boardq.py --host $RIG_HOST release S2 --by coord-32 --note "idle image restored"
    boardq.py --host $RIG_HOST hold S2 --by coord-7 --for 1h --reason ... --wait 1800   # queue for it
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
                 "python": "$HOME owner/.espressif/python_env/idf6.1_py3.12_env/bin/python",
                 "note": "S3 oracle silicon board"},
                {"name": "XIAO", "mac": "02:00:00:00:00:15", "chip": "esp32s3", "gate": false,
                 "note": "mesh-listen logger"}]}

The port defaults to the Espressif USB-JTAG `by-id` path for the MAC; give `"port"` for other
adapters.
