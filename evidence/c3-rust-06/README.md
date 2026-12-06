<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 06

The cumulative Wi-Fi diagnostic linked 137 of the 186 Rust ports while leaving the retail radio
archives out of the source image. This batch selected 51 bodies by intersecting candidates-01 C
reach receipts with the archive-out image's static linked paths. Ownership, original-section
removal, graded-source, shadow, data, archive-out, placement, and linked-caller audits passed for
every selected port.

The paired retail/source run used the open-network and first two candidate-reach phases on channel
1. Both images were capped at 10 dBm, the test AP was fixed at 0 dBm, and both scenarios passed.
The Rust entry probes observed 97 linked ports from attributable callers, including 45 of the 51
new ports. The six new bodies not reached were `ieee80211_find_elem`,
`ieee80211_find_elem_match`, `ieee80211_find_ie`, `ieee80211_freedom_deinit`,
`ieee80211_ifdetach`, and `ieee80211_scan_deattach`.

The reduced link audit contains only image hashes, linked object names, code addresses, and caller
attribution. Serial logs and local machine, interface, network, and board identifiers are
deliberately not published.
