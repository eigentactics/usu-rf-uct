<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust safety-architecture batch 15

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.
>
> "Deny ... under Clippy" below means the modules declare the `#![deny]` attributes. No check ran
> Clippy until the sweep of 2026-12-06 (`docs/c3-rust-safety.md`).

This batch adds 20 differentially graded Rust bodies in five focused modules. It completes the
eight-body vendor-IE member and the four previously unported action bodies, then adds protocol,
HMAC diagnostic, and legacy WEP/TKIP framing bodies. The new modules deny panicking indexing,
unchecked arithmetic, and unwraps under Clippy; raw layout access is confined to documented unsafe
ABI boundaries. New receipts bind an aggregate digest of every Rust source module in the build.

The selectable implementation now contains 434 of 1,222 bodies, leaving 788 bodies in its explicit
reconstructed-C bridge. The archive build independently reproduced all 434 published objects. In
the final image, 336 Rust bodies and 384 bridge bodies were live, alongside five expected platform
overrides. The ownership audit found no wrong owner, surviving retail `libnet80211` section, or
Rust panic symbol. Generated configuration and non-net80211 input owners matched reconstructed C.

One paired open-network run used reconstructed C followed by Rust. Both images were capped at
10 dBm; the AP used channel 1 at 0 dBm. Both scenarios passed in 20.6 seconds. The timer image then
passed its self-check, the transient AP profile was deleted, and the AP interface was explicitly
left administratively down. Raw logs and local machine, interface, network, and board identifiers
are not published.
