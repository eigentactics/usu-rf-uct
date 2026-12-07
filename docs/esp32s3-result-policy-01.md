<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3 result policy 01: a fail-open closed, and what it found

Date: 2026-12-06. Found by the independent reviewer of survivor review 03.

## The defect

When a libphy fixture was prepared (`phy_prepare.derive`), it decided whether the body's result
(a2 at return) was compared, or treated as void and ignored. It called a body void when every caller
discarded a10, unless a2 was set by `movi a2, K` on every return path. A computed result that the
body writes only to return it was therefore never compared. For example,
`rfpll_cap_init_cal` ends with `or a2, a4, a2; retw`. So a source that returned the wrong value
could be graded `strong`.

## The rule now (fail closed)

`packet.result_sources` follows every write of a2 that reaches a return:
- **Deliberate:** some path takes the value to the return without reading it. A path through code
  the decoder does not know also counts as deliberate.
- **Leftover:** every such path reads the value first.
- **Pass-through:** no write at all; a2 is the incoming argument.

The result is compared unless one of these holds:
- ESP-IDF declares the function `void`;
- every pinned caller discards a10, the address is never taken, and no write is deliberate.

A C3 reconstruction's declaration no longer counts as evidence, and neither do callers discarding
a10 on their own.

## Fixtures that flipped from void to compared (14 libphy, 0 libcoexist)

libcoexist: only `coex_schm_status_bit_set` writes a2 deliberately, and ESP-IDF declares it `void`
(`esp_coexist_internal.h`), so it stays void.

| Body | Ledger before | Regrade under the compared result |
|---|---|---|
| set_channel_rfpll_freq | strong, whole | accepted; stays strong |
| pwr_limit_force | strong, whole | **rejected** (retail 0x3fc9c713, ours 0x3fc9c705): revoked, whole withdrawn |
| ram_tx_pwctrl_background | strong | **rejected** (retail 255, ours 0): revoked |
| wait_rfpll_cal_end | strong, whole | **rejected** (retail 0, ours a register leftover): revoked, whole withdrawn |
| phy_set_mac_data | fixture-held (approved in review 03) | accepted under the new fixture |
| phy_rfcal_data_sub | fixture-held (approved in review 03) | **rejected** (result): not promoted |
| rfpll_cap_init_cal | fixture-held | still held: `or a2, a4, a2 -> xor` at +0xc1 now survives as a real gap |
| correct_rfpll_offset, freq_get_i2c_data, pll_cap_mem_update, rfcal_txcap, rfpll_cap_track, rom_phy_freq_mem_backup, set_pbus_mem | no entry or fixture-held | re-prepared; held by other survivors |

None of the bodies whose approved survivor arguments relied on void flips: get_sar_sig_ref,
rfcal_rxiq, wr_rf_freq_mem and rxiq_get_mis all leave a2 as a leftover. Under the new rule, their
void decision rests on positive evidence (`ret_evidence.a2_sources`).

## What happens to the revoked bodies

`ledger.revoke` now also accepts a Claude writer's entry, because revoking for a proven wrong result
tightens the ledger. A revoked entry stays listed with its regrade id and the retail-vs-ours result,
and is counted nowhere.

A blind writer has rewritten the three sources from packets that declare the compared result. The
rewrites enter like any new source: grading, validation, any survivor review, then fresh reach
receipts before anything is `whole` again.

## Update, later on 2026-12-06

The table above records the state when the rule changed. `ledger/esp32s3.json` has moved since:
- The blind rewrites of `pwr_limit_force`, `ram_tx_pwctrl_background` and `wait_rfpll_cal_end`
  were graded with the compared result and are `strong` entries again, as new sources
  (survivor review 04). All three are `candidate`: none has run on a board.
- `phy_rfcal_data_sub` is `strong` as well, as a blind rewrite. The "rejected ... not promoted" row
  describes the earlier source.
- The ledger no longer lists revoked entries. The three revocations, with their regrade ids and
  retail-versus-ours results, are in `ledger/esp32s3-revocations.json`.
- Images built from the `strong` set before the revocation contained the wrong bodies, including
  the reach images of `evidence/s3-reach-01`, whose runs all passed.
