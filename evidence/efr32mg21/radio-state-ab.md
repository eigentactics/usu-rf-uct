<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio-state and clock A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the fifteen bodies below, the 104 earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. It also verifies
the owner, address and contents of the retained IEEE 802.15.4 address defaults.
SWD readback matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. Hardware breakpoint groups armed before
reset release reached 15 replacements during startup. Later
energy scans and HTTP requests reached 3 and 5
of these bodies respectively. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `power-manager-yield-status.o` | `RAIL_YieldRadio` | Startup, Scan, HTTP | 2 | 30/32 |
| `radio-set-rac-request.o` | `sli_rail_c1ee6010aaf86bbd071153c63f21d1bb` | Startup | 2 | 94/96 |
| `radio-clear-rac-request.o` | `sli_rail_c1ee6010aaf86bbd071153c63f21d1bb` | Startup | 2 | 94/96 |
| `radio-hfxo-rate.o` | `sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9` | Startup | 6 | 32/32 |
| `radio-mark-module-option.o` | `sli_rail_f0f851116f368bc625e2a9fc0cccaa69` | Startup | 6 | 124/128 |
| `radio-update-module-options.o` | `sli_rail_446e19876e72ca2b74e31c09b94a4eea` | Startup, Scan, HTTP | 72 | 205/224 |
| `radio-check-module-option.o` | `sl_main_init` | Startup | 10 | 192/192 |
| `radio-configure-module-power.o` | `RAIL_InitTxPowerCurvesAlt` | Startup | 12 | 240/256 |
| `radio-rtcc-counter-rate.o` | `sli_rail_b0d09aa0d08a9ecba14eb758811c09b4` | Startup | 32 | 295/304 |
| `radio-timing-profile.o` | `sli_rail_80090d97c419b275ef1f41db6daa21d4` | Startup, HTTP | 32 | 214/224 |
| `radio-timing-convert-offset.o` | `sli_rail_4baddb3f7581dff171ab25f7b0ebdad3` | Startup | 56 | 301/320 |
| `radio-timing-copy-profile.o` | `sli_rail_970d9248a37232567f89ad6c94dd6fe8` | Startup, Scan, HTTP | 48 | 463/480 |
| `radio-timing-preparation.o` | `sli_rail_970d9248a37232567f89ad6c94dd6fe8` | Startup | 24 | 475/480 |
| `radio-timing-adjust.o` | `sli_rail_e331ba91c2ae1705d8ddbb0caff1d0a5` | Startup, HTTP | 56 | 425/448 |
| `ieee802154-configure-addresses.o` | `RAIL_IEEE802154_Init` | Startup | 20 | 931/960 |

The fixtures exercise callback dispatch, RTCC divider selection, timing
profile versions, signed timing conversion, and IEEE 802.15.4 filter
failures. The register functions compare ordered accesses with modelled
registers. Both code placements rejected empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `1871cd57afbb5e887f886bf6a009c6983e374e141499d14b93e85784675a3a0c` |
