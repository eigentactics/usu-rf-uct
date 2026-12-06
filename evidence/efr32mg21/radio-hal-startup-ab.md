<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio HAL startup A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a cumulative
replacement with ten new radio HAL bodies, 184 prior replacements and the
MGM210L PA and channel configuration data. The link audit verified ownership
and relocated code for all 194 replacements. The new C includes the TX FIFO
reset and bit-rate helpers that the prior batch called from the retained archive.

Both images attached as a Thread child on channel 25. They each returned three
identical 36,984-byte HTTP response bodies before
breakpoints were armed. The remote reported −11 dBm and the border-router radio
reported −20 dBm. The energy scan queried channel 25. The traces reached all
ten new bodies in both images, with 6 at startup, 1 during the energy scan, and 3 during Thread HTTP requests. The caller in the table is
the frame inferred from the Thumb return address at entry. It can include
tail calls through intermediate wrappers.

SWD readback matched each linked image. The original sectors were restored
and verified, and the restored firmware attached and returned the same HTTP
response on channel 25.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `report-radio-assertion.o` | `sli_rail_052f8b2565813079f19c931bac48db51` | HTTP request | 36 | 351/352 |
| `reset-radio-hal-tx-fifo.o` | `sli_rail_df21cd846fe2c2c767ed33585799c7e8` | HTTP request | 14 | 446/448 |
| `read-radio-frame-bit-rate.o` | `sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411` | HTTP request | 120 | 680/704 |
| `clear-radio-fifo-settings.o` | `sli_rail_f70cad743ef3526a2ef7ac090e6c385a` | Thread startup | 2 | 160/160 |
| `initialize-radio-temperature-calibration.o` | `sli_rail_9743c96ef075be688881e5d1e5667476` | Thread startup | 12 | 230/256 |
| `initialize-radio-pa-trim.o` | `sli_rail_f70cad743ef3526a2ef7ac090e6c385a` | Thread startup | 118 | 1065/1088 |
| `initialize-radio-phy.o` | `sli_rail_f70cad743ef3526a2ef7ac090e6c385a` | Thread startup | 12 | 986/992 |
| `schedule-radio-hal-timer.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Energy scan | 42 | 1343/1376 |
| `apply-radio-hal-options.o` | `sli_rail_f70cad743ef3526a2ef7ac090e6c385a` | Thread startup | 66 | 2616/2720 |
| `apply-radio-timing-registers.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Thread startup | 150 | 2948/3040 |

The fixtures compare register and RAM observations, call arguments and returns.
The timer fixture checks the compare value supplied through a private stack
pointer and the value written back through the same pointer. The PA fixture
checks the selected calibration address while keeping the original calibration
data in the staged archive. Both execution layouts reject empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `6d2f27f0da6b0c3c17c82043bad49ae0d6f9d6f619272cb46af4a9548548d7f7` |
