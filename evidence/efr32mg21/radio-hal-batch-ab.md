<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio HAL batch A/B

On 2026-12-05, the STYRBAR ran the retail cat-server firmware and a cumulative
replacement built with `relink-accessors`. The replacement contained the ten
new bodies below, the three earlier board-tested bodies, and the MGM210L PA
and channel configuration data. SWD readback matched each image. The link
map attributes each new callee to its staged object.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each without
breakpoints armed. The STYRBAR reported −11 dBm and the border-router radio
reported −20 dBm. Breakpoints armed in groups of up to four recorded all ten
new entry points during `scan energy 10 25`. Nine also fired during additional
HTTP requests. The caller frame comes from the link register at entry and
can include a tail call through a wrapper. The per-body reach receipts record
the address immediately before the return address in that frame.

The original application sectors were restored and matched the saved sectors
byte for byte. The restored firmware attached as a Thread child on channel
25 and returned the same HTTP response body.

| Replacement object | Frame during scan | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `default-pa-voltage.o` | `RAIL_SetTxPowerDbm` | Scan and HTTP | 2 | 46/48 |
| `get-tx-power-config.o` | `sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82` | Scan and HTTP | 36 | 141/144 |
| `get-radio-state.o` | `sli_rail_499a6fa84e713dbcc15223a1179c1579` | Scan | 160 | 544/576 |
| `read-and-clear-rac-flag.o` | `sli_rail_eff06dff73e0f32be1552c4011c2dec9` | Scan and HTTP | 8 | 187/192 |
| `apply-rac-flag.o` | `sli_rail_dadf1c52f26190429dcacf7151424c68` | Scan and HTTP | 24 | 516/544 |
| `prepare-radio.o` | `sli_rail_f6dbb0a8d6338735e61b94958eb4964b` | Scan and HTTP | 80 | 659/672 |
| `restore-radio-mask.o` | `sli_rail_415699d4fedc812ab5645a39d53b6366` | Scan and HTTP | 24 | 494/512 |
| `dispatch-radio-events.o` | `sli_rail_2c0c7ba0065447faa0ab7205349f5d73` | Scan and HTTP | 40 | 284/288 |
| `complete-radio-setup.o` | `radioSetRx.lto_priv.0` | Scan and HTTP | 54 | 638/640 |
| `apply-raw-tx-power.o` | `sli_rail_63a89db964f651a01db7d72312883c55` | Scan and HTTP | 16 | 780/800 |

Each differential fixture rejects an empty body and exercises every
instrumented branch outcome. The mutation survivors await independent
review.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `cd8d8db906d6961189a1368ee23b4612fc3def7232548cb08bc120be89f990ce` |
