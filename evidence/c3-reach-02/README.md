<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 02: Wi-Fi depth with AP-to-board traffic, power save, TX power and fixed rates

This is one paired board round on a C3 SuperMini against the host test AP on channel 1. The board
was capped at 10 dBm and the AP card fixed at 0 dBm. The retail image ran first, then the source
image, with the same workload. Both passed, in 173.3 s.

## Workload

The round ran the extra, candidates-01 and candidates-02 phases, then the new `C3_REACH_WORKLOADS`
phase (`tools/leaf-campaign/reach_workloads.c`):
- minimum- and maximum-modem power save held for beacon tracking, with host traffic arriving
  while the board slept and uplink sent from sleep;
- TX power stepped down from the 10 dBm cap, with uplink at each step;
- uplink at fixed legacy, 11b and HT rates;
- passive per-channel scans of channels 2-6, and receive-only channel changes. Both run only in
  STA mode, which is checked before and after every change. All transmissions stayed on channel 1.
- a Wi-Fi stop and start, then reconnect.

This is the first public-tree round with AP-to-board traffic, because `tools/rig_traffic.py` is
now present. Every host step completed: four traffic bursts, plus the aggregation-status and DELBA
steps, in both images. The board received 900 and then 1,568 downlink frames, and opened and closed
the AP's block-ack session towards it.

All 161 `CAND` lines matched retail line by line. Among them, the TX-power read-back matched at
every step (40, 34, 28, 20, 8 and 40 quarter-dBm).

## Images and audits

The source image is the archive-out build from branch `claude/c3-reach` at e86dc422, a merge of
main 3091ccc8. `audits.json` records the image hashes and the audit verdicts:
- 1,600 linked ledger bodies, with 0 retail-owned;
- 0 bytes of retail Wi-Fi code;
- every archive marked out is absent;
- graded-built, shadow and data audits: 0 findings.

The leaf-campaign caller audit passed.

Instrumentation is the same as c3-reach-01: `C3_COVERAGE` over libpp, libphy, libcoexist and
libcore. Naked bodies and pass-through bodies (`tools/coverage_unsafe.py`) are left uninstrumented.

## Result

The round gave 16 new candidates a first caller, all of them libpp bodies. 15 became whole
(block-ack RX agreement and teardown, fragment detection, A-MPDU regression, fixed-rate control,
keep-alive and TX-error paths, and `esp_wifi_internal_free_rx_buffer` in `if_hwctrl.o`). The
sixteenth, `offchan_in_progress` in `lmac.o`, shares its name with another ledger body and is not
credited. (An earlier version of this paragraph called `esp_wifi_internal_free_rx_buffer` a
libnet80211 body left to the Rust lane; it is a libpp body and its reach receipt cites this round.)

**What the published files record.** `outcome.json` has the pass verdicts and the run time, and
`coverage.json` the reached bodies. The downlink frame counts, the block-ack session, the 161
matching `CAND` lines, the TX-power read-back values, the caller-audit result and the board's
10 dBm cap are from the unpublished serial log and build records.

Files follow c3-reach-01: `run.json`, `outcome.json` and `coverage.json` per round, from
`tools/reach_reduce.py`. Serial logs and local identifiers are not published.
