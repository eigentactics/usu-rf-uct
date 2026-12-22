<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Small-archive desk pass: libcoexist, libsmartconfig, libwapi, libbtbb (2026-12-21)

This pass covers the non-`whole` entries and the `partial` entries of four small C3 archives.
It started from main `eed8e485`. The archive hashes are those in `sdk/c3-radio-archives.sha256`,
and they match the local ESP-IDF v6.1.1 tree.

## Non-whole entries

At the start there were 72 non-`whole` entries. Of these, 71 already had a disposition, and this
pass leaves them as they are.

| Archive | Non-whole | Disposition already recorded | Now |
|---|---:|---|---|
| libcoexist | 29 | `evidence/c3-snowball-03/dispositions.json`: 24 no-c3-caller, 5 gpio-debug-only | unchanged |
| libbtbb | 16 | `evidence/c3-snowball-01/dispositions.json`: 13 no-c3-caller, 3 cert-test-only | unchanged |
| libsmartconfig | 22 | 16 no-c3-caller and 1 unreachable-on-c3 (`c3-snowball-06`); 4 rig-gap (`c3-snowball-07/smartconfig/dispositions-supersede-06.json`) | 21 unchanged; `sc_decode_data.part.0` rig-gap (below) |
| libwapi | 5 | 4 no-c3-caller (`c3-snowball-04`); `wapi_validate_pdu` rig-gap (`c3-snowball-08/libwapi/dispositions-supersede-04.json`) | unchanged here; all 5 later disabled-by-esp-idf at archive level (`c3-snowball-08/libwapi/dispositions-supersede-wapi-psk.json`, coordinator 2026-12-21) |

**Recheck.** All 17 pinned archives were scanned again with `riscv32-esp-elf-objdump -r`, looking
for relocations that name each of the 72 bodies or their `.text.<name>` sections. The scan found
no referrer outside the ones the recorded dispositions already account for:

- 51 bodies have no referrer at all.
- Every other referrer is a body that is itself disposed. For example, `coex_pti_print` is
  referenced only by libphy `phy_reg_check`, which has a no-c3-caller disposition in snowball 01
  and 05.
- The two exceptions are `sc_decode_data.part.0`, covered below, and `wapi_validate_pdu`, whose
  only referrer is `wapi_process_packet_type` (rig-gap).

**`sc_decode_data.part.0`: rig-gap (2026-12-21).**

- 2026-12-19: the coverage_report attribution audit demoted it to candidate. No disposition has
  been recorded since.
- Two retail callers can reach it from ordinary ESP-Touch v2 provisioning:
  - `sc_decode_data`, which tail-calls it when both a1 and a2 are non-zero. The board has already
    seen `sc_get_ssid_passwd` enter `sc_decode_data`.
  - `sc_recv_completed` at +0x8a, which is `whole`.
- A reach receipt would need a trace probe on `.part.0` during a snowball-06-style ESP-Touch v2
  provisioning round. That would be a board proposal.
- The body is ESP-Touch v2 decoding, so it falls inside the scope of the private ESP-Touch leads.
  The ruling "2026-12-21 ruling: reach-only receipts in private-lead areas" allows a reach-only
  receipt from ordinary ESP-Touch v2 provisioning, but case and proof work on it stays held.
- **Rig-gap (coordinator, 2026-12-21).** Ordinary provisioning needs a real phone running ESP-Touch v2.
  The snowball-06 method injects frames, which the current board rules do not allow, and the board
  bench has no AR9271 attached. The disposition is recorded in
  `c3-snowball-07/smartconfig/dispositions-supersede-06.json`. No board attempt was made.

## Partial entries

**libwapi: 2 partial -> strong.**

- `wapi_sm_get_param` and `wapi_sm_wpi_calc_mic` are no-c3-caller bodies: no relocation, ESP-IDF
  source or ROM names them. No real-caller domain narrows their arguments, so they are graded on
  their whole argument space.
- Their only one-way sites came from the generic wave47 cases, which never pass a parameter id in
  1..3 and never pass a length of 16 or more. Hand cases in `oracle/rv32/case_families/wave47.py`
  cover:
  - `wapi_sm_get_param`: ids 0 to 4, 0xffffffff and a NULL sm, with distinct words at
    +8/+372/+376/+380;
  - `wapi_sm_wpi_calc_mic`: lengths 16, 32, 48, 17, 35 and 5.
- Results: `wapi_sm_get_param` goes from 2/5 to 5/5 and `wapi_sm_wpi_calc_mic` from 2/4 to 4/4.
  Neither needs a proof. Their `verify.py` exemption entries are removed.
- Two deliberate mutants were caught:
  - id 3 reading +376 (return 0x33330178 instead of 0x4444017c);
  - the tail `memcpy` one byte short (the candidate left byte +15 of the `sms4_crypt` input
    unwritten).
- The grade receipts come from `tools/grade_reproduce.py` at `58014659`. The ledger change comes
  from `tools/ledger_sync.py --without-evidence`.

**libsmartconfig: 4 partial, held (private); see coordinator.**

| Body | Grade | Status |
|---|---|---|
| `TOUCH_Deal_with` | 175/245 | ESP-Touch v1 decoding |
| `TOUCH_Find_sync_ht20` | 52/77 | ESP-Touch v1 decoding |
| `sc_recv_completed` | 55/100 | ESP-Touch v2 decoding |
| `KISS_Find_channel_direct` | 20/37 | AirKiss; candidate, rig-gap |

All four are ESP-Touch or AirKiss parsing, which the private leads cover. No one-way-site census or
proof was written for them. The proofs and reviews that already exist are in
`evidence/c3-snowball-07/smartconfig/proofs/` and `stub-audit/LOWERINGS.md`.

libcoexist and libbtbb have no partial entries.
