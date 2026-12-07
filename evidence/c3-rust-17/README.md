<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust CCMP, input and hostap batch 17

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.
>
> "Deny ... under Clippy" below means the modules declare the `#![deny]` attributes. No check ran
> Clippy until the sweep of 2026-12-06 (`docs/c3-rust-safety.md`).

This batch adds 21 differentially graded Rust bodies in three focused modules: both CCMP bodies,
three input/security selectors, and sixteen hostap helpers. The modules deny panicking indexing,
unchecked arithmetic and unwraps under Clippy; raw radio layouts and callback tables are confined
to documented unsafe ABI boundaries.

The selectable implementation now contains 477 of 1,222 bodies, leaving 745 bodies in its explicit
reconstructed-C bridge. The archive build independently reproduced all 477 published objects. In
the final image, 365 Rust bodies and 355 bridge bodies were live, alongside five expected platform
overrides. The ownership audit found no wrong owner, surviving retail `libnet80211` section, or
Rust panic symbol. Generated configuration and non-net80211 input owners matched reconstructed C.

One paired open-network run used reconstructed C followed by Rust. Both images were capped at
10 dBm; the AP used channel 1 at 0 dBm. Both scenarios passed in 20.6 seconds. The timer image then
passed its self-check, the transient AP profile was deleted, and the AP interface was explicitly
left administratively disconnected. This functional run did not enable the trace-specific
candidate workload, so it supplies no new Rust caller receipts and all 21 additions remain honest
`candidate` entries. Raw logs and local machine, interface, network and board identifiers are not
published.
