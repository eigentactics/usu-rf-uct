<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 03

The cumulative Wi-Fi diagnostic linked 48 of the 60 Rust ports while leaving the retail radio
archives out of the source image. The other 12 new ports are dependency helpers whose callers
require candidate-03, WPS, or enterprise workloads unavailable on this bench; they were not forced
into the image without a linked caller. Both the retail and source images were capped at 10 dBm and
passed the channel-1 open-network workload, including the first two candidate-reach phases.

The Rust entry probes observed 26 ports from attributable linked callers. Eight of the new ports
gain their first Rust-specific hardware reach receipt from this run; all 18 previously reached
ports were observed again. The other 34 ports remain candidates. The reduced link audit contains
only image hashes, linked object names, code addresses, and caller attribution. Serial logs and
local machine, interface, network, and board identifiers are deliberately not published.
