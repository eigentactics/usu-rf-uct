<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust HT and station batch 20

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.

This batch adds 51 independently graded Rust bodies from two linked libnet80211 members: 31 HT,
block-ack and aggregation bodies from `ieee80211_ht.o`, and 20 station helpers from
`ieee80211_sta.o`. Five much larger station receive and state machines from the initial selection
were returned to the queue rather than included unfinished. The Rust ledger now contains 599 of
the 1,222 libnet80211 bodies, leaving 623 bodies in its explicit reconstructed-C bridge.

The workload build enabled the candidates-01, candidates-02, reach and scan-profile phases. The
complete Rust/C-bridge image linked 525 Rust bodies and 308 bridge bodies alongside five expected
platform overrides. The complete reconstructed-C image linked 828 C bodies alongside the same
five overrides. Both ownership audits found no wrong owner or surviving retail libnet80211
section; the Rust archive contained no panic symbol. Both placement audits had no findings, and
the generated configurations and non-net80211 owners were identical. Both images were explicitly
confirmed at the 10 dBm Wi-Fi maximum before flashing.

One workload-matched open-network run compared the complete reconstructed-C archive with the Rust
selection. The AP used channel 1 at 0 dBm. Both scenarios passed in 167.6 seconds, all 161 stable
candidate/reach result lines matched, and the scan profiles matched. Every requested host traffic,
aggregation and DELBA action completed successfully.

The timer image passed its self-check after the run, the transient AP profile was deleted, and the
AP interface was left administratively disconnected. These complete-archive objects were the
receipt-bound uninstrumented objects, so this run supplies functional parity but no new per-body
Rust caller receipts. Raw logs and local machine, interface, network and board identifiers are not
published.
