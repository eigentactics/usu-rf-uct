<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 11

The cumulative Wi-Fi diagnostic linked 248 of the 297 Rust ports while leaving the retail radio
archives out of the source image. This batch completed the known-reached, statically linked tail
with twenty Rust replacements from `wl_chm.o`, `ieee80211_input.o`,
`ieee80211_regdomain.o`, `ieee80211_scan.o`, `ieee80211_ht.o`, and `ieee80211_phy.o`.
Ownership, original-section removal, graded-source, shadow, data, archive-out, placement, and
linked-caller audits passed for every selected port.

The valid paired retail/source run used the open-network and first two candidate-reach phases on
channel 1. Both images were capped at 10 dBm, the test AP was fixed at 0 dBm, and both scenarios
passed in 89.0 seconds. Queue, destructor, scan-profile, and all 78 candidate workload comparisons
matched. Rust entry probes observed all twenty new ports from attributable callers, so the batch
achieved 100% board reach.

The reduced link audit contains only image hashes, linked object names, code addresses, and caller
attribution. Serial logs and local machine, interface, network, and board identifiers are
deliberately not published.
