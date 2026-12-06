<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 RF debugging tools and the SuperMini USB finding (2026-11-28)

## Finding

The rig boards are ESP32-C3 **Super Mini** (V1601). At the default 20 dBm TX power, while
connected to a host by an ordinary USB **data** cable, about half of their transmitted
frames arrive FCS-corrupted. Beacons, which are sent once with no retry, are nearly all lost;
retried frames get through sometimes. This is what made boards look "dead" (about 3% of
beacons), made the $RIG_HOST rigs' diagnostic never associate, and made results depend on
cabling and placement.

How each candidate cause was ruled in or out (adventure board `02:00:00:00:00:0C`, 20 dBm,
counted by a second C3 a few cm away):

| Arrangement | Beacons decoded per second | FCS-corrupted |
|---|---|---|
| USB data cable to a host ($RIG_HOST_2), enumerated | 0.1–1.5 | ~50% |
| same, C3 detached from the bus (D+ pull-up dropped, no USB traffic) | 0.1 | bad |
| bench 3.3 V into the 3V3 pin, no USB | 9.8 | 0 |
| bench 5 V into the 5V pin (on-board LDO in path), no USB | 9.8 | 0 |
| bench 5 V + USB cable plugged into the board, far end connected to nothing | 9.4 | 0 |
| power-only USB cable to $RIG_HOST_2 (no D+/D−) | 9.8 | 0 |
| **USB data cable with an integrated ferrite, enumerated** | **9.8** | **0** |
| TX power 15 / 10 / 5 / 2 dBm on the ordinary data cable | 9.3 / 9.7 / 9.8 / 9.2 | 2% / 0 / 0 / 0 |
| 220 µF + 10 µF across 3V3/G (retired board `02:00:00:00:00:0d`), ordinary data cable | 1.9 | bad |

Also ruled out:
- **Receiving:** the same board decodes the good board's frames with 0 errors.
- **Crystal:** steady-state offset is within 2 ppm of the good board (ppm probe).
- **Channel busy:** beacons were still lost inside a Faraday can, where the busy fraction was 0%.
- **net80211/lmac:** they report about 10 beacons/s submitted and sent, with no retries and no hang.

**Mechanism (inferred):** at full power, RF couples into the USB data lines. A cable whose
D+/D− are terminated at a host carries common-mode RF and becomes part of the antenna system.

**Fixes:**
- use ferrite USB cables (or snap-on ferrites at the board end) on rig boards;
- or cap TX power at about 15 dBm, in both the retail and the reconstructed image so A/B stays equal.

Boards earlier marked DOWN for "~3% beacons" were probably fine.

## Instruments

Every firmware is a small ESP-IDF v6.1.1 app built against the retail blobs. Copy it into a
fresh project (the `softAP` example or a bare project) to build it.

- **`rig-counter/`:** the standing receive-only counter that `rig-provision.sh txcheck` uses
  ($RIG_HOST_2's ferrite-cabled `02:00:00:00:00:0C`). Wi-Fi mode NULL, promiscuous, FCS
  failures included. Each second it prints a `CNT` line (window length, all/failed/strong
  frames) and one `TX` row per transmitter heard intact: beacons, probe responses, good and
  FCS-failed frames with that addr2, and mean RSSI. A console line `ch N` retunes it, so one
  board serves every channel. `scripts/rigcount.py PORT --channel N --bssid B` turns the
  reports into a pass/fail summary. Calibration on channel 11, 2026-11-28: The lab AP at
  9.6 beacons/s, 0 failed frames.
- **`beacon-counter/`:** promiscuous counter on channel 6. Prints per-transmitter beacons,
  probe responses and RSSI each second. Calibrate it against neighbour APs (nominal
  9.77 beacons/s); this is the trustworthy instrument. Host sniffer cards are not: the
  rtw88 Alfa ignores 1 Mbps CCK, and the mt7601u and $RIG_HOST's AR9271s drop most frames.
- **`fcs-counter/`:** the same counter, but it also takes FCS-failed frames (`WIFI_PROMIS_FILTER_MASK_FCSFAIL`,
  `rx_state != 0`). It reports frames from the DUT address (good and failed) and all strong
  frames (RSSI ≥ −55 dBm, so from a board a few cm away), good and failed.
  The DUT address is hard-coded; edit it.
- **`busy-counter/`:** an open SoftAP plus a task that arms and reads the baseband CCA counters
  (`phy_set_cca_cnt` / `phy_get_cca_cnt` from libphy; the semantics come from our
  reconstruction). `c0` is elapsed 80 MHz ticks and `c1` is busy ticks.
- **`beacon-path/`:** linker `--wrap` instrumentation of the retail beacon path:
  - `ieee80211_hostap_send_beacon_process` (ticks);
  - `ic_tx_pkt` from inside a tick (submissions and return codes);
  - `ieee80211_hostapd_beacon_txcb`, wrapped only on the call from `pm.o`.

  Add the three `-Wl,--wrap=` flags from `main.CMakeLists.txt`. It optionally calls
  `esp_wifi_statis_dump()` for the lmac TX/HW counters. Variants:
  - `beacon_wrap_txpower_sweep.c` steps max TX power 20/15/10/5/2 dBm every 10 s;
  - `usb_detach_cycle.c` detaches from the host for 20 s at a time. Clearing `USB_PAD_ENABLE`
    alone is not enough; the D+ pull-up must be overridden off.
- **`ppm-probe/`:** listens on channel 6 and fits each AP's beacon TSF against the local receive
  time. Prints this board's crystal offset relative to each AP in ppm (residual ≈ 0.6 µs).

Scripts (run on the host with the boards):
- `scripts/rigcount.py`: the rig counter's 30 s TX-check summary (beacons/s and FCS-failure
  fractions per transmitter; exit status is the verdict).
- `scripts/c3probe.py`: stdlib-only live dashboard (DUT busy %, DUT beacons on air, reference
  AP) with CSV logging and location labels. Used on the a laptop for a walk around the lab.
- `scripts/sweep.py`: correlates the TX-power sweep with the FCS counter.
- `scripts/count20.py`: a 30 s FCS-counter summary.
- `scripts/padmeasure.py`: the FCS counter classified by whether the DUT is present on USB (host-side polling).

The original rig board (p11) was borrowed as the counter several times. Each borrow followed
the same pattern:
1. write `rigs/p11/down` with the reason;
2. flash the counter at 0x10000;
3. restore with `capture-passive-pair.py --restore-only --restore rigs/p11/restore.bin`;
4. check for `timer_check=pass`;
5. move the down mark aside.
