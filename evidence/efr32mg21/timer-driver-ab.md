<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR timer driver and radio clock A/B

On 2026-12-05, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the seventeen bodies below, all forty-three earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. The replacement trace observed
15 entries during `scan energy 10 25` and 15 during
HTTP requests. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `register-timer-descriptor.o` | `sli_rail_6ee1adb97b9565416c32b15bc8622e24` | Scan | 8 | 684/704 |
| `deactivate-timer-queue-entry.o` | `sli_rail_6ee1adb97b9565416c32b15bc8622e24` | Scan and HTTP | 24 | 543/544 |
| `service-timer-queue.o` | `sli_rail_e2c55c14e1f5adab2d585f317054a417` | Scan and HTTP | 22 | 2389/2560 |
| `timer-is-registered.o` | `sli_rail_46d4d880bf0f8a99b62c3197578ec82f` | Scan and HTTP | 6 | 32/32 |
| `timer-queue-contains.o` | `sli_rail_46d4d880bf0f8a99b62c3197578ec82f` | Scan and HTTP | 24 | 203/224 |
| `schedule-timer-descriptor.o` | `sli_rail_80a95b4aaea926537c097a70e34624c5` | Scan and HTTP | 18 | 1216/1248 |
| `timer-queue-clock.o` | `sli_rail_e2c55c14e1f5adab2d585f317054a417` | Scan and HTTP | 6 | 32/32 |
| `timer-queue-remove.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Scan and HTTP | 24 | 361/384 |
| `timer-queue-service-atomic.o` | `sli_rail_2c0c7ba0065447faa0ab7205349f5d73` | Scan and HTTP | 8 | 208/208 |
| `protocol-ticks-to-time.o` | `sli_rail_e2c55c14e1f5adab2d585f317054a417` | Scan and HTTP | 40 | 276/288 |
| `timer-queue-has-wakeup.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Scan and HTTP | 6 | 32/32 |
| `timer-queue-arm-wakeup.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Scan and HTTP | 6 | 111/128 |
| `timer-queue-cancel-wakeup.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Scan | 6 | 32/32 |
| `time-to-protocol-ticks.o` | `sli_rail_30b95b9e98ec0997b2a8f05421916f4a` | Scan and HTTP | 144 | 483/512 |
| `radio-clock-rate.o` | `sli_rail_7d3a1869e513ae489062baee556a687c` | HTTP | 20 | 220/224 |
| `set-radio-clock-offset.o` | `sli_rail_61b56e7568d0e41183d64a514313d143` | HTTP | 16 | 289/320 |
| `program-radio-compare.o` | `sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f` | Scan and HTTP | 22 | 3263/3424 |

The fixtures exercise timer registration, removal, callback priority and
reentrant queue service, plus retrying a compare and converting clocks across
rollover. Each fixture rejected an empty body. Some substitutions still
require independent mutation review.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `47ddd138e3924ba740d35871f7e0d897301eec88b4bbcb37da2e73a816647e8b` |
