<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR IEEE 802.15.4 startup A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the twenty-six bodies below, all seventy-eight earlier board-tested bodies,
and the MGM210L PA and channel configuration data. It retains the retail
address-default initializer and its member-local read-only table. The link
audit resolves calls to their staged objects and checks the firmware bytes.
SWD readback matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. Hardware breakpoint groups armed before
reset release reached 26 replacements during startup. Later
energy scans and HTTP requests reached 3 and 3
of these bodies respectively. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `ieee802154-apply-pan-id.o` | `sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba` | Startup | 72 | 268/272 |
| `ieee802154-apply-short-address.o` | `sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba` | Startup | 72 | 285/288 |
| `ieee802154-apply-long-address.o` | `RAIL_IEEE802154_Init` | Startup | 24 | 236/240 |
| `ieee802154-set-pan-id.o` | `otPlatRadioSetPanId.constprop.0` | Startup | 30 | 93/96 |
| `ieee802154-set-short-address.o` | `_ZN2ot3Mac6SubMac15SetShortAddressEt` | Startup | 30 | 93/96 |
| `ieee802154-set-long-address.o` | `_ZN2ot3Mac6SubMac13SetExtAddressERKNS0_10ExtAddressE` | Startup | 30 | 93/96 |
| `ieee802154-apply-early-pending.o` | `sl_main_init` | Startup | 6 | 122/128 |
| `ieee802154-enable-early-pending.o` | `sl_main_init` | Startup | 16 | 223/224 |
| `ieee802154-apply-data-pending.o` | `sl_main_init` | Startup | 6 | 122/128 |
| `ieee802154-enable-data-pending.o` | `sl_main_init` | Startup | 16 | 223/224 |
| `ieee802154-enabled.o` | `sli_rail_f70b804705a044eb7f74093268741788` | Startup, Scan, HTTP | 6 | 48/48 |
| `ieee802154-check-cca-mode.o` | `sl_main_init` | Startup | 8 | 77/80 |
| `ieee802154-configure-cca-mode.o` | `sl_main_init` | Startup | 8 | 32/32 |
| `ieee802154-dispatch-phy.o` | `efr32RailConfigLoad` | Startup | 6 | 15/16 |
| `ieee802154-configure-2p4-ghz.o` | `efr32RailConfigLoad` | Startup | 6 | 80/96 |
| `ieee802154-configure-default-phy.o` | `efr32RailConfigLoad` | Startup | 12 | 112/128 |
| `ieee802154-apply-phy.o` | `efr32RailConfigLoad` | Startup | 12 | 476/496 |
| `ieee802154-notify-radio-state.o` | `sli_rail_dadf1c52f26190429dcacf7151424c68` | Startup, Scan, HTTP | 8 | 109/128 |
| `ieee802154-notify-packet-status.o` | `FRC_IRQHandler` | Startup, Scan, HTTP | 8 | 109/128 |
| `ieee802154-refresh-phy-options.o` | `sli_rail_4775d80a8fe4d9976ce86a6ec19b0158` | Startup | 6 | 160/160 |
| `ieee802154-clear-addresses.o` | `RAIL_IEEE802154_Init` | Startup | 8 | 397/416 |
| `ieee802154-apply-e-options.o` | `efr32RailConfigLoad` | Startup | 168 | 744/784 |
| `ieee802154-configure-e-options.o` | `efr32RailConfigLoad` | Startup | 8 | 255/256 |
| `ieee802154-initialize-radio-options.o` | `sli_rail_a77723a7d20772fe7f5c5bac377eb770` | Startup | 36 | 914/928 |
| `ieee802154-read-initial-options.o` | `RAIL_IEEE802154_Init` | Startup | 6 | 238/240 |
| `ieee802154-initialize.o` | `sl_main_init` | Startup | 10 | 710/736 |

The fixtures exercise address index validation, PHY selection, optional
callbacks, option masks and initialization error returns. They compare the
caller-provided timing and short-address bytes passed through the private
stack frame. Both code placements rejected empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `8d2c6e1b689f37b49efba16f08df0e12f960541a0fd23d882e74ab8ac268082f` |
