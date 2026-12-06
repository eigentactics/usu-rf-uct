<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio HAL control A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a cumulative
replacement with twelve new radio HAL bodies, 172 prior replacements and the
MGM210L PA and channel configuration data. The link audit verified ownership
and relocated code for all 184 replacements. The module archive also retained
the TX FIFO reset and frame bitrate helpers referenced by the new C bodies.

Both images attached as a Thread child on channel 25. They each returned three
identical 36,984-byte HTTP response bodies before
breakpoints were armed. The remote reported −11 dBm and the border-router radio
reported −20 dBm. The energy scan queried channel 25. The traces reached all
twelve new bodies in both images, with 6 at startup, 1 during the energy scan, and 5 during Thread HTTP requests. The caller in the table is
the frame inferred from the Thumb return address at entry. It can include
tail calls through intermediate wrappers.

SWD readback matched each linked image. The original sectors were restored
and verified, and the restored firmware attached and returned the same HTTP
response on channel 25.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `pti-auxdata-output.o` | `sli_rail_4aff3cd2f4ff81ffa9da09f59bb74c75` | HTTP request | 30 | 189/192 |
| `get-radio-secondary-compare-enable.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | HTTP request | 6 | 48/48 |
| `read-radio-secondary-option.o` | `sli_rail_d5b550977201abcbb2803777a2b507a5` | HTTP request | 12 | 110/128 |
| `write-radio-hal-tx-fifo.o` | `otPlatRadioTransmit.constprop.0` | HTTP request | 108 | 382/384 |
| `adjust-radio-rx-frame-time.o` | `RAILCb_Generic` | HTTP request | 244 | 540/544 |
| `disable-radio-hal-timer.o` | `sli_rail_2af208258cadf4bd85c12ebb02c90137` | Energy scan | 4 | 535/544 |
| `commit-radio-rx-buffer-limit.o` | `sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5` | Thread startup | 192 | 611/640 |
| `initialize-sequencer-globals.o` | `sli_rail_0a958662e0f9b48ba3742030a3e4e70c` | Thread startup | 6 | 791/800 |
| `apply-radio-rssi-offset.o` | `sl_main_init` | Thread startup | 162 | 963/1024 |
| `configure-radio-event-mask.o` | `sl_main_init` | Thread startup | 36 | 947/976 |
| `initialize-radio-hal-fifos.o` | `sli_rail_7e61d0565567ab0020244c3cf3f002a7` | Thread startup | 2 | 1484/1536 |
| `update-radio-hal-timing.o` | `RAIL_IEEE802154_Init` | Thread startup | 112 | 1576/1600 |

The fixtures compare register and RAM observations, call arguments and returns.
The frame timing sweep includes a 122-byte packet at 125 kbit/s, which
distinguishes three rounding substitutions. Both execution layouts reject
empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `3daf0de375f3b0191f51be40d9b3b6ba86791ec67689a0c41ac50caff6128b5a` |
