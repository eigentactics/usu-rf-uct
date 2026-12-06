<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR protocol timer A/B

On 2026-12-05, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the nineteen bodies below, all twenty-four earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. The replacement trace observed
12 entries during `scan energy 10 25` and 19 during
HTTP requests. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `get-radio-time.o` | `otPlatTimeGet` | Scan and HTTP | 10 | 32/32 |
| `wait-radio-time.o` | `sli_rail_2a2826707be0434b0bfc6044fa1fe3a0` | Scan and HTTP | 10 | 175/176 |
| `get-radio-compare-enable.o` | `sli_rail_2a2826707be0434b0bfc6044fa1fe3a0` | Scan and HTTP | 32 | 141/160 |
| `trace-radio-timer-command.o` | `sli_rail_2a2826707be0434b0bfc6044fa1fe3a0` | Scan and HTTP | 2 | 174/192 |
| `cancel-radio-timer.o` | `sli_rail_6ee1adb97b9565416c32b15bc8622e24` | Scan and HTTP | 18 | 175/176 |
| `cancel-radio-timer-atomic.o` | `efr32ScanDwell.constprop.0` | Scan and HTTP | 18 | 272/272 |
| `set-multitimer.o` | `efr32ScanDwell.constprop.0` | Scan and HTTP | 6 | 255/256 |
| `cancel-multitimer.o` | `efr32ScanDwell.constprop.0` | Scan and HTTP | 6 | 127/128 |
| `set-radio-timer-atomic.o` | `efr32ScanDwell.constprop.0` | Scan and HTTP | 24 | 478/480 |
| `read-radio-counter.o` | `sli_rail_2223a417874d3df58e7836e188fbd679` | Scan and HTTP | 32 | 358/384 |
| `convert-radio-time.o` | `sli_rail_e2c55c14e1f5adab2d585f317054a417` | Scan and HTTP | 18 | 112/112 |
| `radio-counter-extend.o` | `sli_rail_34bce41ab8660dd545debb2103a67a60` | HTTP | 36 | 256/272 |
| `radio-capture-to-time.o` | `sli_rail_80090d97c419b275ef1f41db6daa21d4` | HTTP | 12 | 128/128 |
| `disable-radio-compare.o` | `sli_rail_415699d4fedc812ab5645a39d53b6366` | Scan and HTTP | 24 | 461/480 |
| `select-timer-exponent.o` | `sli_rail_eb6f34a2268d3b32720b4d89954f3a69` | HTTP | 16 | 404/448 |
| `timer-interval-to-cycles.o` | `sli_rail_eb6f34a2268d3b32720b4d89954f3a69` | HTTP | 24 | 798/832 |
| `configure-timer-interval.o` | `sli_rail_61b56e7568d0e41183d64a514313d143` | HTTP | 72 | 641/672 |
| `configure-timer-wakeup.o` | `sli_rail_61b56e7568d0e41183d64a514313d143` | HTTP | 12 | 1241/1312 |
| `reset-timer-wakeup.o` | `sli_rail_2a2826707be0434b0bfc6044fa1fe3a0` | HTTP | 12 | 1249/1312 |

The fixtures check paired counter reads across rollover, two-register
returns, stack arguments and callback dispatch. Each fixture rejected an
empty body. Mutation survivors await independent review.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `2356ffba5cfbd7d871d925171c60c7c9385e72fb628c3cc4be9fac037d06b5f2` |
