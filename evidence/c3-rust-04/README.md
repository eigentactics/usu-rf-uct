<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 04

The cumulative Wi-Fi diagnostic linked 81 of the 110 Rust ports while leaving the retail radio
archives out of the source image. Twenty-nine ports were omitted because the final image had no
attributable non-probe path to them. Ownership, original-section removal, graded-source, shadow,
data, archive-out, placement, and linked-caller audits passed for every selected port.

The paired retail/source run used the open-network and first two candidate-reach phases on channel
1. Both images were capped at 10 dBm, the test AP was fixed at 0 dBm, and both scenarios passed.
The Rust entry probes observed 47 ports from attributable linked callers. Twenty-one ports gain
their first Rust-specific hardware reach receipt from this run; all 26 previously reached ports
were observed again. The other 63 ports remain candidates.

The reduced link audit contains only image hashes, linked object names, code addresses, and caller
attribution. Serial logs and local machine, interface, network, and board identifiers are
deliberately not published.
