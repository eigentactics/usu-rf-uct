<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust input, power, RFID and CCMP batch 18

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.

This batch adds twenty independently graded Rust bodies. It completes the power, RFID and CCMP
archive members in the selectable implementation and brings the input member to 22 of its 23
bodies (`ieee80211_setup_lr_rates` is still C). The Rust ledger now contains 497 of the
1,222 libnet80211 bodies, leaving 725 bodies in its explicit reconstructed-C bridge. The default
archive build links 376 Rust bodies and 344 bridge bodies, alongside five expected platform
overrides. Its ownership audit found no wrong owner, surviving retail libnet80211 section or Rust
panic symbol.

One workload-matched open-network run compared the complete reconstructed-C archive with the Rust
selection. It enabled the candidates-01, candidates-02 and reach phases. Both images were capped
at 10 dBm; the AP used channel 1 at 0 dBm. Both scenarios passed in 167.4 seconds, all 161 stable
candidate/reach result lines matched, scan profiles matched, and every requested host traffic,
aggregation and DELBA action completed successfully. The workload images retained 426 Rust bodies
and 407 bridge bodies, with zero ownership or placement findings.

The timer image passed its self-check after the run, the transient AP profile was deleted, and the
AP interface was left administratively disconnected. The complete-archive objects in this run
were the receipt-bound uninstrumented objects, so the run supplies functional parity but no new
per-body Rust caller receipts. Raw logs and local machine, interface, network and board identifiers
are not published.
