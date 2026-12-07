<!-- SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> -->
<!-- SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 -->

# ESP32-C3 selectable libnet80211 evidence

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the commit of this note.

The diagnostic firmware was built with each `C3_NET80211` selection. The generated plan covers all
50 members and 1,222 bodies in the pinned ESP-IDF `libnet80211.a`. The Rust plan contains 349
receipt-bound Rust bodies and an explicit 873-body reconstructed-C bridge; the C plan bridges all
1,222 bodies. Every Rust object was rebuilt separately and matched its published
`object_sha256` before being inserted into `libnet80211_rust.a`.

The final-map ownership audit reported:

| Selection | Linked ledger bodies | Rust | C bridge | Platform overrides | Wrong owners | Retail sections |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| retail | 728 | 0 | 0 | 5 | 0 | 0 |
| C | 720 | 0 | 715 | 5 | 0 | 0 |
| Rust | 720 | 300 | 415 | 5 | 0 | 0 |

The 49 planned Rust bodies not shown in the live Rust column were not linked by this diagnostic.
The Rust archive contains no symbol naming panic machinery. Generated sdkconfig JSON is identical
for all three selections, and the final maps have identical sets of non-net80211 input owners.

An initial board attempt found that a weak reference did not extract the one-body reconstructed
`wifi_assert` member, although retail's coarse member pulled the fallback incidentally. The link
plan now forces the same 19 weak fallbacks present in the retail image while retaining four strong
ESP-IDF overrides. The ownership audit rejects a missing required fallback; the corrected call
resolves to the selected archive.

The corrected images were built with the ESP32-C3 TX-power setting at 10 dBm. One controlled board
session ran retail, C and Rust against an open channel-1 AP at 0 dBm. All three diagnostics passed.
The runner then restored the timer image (`timer_check=pass`) and left the AP down.
