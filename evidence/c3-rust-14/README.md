<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust scan-member completion 14

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.

This batch adds 26 differentially graded Rust bodies and completes all 61 bodies in
`ieee80211_scan.o`. The selectable Rust implementation now contains 414 of 1,222 bodies, leaving
808 bodies in its explicit reconstructed-C bridge.

The archive build independently reproduced all 414 published objects and rejected any object
whose bytes differed from its receipt. In the final image, 328 Rust bodies and 392 bridge bodies
were live, alongside five expected strong platform overrides. The ownership audit found no wrong
owner, no surviving retail `libnet80211` section, and no Rust panic symbol. Generated configuration
and the linked non-net80211 input-owner set remained identical to the reconstructed-C image.

One paired open-network run used the reconstructed-C image followed by the Rust selection. Both
images were capped at 10 dBm; the AP used channel 1 at 0 dBm. Both scenarios passed in 20.6 seconds.
Afterward the timer image passed its self-check, the transient AP profile was deleted, and the AP
interface was left administratively down. Raw serial logs and local machine, interface, network,
and board identifiers are not published.
