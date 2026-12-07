<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3 MAC 4b: board evidence for the port-glue fixes

Date: 2026-12-06. The board is one ESP32-S3 SuperMini. The test AP is the lane's own:
- an AR9271 card fixed at 0 dBm;
- WPA2 with a throwaway key;
- channel 6.

The boards were capped at 10 dBm. The ESP-NOW peer is an ESP32-C3 running retail firmware, with its TX
power also capped at 10 dBm. Channel 11 was never used.

What this tests: our pure-C Wi-Fi MAC on the S3, before and after the deliverable 4b fixes.
- **D1** (`pm_process_tim`, 4a33f68a).
- **D2-D9, L1, L2, S2** (3c2a0557): arguments and results lost between our C and the windowed Xtensa ABI.

The tier-1 glue check (`targets/esp32s3/glue`) found these bugs statically, against Espressif's retail S3
objects. This directory holds the board side.

## The idle soak (the reachability anomaly)

**Workload** (`targets/esp32s3/phy_ab/run.sh`): flash, join the AP, 10 s idle, then 30 HTTP hello requests,
2 × 256 KiB blobs and 5 echoes; then 3 idle cycles of 10 s, each followed by a probe. The ESP-IDF default
modem sleep (`WIFI_PS_MIN_MODEM`) is on, and the host captures ARP.

The images are coex-station, relinked by `build_radio.py`. The three images with our MAC are the
same app with the same strong libphy and libcoexist, and differ only in the MAC:
- **retail:** labelled `retail coex-station` in the outcome files. `targets/esp32s3/phy_ab/README.md`
  defines `retail.bin` as the build with every Espressif blob, and `docs/esp32s3-deployment.md`
  calls this image "retail itself". By those definitions it differs from the other three in
  libphy and libcoexist as well as in the MAC; the files here do not record which libphy and
  libcoexist it linked.
- **pre4b:** our MAC before 4b (labelled `unfixed` in soak-1).
- **fixed (D1 only):** our MAC at 4a33f68a.
- **glue:** our MAC with every 4b fix, at 7b671e56.

| Image | Failed runs | Runs where the dozing board missed a unicast ARP probe |
|---|---|---|
| retail | 0 / 36 | 0 / 36 |
| pre4b | 9 / 36 | 12 / 36 |
| D1 only | 1 / 12 | 1 / 12 |
| **glue (all fixes)** | **0 / 24** | **0 / 24** |

These are three soaks of 12 rounds each (`soak-1`, `soak-2`, `soak-3`), with the images interleaved in
every round.
- glue 0/24 vs pre4b 9/36 failed runs: one-sided Fisher exact p = 0.006.
- glue 0/24 vs pre4b 12/36 missed probes: p = 0.0009.

**What a failure is.** After the idle, the host's neighbour entry for the board is stale, so the host sends
3 unicast ARP probes, 1 s apart.
- A healthy board, retail or ours, answers the first one in about 0.1-0.2 s.
- In every failed run, none of the 3 was answered. The host then falls back to broadcast ARP, and the
  HTTP requests fail with "No route to host" for about 45 s.
- On this AP, broadcast is not delivered to a dozing station for retail either. A separate probe that
  forced broadcast resolution took about 45 s for retail and for our MAC alike (40 probes each). So the
  only discriminating event is the unanswered unicast probes.
- A run can miss probes and still pass, if the reply comes before the load starts. That's why the second
  column can exceed the first.

**What this shows.**
- D1 alone did not remove the failure (1/12).
- The full set of glue fixes did (0/24), and that image otherwise matched retail: 0 probe failures, 0
  load failures.

Which of D2-D9 carried the remaining effect is not isolated. D4 (`pm_on_data_tx`: TX-path power
management running on stale arguments) is the likely one, but that is a hypothesis.

**The recommended configuration** (`soak-radio`, the same workload, 12 rounds). This is retail MAC
with our `strong` libphy and all of libcoexist, built at 7b671e56 (the `ours_radio` image). It had 0/12
failed runs, 0 missed unicast probes, and 0 probe or load failures; retail had 0/12. It is the
configuration `docs/esp32s3-deployment.md` recommends.

## ESP-NOW (D2, D5, D6)

The images are `apps/espnow-pair`, built by `targets/esp32s3/phy_ab/build_espnow.sh`, with:
- `CONFIG_APP_ESPNOW_PS`: modem sleep, a 25 ms wake window and a 100 ms wake interval;
- our MAC before the glue fixes (f580a848) and after them (410dea6d), each with strong libphy;
- no libcoexist, because the app has no Bluetooth.

The image hashes are in `espnow-images.sha256`.

| Run | What it exercises | Result (3 rounds per image) |
|---|---|---|
| `espnow-sender`: the S3 re-initialises ESP-NOW (`reinit`), then sends 6 phases of 1000 frames (unicast open and encrypted, broadcast; paced and burst) to the C3, which echoes | D5 (TX callback registration at `esp_now_init`) and D6 (unregistration at deinit) | no difference between retail, unfixed and fixed beyond run-to-run spread: every `reinit` rc 0, every send callback received, and in the complete runs unicast loss 0 and broadcast loss 2.5 to 8.7 %. Median RTT varies several-fold between runs of one image (burst unicast: retail 71 to 235 ms, unfixed 175 to 386 ms, fixed 175 to 853 ms). The fixed image has 2 complete runs for phases 4 to 6 |
| `espnow-dozing-receiver`: the C3 sends 500 and 200 paced unicast frames to the S3, which has power save on and is not connected to an AP | D2 (the connectionless wake window) | no difference between retail, unfixed and fixed beyond run-to-run spread: 98.5 to 100 % received and echoed per phase |

One sender run (fixed, round 3) did not complete. Two serial lines merged, and the driver's RTT parser
failed on them; the board did nothing wrong. The parser now tolerates this (`bench/app-ab/test_espnow_ab.py`).

**D2, D5 and D6 were not observable on this board.**
- D5/D6: in this build, the stale window registers that the unfixed thunks pass on apparently held
  workable values, so registration worked ("register luck", as the audit found for L1).
- D2: the disconnected, power-saving receiver evidently did not doze through windows in this setup, or
  the sender's retries covered the gaps, so the wake-window path was never decisive. A discriminating
  D2 test needs the S3 associated to an AP in modem sleep while it receives ESP-NOW. It was not run.

These three fixes therefore rest on the static evidence: the glue check against retail S3, and the
controls in `tools/test_s3_glue.py`. The board shows no regression from them.

**Not tested on the board:** D3 (the TXOP path with an 11g WMM peer), D7 (WMM TXOP limits), D8 (SoftAP
with PMF), D9 (an FTM initiator), L1, L2 and S2. Each rests on the static check.

## Files

| File | Holds |
|---|---|
| `soak-N/outcome.json`, `soak-radio/outcome.json` | Per run: round, image and its .bin SHA-256, outcome, HTTP load counts (failures by error class), idle probes, disconnects, resets, panics, and the ARP summary from the start of the idle phase (`targets/esp32s3/phy_ab/soak_reduce.py`). Plus totals per image. |
| `espnow-*/outcome.json` | Per run: pair, the two images' SHA-256, `reinit` return codes, and per phase the frames sent, send callbacks, frames received and echoed, loss and median RTT (`targets/esp32s3/phy_ab/espnow_reduce.py`) |
| `espnow-images.sha256` | The ESP-NOW images |

Not kept: serial logs, captures, the boards' and the AP's addresses, the SSID and the key. Those stay
in the lane's local evidence.
