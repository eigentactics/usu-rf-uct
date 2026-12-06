<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# STYRBAR radio configuration A/B

On 2026-12-06, the STYRBAR ran the retail Thread HTTP firmware and a
cumulative replacement built with `relink-accessors`. The replacement link
contains the ten bodies below, the 152 earlier board-tested bodies,
and the MGM210L PA and channel configuration data. The link audit resolves
calls to their staged objects and checks the firmware bytes. SWD readback
matched each linked image.

Both images attached as a Thread child on channel 25 and served three
identical 36,984-byte HTTP response bodies with the breakpoints disarmed.
The STYRBAR reported −11 dBm and the border-router radio reported −20 dBm.
Hardware breakpoints armed before reset release reached nine replacements
during startup. The read-only TX power query reached the tenth. Caller
frames come from the link register at entry and may include a tail call
through a wrapper.

The original application sectors were restored and verified by readback.
The restored firmware attached as a Thread child on channel 25 and returned
the same HTTP body.

| Replacement object | Caller frame | Replacement reach | Oracle cases | Mutations caught |
| --- | --- | --- | ---: | ---: |
| `radio-select-state-buffer.o` | `sl_rail_init` | Startup | 20 | 586/608 |
| `radio-set-channel-callback.o` | `sl_rail_init` | Startup | 8 | 286/288 |
| `radio-validate-channel-config.o` | `sli_rail_f0f851116f368bc625e2a9fc0cccaa69` | Startup | 18 | 919/928 |
| `radio-configure-instance-fifos.o` | `sl_rail_init` | Startup | 32 | 925/944 |
| `radio-apply-phy-channel-config.o` | `sli_rail_66d345e90816f39971179025c7079256` | Startup | 22 | 561/576 |
| `radio-program-bufc-words.o` | `sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9` | Startup | 4 | 496/512 |
| `radio-set-rx-buffer-state.o` | `sli_rail_9dfb9cacac091b613ec2464298e8e604` | Startup | 28 | 1046/1056 |
| `radio-update-buffer-limit.o` | `sli_rail_2fd87bc1616c65bab5aaf8241d078d01` | Startup | 78 | 622/640 |
| `radio-initialize-protimer-clock.o` | `sli_rail_0390333908b9b36d5ab834e553f87374` | Startup | 32 | 1805/1856 |
| `radio-read-tx-dbm.o` | `ot::Cli::Interpreter::Process` | TX power query | 48 | 351/352 |

The fixtures exercise channel configuration validation, FIFO setup and
cleanup, start-of-frame buffer control, PROTIMER timing arithmetic, and TX
level conversion. Both code placements rejected empty bodies.

| Image | SHA-256 |
| --- | --- |
| Retail control | `79a369558239978abc3f9a7b58b0b696826298a3ef1f769c84288a3315ffef35` |
| Replacement | `5142ebd40e3b2a7e17419af4d4b2603a4d43f19794dcf7d6febefebe5e202a6c` |
