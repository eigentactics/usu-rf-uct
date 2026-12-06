<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio initialization A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a cumulative
replacement with ten new radio initialization bodies, 162 earlier replacements,
and the MGM210L PA and channel configuration data. The link audit checked each
replacement's ownership and relocated code. It also verified the retained
retail read-only antenna profile through its linked section address. SWD readback
matched both images.

Hardware breakpoints armed before reset release reached all ten bodies
in both images during Thread startup. The caller frame is the instruction
preceding the Thumb return address and can include a tail call through a wrapper.
With breakpoints disarmed, both images attached as a Thread child on channel 25
and returned three identical 36,984-byte HTTP response bodies each. The remote
reported −11 dBm and the border-router radio reported −20 dBm.

The original application sectors were restored and verified by readback.
The restored firmware attached on channel 25 and returned the same HTTP response.

| Replacement object | Caller frame | Oracle cases | Mutations caught |
| --- | --- | ---: | ---: |
| `update-radio-option-bits.o` | `sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5` | 180 | 319/320 |
| `set-ieee802154-phy-options.o` | `sli_rail_4775d80a8fe4d9976ce86a6ec19b0158` | 12 | 94/96 |
| `test-radio-option-bits.o` | `sli_rail_f70b804705a044eb7f74093268741788` | 72 | 158/160 |
| `read-ieee802154-phy-options.o` | `sli_rail_ed4c2a7747fdb9a9b929d9376369347c` | 12 | 78/96 |
| `configure-radio-antenna-mode.o` | `sl_main_init` | 72 | 176/176 |
| `read-radio-antenna-mode.o` | `sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff` | 12 | 78/96 |
| `initialize-radio-synth-control.o` | `sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff` | 2 | 109/128 |
| `apply-radio-pti-protocol.o` | `sl_main_init` | 240 | 414/416 |
| `apply-radio-antenna-mode.o` | `sli_rail_d035493dc985426c706a16725f81a4c1` | 36 | 564/576 |
| `store-radio-pa-calibration.o` | `sl_main_init` | 20 | 78/96 |

The fixtures exercised masked option updates, PHY register reads and writes,
antenna GPIO and activation paths, PA calibration storage, synthesizer setup,
and PTI status and protocol boundaries. The antenna fixture compares the
four profile words passed to the helper on the stack. The test uses
synthetic profile values and the firmware link retains the existing data.
All ten fixtures rejected the empty-body control in both execution layouts.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `1550687cced150232dd051b4c3ac8b3fa1abb69a37dbae65203c17e473e1cdb2` |
