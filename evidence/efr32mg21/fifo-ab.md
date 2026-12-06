<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR packet and FIFO A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the eighteen bodies below, all sixty earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. The replacement trace observed
5 entries during `scan energy 10 25` and 17 during
HTTP requests. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

The initial replacement image failed to attach. The frame-controller
interrupt handler consumes the packet status returned by the latch
routine. The tested image returns that status, and the fixture
checks it for all eight status values.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `configure-rx-options.o` | `efr32StartEnergyScan.part.0.lto_priv.0` | Scan | 6 | 32/32 |
| `write-tx-fifo.o` | `otPlatRadioTransmit.constprop.0` | Scan and HTTP | 6 | 32/32 |
| `get-rx-packet-info.o` | `RAILCb_Generic` | Scan and HTTP | 6 | 32/32 |
| `get-incoming-rx-packet-info.o` | `RAILCb_Generic` | HTTP | 6 | 48/48 |
| `get-rx-packet-details.o` | `RAILCb_Generic` | HTTP | 6 | 32/32 |
| `get-rx-sync-end-time.o` | `RAILCb_Generic` | HTTP | 6 | 32/32 |
| `copy-rx-packet.o` | `RAILCb_Generic` | HTTP | 4 | 316/320 |
| `rx-fifo-ready.o` | `sli_rail_7a1b83c18f57d5dc8774009ae81ab08e` | Scan and HTTP | 18 | 122/128 |
| `start-rx-fifo.o` | `radioSetRx.lto_priv.0` | Scan and HTTP | 16 | 302/304 |
| `read-rx-ring.o` | `sli_rail_cf127192a488f2899b98e74293e0d50f` | HTTP | 96 | 800/832 |
| `peek-rx-ring.o` | `sli_rail_3d0930b0b28334e352a161a5b4a4cb94` | HTTP | 24 | 144/144 |
| `write-tx-ring.o` | `sli_rail_df21cd846fe2c2c767ed33585799c7e8` | HTTP | 48 | 1327/1376 |
| `service-rx-buffer-state.o` | `sli_rail_f921a6fdde390c986016ab0c8bf49fae` | HTTP | 8 | 650/672 |
| `latch-rx-fifo-packet.o` | `FRC_IRQHandler` | HTTP | 72 | 843/864 |
| `clear-rx-packet-latch.o` | `FRC_IRQHandler` | HTTP | 6 | 271/288 |
| `read-incoming-rx-packet-info.o` | `RAILCb_Generic` | HTTP | 48 | 701/736 |
| `release-rx-packet.o` | `sli_rail_31258cb71f8a6b9069347d576bc679f0` | HTTP | 20 | 2167/2336 |
| `read-rx-packet-info.o` | `RAILCb_Generic` | HTTP | 26 | 2645/2848 |

The fixtures exercise receive option dispatch, one- and two-part FIFO
transfers, FIFO position wrap, packet status and filter metadata, and releasing
queued packets. Both code placements rejected empty bodies. Some substitutions
remain open for independent mutation review.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `8b7ef8b3dc9572c4a8e8e5271e36e6289ad017d13028e501678e10e20648c874` |
