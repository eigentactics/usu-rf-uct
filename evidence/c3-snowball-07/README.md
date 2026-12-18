<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 07: libpp.a, batch 1

`libpp.a` (cc2a0cf5) has 920 bodies. Before this batch 480 were outstanding:
- 459 `candidate`: 334 linked-reach-unshown, 89 reach-unclear, 31 rom-bound, 3 not-linked,
  plus 2 rom-bound partial;
- 21 `whole` but `partial`.

The coordinator asked for batches of about 100. This first batch came out at 13 bodies, all now
`whole`: 11 by the override method and 2 by trace. The section "Why so few" below explains the
size.

## Census

`census.json` summarises `tools/caller_census.py --archive libpp.a` for the 480 outstanding
bodies. Each body has its callers, roots, ESP-IDF references (C3 sources apart from other chips'
ROM linker scripts), ROM linkage and a group. Lists longer than 8 are cut, with a `_total`
count. The full dump stays local.

| Group | Bodies |
|---|---:|
| linked in the cumulative diagnostic (default or light-sleep build) | 138 |
| no C3 caller or reference | 194 |
| archive callers, not linked | 80 |
| ROM (ROM linker script or ROM ELF symbol) | 42 |
| `whole`, `partial` (strength only) | 21 |
| C3 source reference only | 5 |

"Linked" means the archive-out build of the cumulative Wi-Fi diagnostic links the body.
- The build is `tools/check-wifi-workloads.sh` with `C3_EXTRA_WORKLOADS`, `C3_CANDIDATE_WORKLOADS`
  and `C3_REACH_WORKLOADS`; `C3_LIGHT_SLEEP` added 4 more.
- That build links only what something calls.

## Rounds

All rounds used the same rig and setup:
- the lane's ESP32-C3 board, with the rig's USB Wi-Fi card as test AP;
- channel 6, WPA2, a throwaway SSID and PSK, AP at 0 dBm, board at 10 dBm or less;
- the diagnostic's existing phases (extra, candidate and reach workloads, SoftAP client);
- `tools/capture-passive-pair.py` with `--no-restore` and no sniffer.

The board's flash was saved before the first write.

| Round | Source image | Result | New libpp `whole` |
|---|---|---|---:|
| `libpp-cov-wpa2-softap-20261218T092604` | ours, `C3_COVERAGE` over libpp, 194 pass-through bodies excluded (`tools/coverage_unsafe.py`) | retail and source passed | 0 (see `offchan_in_progress` below) |
| `libpp-trace-wpa2-softap-20261218T093259` | ours with `tools/wrap_trace.py` trampolines (45 wrapped; control `phy_11p_set` empty) | both passed; 4 seen, 2 attributable | 2 (trace) |
| `libpp-romov-cov-wpa2-softap-20261218T094708` | ours with `C3_ROM_OVERRIDE` and coverage (libpp plus rom-override sources) | both passed | 11 (override) |

The ROM-override image's first run, at 20261218T094016, had a flake and is not used:
- retail failed "no reconnect" after the workload's deliberate disconnect: the station did not
  rejoin the test AP in time;
- the source image passed the same run;
- the rerun above passed both.

**Override method.** These 11 bodies ran as C only in the `C3_ROM_OVERRIDE` image: lmacProcessTxTimeout,
lmacDiscardFrameExchangeSequence, ppEnableQueue, RC_GetDuration, RC_GetAckTime, RC_GetCtsTime,
hal_mac_rx_get_last_dscr, hal_mac_is_txq_valid, hal_mac_set_txq_invalid, hal_mac_txq_disable and
hal_mac_tx_set_cca.
- In a default image, mask-ROM `ppTask` and the pp timer table do not reach our copies.
- The reach is therefore recorded as `reached-romov-libpp.json`, which `tools/reach_receipts.py`
  reads as method `override` (`rom_override.REACHED` and `OVERRIDE_RUNS`), not as coverage.
- That round's directory has its `run.json` and `outcome.json` only.
- `lmacDisableTransmit` and `hal_crypto_get_key_entry` were reached by trace in the default image.

