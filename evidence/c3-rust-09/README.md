<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 09

The cumulative Wi-Fi diagnostic linked 221 of the 270 Rust ports while leaving the retail radio
archives out of the source image. This batch added four parser and scan-state bodies:
`ieee80211_parse_rsn`, `ieee80211_parse_beacon`, `scan_profile_check`, and
`scan_parse_beacon`. Ownership, original-section removal, graded-source, shadow, data,
archive-out, placement, and linked-caller audits passed for every selected port.

The valid paired retail/source run used the open-network and first two candidate-reach phases on
channel 1. Both images were capped at 10 dBm, the test AP was fixed at 0 dBm, and both scenarios
passed in 88.6 seconds. The published `link-audit.json` lists 294 functions, of which 221 were Rust
ports at this round and 73 were C leaf bodies. 186 of the 294 had an attributable caller: 156 Rust
ports (the 153 of round 08 and 3 new ones) and 30 C bodies.
Three of the four new ports gained their first Rust-specific reach receipt;
`ieee80211_parse_rsn` was not exercised by this open-AP workload.

An earlier runner invocation used its newer transition-network defaults instead of the AP settings
compiled into the images. Both images symmetrically failed to connect; that invalid local capture
is not published and supplied no reach evidence. The valid invocation pins the open security mode,
SSID, channel, flash size, and AP power explicitly.

The reduced link audit contains only image hashes, linked object names, code addresses, and caller
attribution. Serial logs and local machine, interface, network, and board identifiers are
deliberately not published.
