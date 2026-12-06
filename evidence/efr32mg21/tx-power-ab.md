<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR raw transmit-power accessor A/B

On 2026-12-05, both images from `relink-tx-power` ran on the same STYRBAR.
SWD flash readback matched each link image. Hardware breakpoints at the
callee entry and return traced `efr32RailConfigLoad` through the
`RAIL_GetTxPower` tail call after reset. Both returned the invalid raw power
level (255) in the unconfigured PA mode (12). The staged link map attributes
the callee to `get-tx-power.o`. Both modes of the guarded load are covered
by the offline differential fixture.

With the breakpoints removed, both images attached as a Thread child on
802.15.4 channel 25 and served the same response body on three HTTP requests
each. The STYRBAR reported −11 dBm on both images, with the border-router
radio at −20 dBm. The original application sectors were restored and
verified by flash readback.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `2720ab8c6498b96bbda60152c4dad0de989ebf6f5352455a4ea33c92ec186ac5` |
