<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 02

The cumulative Wi-Fi diagnostic linked all 35 Rust ports while leaving the retail radio archives
out of the source image. Both the retail and source images were capped at 10 dBm and passed the
open-network workload, including the first two candidate-reach phases.

The Rust entry probes observed 18 ports from attributable linked callers. Seventeen gain their
first Rust-specific hardware reach receipt from this run; `chm_get_band_from_chan` was already
`whole` from the earlier trace. The other 17 ports remain candidates. The reduced link audit
contains only image hashes, linked object names, code addresses, and caller attribution. Serial
logs and local machine, interface, network, and board identifiers are deliberately not published.
