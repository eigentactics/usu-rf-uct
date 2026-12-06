<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 01

The cumulative Wi-Fi diagnostic linked three pilot functions from Rust objects while leaving the
retail `libnet80211.a` out of the source image. A paired open-network run on an ESP32-C3 used the
board's 10 dBm transmit-power cap. Both the retail and reconstructed images completed the workload.

The entry probe observed `chm_get_band_from_chan` called by
`ieee80211_hostap_send_beacon_process`. It did not observe the other two integrated Rust bodies,
`ieee80211_get_cipher_mic_len` and `ieee80211_parse_action`, so those remain candidates. The reduced
link audit contains only hashes, linked object names and caller addresses; serial logs and local
machine or board identifiers are deliberately not published.
