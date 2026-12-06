<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio control A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the twenty-two bodies below, the 130 earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. Hardware breakpoint groups armed before
reset release reached 20 replacements during startup. Later
energy scans and HTTP requests reached 2 and 0
of these bodies respectively. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `radio-clamp-transition-timing.o` | `sl_rail_set_state_timing` | Startup | 20 | 200/224 |
| `set-state-timing.o` | `RAIL_IEEE802154_Init` | Startup | 12 | 716/736 |
| `radio-validate-state-mode.o` | `sli_rail_9dae83c5a5b496ad1ace0cccba141a93` | Startup | 20 | 139/144 |
| `radio-configure-tx-transitions.o` | `sli_rail_78eaa84173e85419c123802d17d70cee` | Startup | 36 | 317/320 |
| `radio-configure-rx-transitions.o` | `sli_rail_78eaa84173e85419c123802d17d70cee` | Startup | 48 | 351/352 |
| `radio-set-pti-protocol.o` | `sl_main_init` | Startup | 12 | 32/32 |
| `radio-configure-antenna.o` | `sl_main_init` | Startup | 8 | 48/48 |
| `radio-configure-events.o` | `sl_main_init` | Startup | 8 | 32/32 |
| `radio-read-tx-level.o` | `efr32RailConfigLoad` | Startup | 12 | 32/32 |
| `radio-verify-tx-curves.o` | `RAIL_InitTxPowerCurvesAlt` | Startup | 8 | 32/32 |
| `radio-enable-pa-calibration.o` | `sl_main_init` | Startup | 4 | 32/32 |
| `radio-configure-tx-power.o` | `efr32RailConfigLoad` | Startup | 12 | 272/272 |
| `radio-set-rssi-offset.o` | `sl_main_init` | Startup | 16 | 78/80 |
| `configure-tx-fifo.o` | `sl_main_init` | Startup | 24 | 342/352 |
| `radio-enable-protimer-irq.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 2 | 206/224 |
| `radio-configure-protimer-capture.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 18 | 170/192 |
| `radio-configure-buffer-counter.o` | `sli_rail_705827075d9b54aaab0fdf12a337d2ed` | Startup | 18 | 174/192 |
| `radio-configure-buffer-fifo.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 4 | 412/416 |
| `radio-classify-rac-rx.o` | `sli_rail_4316ca4fc8f26ef86197e5e28c021e83` | Startup | 36 | 334/352 |
| `radio-classify-rac-tx.o` | `sli_rail_4316ca4fc8f26ef86197e5e28c021e83` | Startup | 36 | 417/448 |
| `radio-read-symbol-rate.o` | `efr32GetSymbolDurationUs.lto_priv.0` | Scan | 12 | 32/32 |
| `radio-read-rac-state-flags.o` | `sli_rail_0f8f345c59ce02114959a6bf3fac0981` | Scan | 64 | 343/352 |

The fixtures exercise transition state and timing boundaries, the FIFO
start offset, event argument placement, and ordered RAC and PROTIMER
register accesses. Both code placements rejected empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `cca862ce0c3fcfe225e86681af801bb0061240ac511ac535c286c9396d8ca33d` |
