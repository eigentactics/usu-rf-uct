<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR channel accessor A/B

On 2026-12-05, both images from `relink-channel` ran on the same STYRBAR.
SWD flash readback matched the respective link image. Both joined the bench
as a Thread child on 802.15.4 channel 25. The requested STYRBAR transmit power
was −10 dBm and its CLI reported −11 dBm on both images. The border router
radio reported −20 dBm.

For each image, hardware breakpoints at the accessor entry and return site
traced the OpenThread `txpower -10` command through
`sl_get_tx_power_for_current_channel.isra.0`. The caller received status 0
and channel 25 from the accessor, with the coherent 2.4 GHz descriptor active.
The staged link map attributes both exported accessor names to `get-channel.o`.
With the breakpoints removed, each image returned the same HTTP response body
on three requests. The original application sectors were restored and verified
by flash readback.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `26c08411a148f9d1978eabc2b5db66945f7e4307052da4fae09aacd065b77004` |
