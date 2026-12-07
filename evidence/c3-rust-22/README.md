<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 22: re-earning ports whose objects changed

The fixes for the independent cross-model review (F-01 `scan_parse_beacon`, F-02
`ieee80211_parse_rsn`, F-03 `ieee80211_regdomain_update`), the full-size `g_ic` declaration
(F-05) and the `get_channel_max_bandwidth` strict-log fix changed 14 graded Rust objects. Nine of
them were `whole`, and a Rust reach receipt binds the exact object a board run observed, so those
nine had to be reached again on the new objects. This run uses the method of
`evidence/c3-rust-21` unchanged: every port's untraced build must reproduce its receipt hash
before its traced twin is linked, and the probes record into the `C3_COVERAGE` first-caller table.

## The two images

| | Retail reference | Rust image |
|---|---|---|
| `C3_NET80211` | `retail` | `rust`, with `C3_NET80211_TRACE=ON` |
| Workload | extra, candidates-01, candidates-02, reach, scan-profile phases | same |
| Wi-Fi cap | 10 dBm | 10 dBm |
| Linked bodies | retail libnet80211 | 544 Rust, 289 C bridge, five named platform overrides |

- Rust image audits: 0 wrong owners, 0 retail libnet80211 sections, 0 panic symbols, 0 placement
  findings.
- The generated sdkconfig and the set of non-net80211 owners are identical to the retail reference.

## The run

One paired open-network run: channel 1, AP fixed at 0 dBm (read back as 0 dBm), retail first.
- Both scenarios passed in 167.7 seconds.
- All 161 `CAND` lines and the scan profiles matched.
- Every host action exited 0 in both scenarios: the block-ack query, the DELBA teardown, and four
  AP-to-board traffic steps (2 × 1,200 and 2 × 900 frames, no send errors).
- The board was restored to its timer image afterwards (`timer_check=pass`) and the AP brought down.

## Attribution (`tools/audit_c3_net80211_reach.py`)

| | Ports |
|---|---:|
| Linked traced ports | 544 |
| Reached from an attributed caller | 370 |
| Whole ports with changed objects, reached again on the new object | 9 of 9 |
| Previously `candidate`, promoted to `whole` here | 3 (`sta_input`, `sta_recv_assoc`, `sta_rx_eapol`) |
| Return address not attributed (ROM or ambiguous dispatcher) | 11 |

The nine re-earned ports: `ampdu_tx_stop`, `esp_wifi_set_channel`, `get_channel_max_bandwidth`,
`ht_recv_action_ba_addba_response`, `ieee80211_regdomain_update`, `scan_add_ssid.isra.0`,
`scan_parse_beacon`, `scan_profile_check` and `wifi_nvs_commit`. Their receipts keep only
observations of the current object (`promote_reach.py`).

`link-audit.json` holds the image hashes, linked object names and addresses, the graded and traced
object hashes, and each reached port's first caller and call site. Serial logs, host actions and
hardware identity stay private.
