<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR symbol-rate accessor A/B

On 2026-12-05, both images from `relink-symbol-rate` ran on the same STYRBAR.
SWD flash readback matched the linked images. During `scan energy 10 25`,
hardware breakpoints at the callee and return site traced
`efr32GetSymbolDurationUs.lto_priv.0` through `RAIL_GetSymbolRate`. Both
images returned 62,500 symbols per second and completed a scan on channel
25. The staged link map attributes the callee to `get-symbol-rate.o`.

With the breakpoints removed, both images were attached as a Thread child
and served three identical HTTP response bodies each. The STYRBAR reported
−11 dBm on both images, and the border-router radio reported −20 dBm. The
original STYRBAR application sectors were restored and verified by readback.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `ac111e7539114df9c0acbb95df0a2fe7e1624499b6e4fc45a7aabb953899656f` |
