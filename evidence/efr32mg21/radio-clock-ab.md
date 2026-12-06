<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR sequencer startup and RTCC A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the eleven bodies below, the 119 earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. The sequencer
loader uses the retained image and word count. SWD readback matched each
linked image.

Both images attached as a Thread child on channel 25 and served three
identical HTTP response bodies of 36,984 bytes each
without breakpoints armed. The STYRBAR reported −11 dBm and the
border-router radio reported −20 dBm. Hardware breakpoint groups armed before
reset release reached 8 replacements during startup. Later
energy scans and HTTP requests reached 4 and 1
of these bodies respectively. The caller frame comes from the link register at entry. It can
include a tail call through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `radio-load-sequencer-image.o` | `sli_rail_0a958662e0f9b48ba3742030a3e4e70c` | Startup | 8 | 271/288 |
| `radio-apply-chip-revision.o` | `sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff` | Startup | 30 | 977/992 |
| `radio-initialize-sequencer.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 6 | 643/672 |
| `radio-enable-block-clocks.o` | `sli_rail_1000164f231b986ce24870dfdf64b8a6` | Startup | 4 | 645/672 |
| `radio-initialize-antenna-state.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 6 | 589/608 |
| `radio-update-sequencer-field.o` | `sli_rail_c1ee6010aaf86bbd071153c63f21d1bb` | Scan | 30 | 277/288 |
| `radio-apply-startup-scratch.o` | `sli_rail_c1ee6010aaf86bbd071153c63f21d1bb` | Startup, Scan | 24 | 379/416 |
| `radio-decode-signed-offset.o` | `sli_rail_0f8f345c59ce02114959a6bf3fac0981` | Scan | 18 | 303/320 |
| `radio-configure-rtcc-sync.o` | `sli_rail_e84a5725bea70eaecaa7e5c51ff68344` | Startup | 64 | 1253/1280 |
| `power-manager-idle-status.o` | `sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f` | Scan, HTTP | 2 | 30/32 |
| `radio-program-timing-scale.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 30 | 950/960 |

The fixtures exercise the RAC startup poll, function-pointer dispatch,
sequencer field updates, chip revision settings, signed offsets, and RTCC
selection and conversion boundaries. For the register functions, the oracle
compares access width, order and value. Both code placements rejected empty
bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `028ff305818a71cb7b5affa7e07386ed296afe172d8ed8219cc72daef167c247` |