`offchan_in_progress@lmac.o` was entered in the default coverage round. Its symbol name is
ambiguous: `collect` refuses name attribution for such bodies under coverage and override. So it
stays `candidate` until a trace round attributes it by address.

## Why so few

The cumulative image links 138 of the candidates, but the workload calls very few of them.
- **Mask-ROM dispatch.** Many are handlers dispatched from mask-ROM `ppTask` or the pp timer table.
- **Features the workload never turns on:**

  | Feature | Bodies |
  |---|---:|
  | BLE+Wi-Fi coexistence power-save slices | 16 |
  | TBTT, TSF and "dream" timers | 15 |
  | beacon monitor and miss | 13 |
  | connectionless wake | 6 |
  | beacon offset | 8 |
  | noise check | 6 |
  | FTM and CSI | 8 |
  | lmac TX-error paths | 9 |

The next batch adds small opt-in feature workloads for these (coordinator ruling 2026-12-18). All
use channel 6, 10 dBm or less and our own AP:
- coexistence power save with BLE advertising (no scan);
- beacon miss, by taking our AP down for about 10 s;
- maximum modem sleep with a listen interval;
- connectionless wake with ESP-NOW broadcast from a single board;
- CSI, counting frames only;
- the WPA3/PMF AP profile.

FTM (needs a responder), LR rates and the lmac error paths are open debt unless they come for free.

## For the coordinator: out-of-fence candidates

The override round also entered 11 candidates in libnet80211, the Rust lane's fence. They are not
promoted here. Each is listed with its first caller:
- ampdu_dispatch_all (ieee80211_ampdu_reorder)
- ampdu_dispatch_as_many_as_possible (ieee80211_ampdu_reorder)
- ampdu_dispatch_movement (ampdu_dispatch_upto)
- ampdu_dispatch_upto (ieee80211_ampdu_reorder)
- chm_is_at_home_channel (ieee80211_mgmt_output)
- ieee80211_align_eb (ieee80211_encap_esfbuf)
- ieee80211_ampdu_start_age_timer (ieee80211_ampdu_reorder)
- ieee80211_crypto_encap (ieee80211_encap_esfbuf)
- ieee80211_gettid (sta_input)
- ieee80211_set_tx_desc (ieee80211_send_probereq)
- ieee80211_set_tx_pti (ieee80211_send_probereq)

## Commands

```sh
# images (build host; rig layer with throwaway SSIDs/PSKs, not committed)
C3_EXTRA_WORKLOADS=ON C3_CANDIDATE_WORKLOADS=ON C3_REACH_WORKLOADS=ON C3_SOFTAP_CLIENT=ON C3_MAX_TX_POWER_DBM=10 \
  C3_COVERAGE=ON C3_COVERAGE_ARCHIVES="libpp.a;$(python3 -B tools/coverage_unsafe.py libpp.a --exclusions | tr '\n' ';')" \
  tools/check-wifi-workloads.sh                                          # coverage image
tools/wrap_trace.py --elf <coverage ELF> --archive libpp.a --stems <pass-through stems> --control phy_11p_set \
  --first-caller --out <wrap dir>                                         # then C3_WRAP_TRACE_DIR=<wrap dir>
C3_ROM_OVERRIDE=ON C3_COVERAGE=ON C3_COVERAGE_ARCHIVES="libpp.a;rom-override;<exclusions>" tools/check-wifi-workloads.sh
# rig
tools/capture-passive-pair.py --channel 6 --security wpa2-ccmp --softap-client --ap-tx-power 0 --no-restore ...
tools/coverage_report.py / tools/wrap_trace_report.py --tail-chains; tools/reach_reduce.py
tools/reach_receipts.py promote --fixture c3-snowball-07 --archive libpp.a --date 2026-12-18 --label "C3 snowball 07"
```

Each image set (retail plus source) took about 5 minutes to build on the build host, and each
paired round about 5 to 6 minutes on the board.
