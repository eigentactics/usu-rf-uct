<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR PA and radio control A/B

On 2026-12-05, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the eleven bodies below, all thirteen earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. The replacement trace observed
11 entries during `scan energy 10 25` and 7 during
HTTP requests. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `set-tx-power-dbm.o` | `sli_set_tx_power_in_rail` | Scan and HTTP | 144 | 412/416 |
| `tx-power-config-wrapper.o` | `sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82` | Scan and HTTP | 12 | 32/32 |
| `check-pa-supply.o` | `RAIL_SetTxPowerDbm` | Scan and HTTP | 40 | 271/288 |
| `request-idle-radio.o` | `efr32StartEnergyScan.part.0.lto_priv.0` | Scan | 32 | 237/240 |
| `configure-radio-channel.o` | `sli_rail_7a1b83c18f57d5dc8774009ae81ab08e` | Scan and HTTP | 36 | 922/960 |
| `update-channel-tx-power.o` | `sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82` | Scan and HTTP | 40 | 1275/1312 |
| `dispatch-tx-power.o` | `RAIL_SetTxPowerDbm` | Scan and HTTP | 12 | 716/736 |
| `apply-radio-mode.o` | `sli_rail_499a6fa84e713dbcc15223a1179c1579` | Scan | 14 | 1754/1792 |
| `select-channel-entry.o` | `sli_rail_f6dbb0a8d6338735e61b94958eb4964b` | Scan and HTTP | 28 | 1380/1488 |
| `radio-mode-restore-pending.o` | `sli_rail_99f0e717b1ae5f07aeace88464176fa9` | Scan | 32 | 109/128 |
| `radio-mode-secondary-pending.o` | `sli_rail_99f0e717b1ae5f07aeace88464176fa9` | Scan | 32 | 110/128 |

The fixtures record ordered MMIO and calls, including register arguments
and stack arguments. A call stub can write a local output buffer and
repeated calls can return different values. Each fixture rejected an empty
body. Mutation survivors await independent review.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `c252c58a50f1c394f5e43db1db72677013a1903674cc0a6f213887cb5403751b` |
