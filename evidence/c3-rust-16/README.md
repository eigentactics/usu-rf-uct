<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust input and crypto batch 16

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.
>
> "Deny ... under Clippy" below means the modules declare the `#![deny]` attributes. No check ran
> Clippy until the sweep of 2026-12-06, which found one violation of a declared deny in
> `ieee80211_action_vendor.rs`, since fixed (`docs/c3-rust-safety.md`).

This batch adds 22 differentially graded Rust bodies in four focused modules. It completes the
13-body vendor-action member (12 of its bodies are new in this batch) and the GCMP and SMS4 cipher members, and ports six bodies from the
shared crypto member. The modules deny panicking indexing, unchecked arithmetic, and unwraps
under Clippy; raw radio layouts and callback tables are confined to documented unsafe ABI
boundaries.

The selectable implementation now contains 456 of 1,222 bodies, leaving 766 bodies in its explicit
reconstructed-C bridge. The archive build independently reproduced all 456 published objects. In
the final image, 345 Rust bodies and 375 bridge bodies were live, alongside five expected platform
overrides. The ownership audit found no wrong owner, surviving retail `libnet80211` section, or
Rust panic symbol. Generated configuration and non-net80211 input owners matched reconstructed C.

One paired open-network run used reconstructed C followed by Rust. Both images were capped at
10 dBm; the AP used channel 1 at 0 dBm. Both scenarios passed in 20.6 seconds. The timer image then
passed its self-check, the transient AP profile was deleted, and the AP interface was explicitly
left administratively down. Raw logs and local machine, interface, network, and board identifiers
are not published.
