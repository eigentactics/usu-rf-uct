<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 12

The cumulative Wi-Fi diagnostic linked 300 of the 349 Rust ports while leaving the retail radio
archives out of the source image. This batch added 52 replacements: twelve scan, crypto, action,
OWE and mesh bodies, thirty bodies from `ieee80211_ioctl.o`, and ten from `wl_cnx.o`. Ownership,
original-section removal, graded-source, shadow, data, archive-out, placement and linked-caller
audits passed for every selected port.

One paired open-network run used candidates-01 and candidates-02 workload phases on channel 1.
Both images were capped at 10 dBm and the test AP was fixed at 0 dBm. Retail and Rust scenarios
passed in 89.1 seconds; queue, destructor, scan-profile and all 78 candidate comparisons matched.
Rust entry probes observed attributable callers for 38 of the 52 new ports (73%). The fourteen
misses are retained as candidates; most require the OWE, BIP, mesh or other security-specific
phases that were outside this open-AP run.

The reduced link audit contains image hashes, linked object names, code addresses and caller
attribution only. Serial logs and local machine, interface, network and board identifiers are not
published. After the run the timer image passed its self-check, the transient AP profile was
deleted, and the assigned AP interface was left down.
