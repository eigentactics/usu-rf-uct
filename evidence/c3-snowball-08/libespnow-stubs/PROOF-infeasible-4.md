<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libespnow stub audit: four sites the real callees make infeasible (for review)

The libespnow stub audit found four branch arms whose credit rested only on stub results the real
callee cannot return. Labels and in-domain twins recovered every other arm, and a case with a real
vendor-action result recovered `mt_send` 0x120 -> 0x5c. These four remain one-way. This file argues
that each missing arm is infeasible on a C3 with the pinned archives.

Return sets come from `tools/stub_retsets.py` (reaching definitions over the retail disassembly,
`retsets.json`), checked by a manual read of every exit, because the tool is not path-sensitive.
Offsets are within the named function, as `objdump -dr` prints them. Regenerate a listing with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn <archive> --disassemble=<function>`.

## 1. `esp_now_deinit` 0xc6 -> 0xd0: `mt_deinit` failed

- **Branch:** `esp_now_deinit` calls `mt_deinit` (0xbc), keeps the result in s0 (0xc4) and branches on
  it: `bnez a0, 0xd0` (0xc6). 0xd0 is the non-zero (failure) arm.
- **Callee (libespnow `mt_deinit`):** stub_retsets gives `{0x0}`. Manual read:
  - the function's only `ret` (0x1fa) follows `li a0, 0` (0x1f6);
  - every other exit is a self-jump (`j .` at 0x98, 0x128, 0x176, 0x1bc), an invariant hang;
  - the `li a0, 1` at 0x94, 0x124, 0x172 and 0x1b8 and the `li a0, 3` at 0x1ea are log levels;
  - the `li a0, 1` at 0x4 is `esp_wifi_internal_offchan_cancel`'s argument, the `li a0, 7` at 0x2c is
    `pp_unregister_tx_cb`'s, and the `li a0, 1` at 0x178 is `ieee80211_mt_key_is_mask_zero`'s;
  - none of these reaches the `ret` (review 31 correction).

  These hangs are the HANG_TARGETS cases of the earlier libespnow batch
  (`oracle/rv32/verify.py` HANG_TARGETS `mt_deinit`; the reviewed exemptions at the `mt_deinit`
  entry note "the four invariant hangs are HANG_TARGETS cases").
- **Conclusion:** `mt_deinit` returns 0 or does not return, so the 0xd0 arm is infeasible.

## 2. `mt_send` 0x10e -> 0x112: vendor-action send returned -1

- **Branch:** after `ieee80211_send_action_vendor_spec` (0xf8):
  - `== 0x101` -> 0x12e (0x104);
  - `> 0x101` -> 0x11a (0x108);
  - otherwise `!= -1` -> 0x5c (0x10e); `== -1` falls through to 0x112, which maps it to 0x306a.

  0x112 needs the result -1.
- **Callee (libnet80211 `ieee80211_send_action_vendor_spec`):** two exits.
  - `ieee80211_construct_action_vendor_spec`'s result, returned unchanged when non-zero (0x12 ->
    0x22 `ret`). Construct returns `{0x0, 0x101, 0x3004}`:
    - 0x101 at 0xb0, after the allocation fails;
    - 0x3004 at 0xf0;
    - 0 at 0x346 on success, all through the epilogue at 0xf4.
  - Otherwise a tail call (0x1a, `jr t1`) to `ieee80211_post_hmac_tx`, which returns:
    - 0x3002 (0x16, cache path);
    - 0 (0x44, `pp_post` succeeded);
    - 0x3012 (0x48, `pp_post` failed).

    It passes no callee value through.
  - So the send returns `{0x0, 0x101, 0x3002, 0x3004, 0x3012}`, matching stub_retsets: never -1.
- **Conclusion:** the 0x112 arm is infeasible. The other `> 0x101` arm (0x120 -> 0x5c) is reachable
  with 0x3002 or 0x3012, and the new real-result cases cover it.

## 3. and 4. `mt_set_peer_rate_config` 0x134 -> 0x184, and site 0x184: band other than 1

- **Branch:** the band, the result of `chm_get_band_from_chan`, is compared with 1: `bne a0, a4, 0x184`
  (0x134, a4 = 1). Site 0x184 (`bne a3, a4, 0x18e`, two arms 0x188 / 0x18e) is reached only through
  that arm.
- **Callee:** `chm_get_band_from_chan` returns 1 on the C3: stub_retsets gives `{0x1}`. That is
  review 29's finding (A), "`chm_get_band_from_chan` always returns 1"
  (`evidence/c3-snowball-07/smartconfig/infeasible-review-29/REVIEW.md`).
- **Conclusion:** the 0x134 -> 0x184 arm and both arms of site 0x184 are infeasible. Site 0x184 is
  then never executed in domain. The never-executed ratchet is raised by 1 for it, pending this
  review.

## Checks common to all four sites (added after review 31, which did both and found them clean)

- **No clobber:** nothing writes a0 between each call and its branch.
  - `esp_now_deinit` 0xbc -> 0xc6: only `mv s0,a0` in between, and 0xc6 is reached only by falling
    through from the call.
  - `mt_send` 0xf8 -> 0x10e: `li a5`/`beq`/`blt` only, and no label between 0xfc and 0x112.
  - `mt_set_peer_rate_config` 0x106 -> 0x134: only a3, a4 and a5 are written, with a4 = 1 at 0x12a.
    0x184 is reached only from 0x134: the instruction before it is `j 0x140`, and no other relocation
    references it.
- **ROM, weak symbols and overrides:**
  - `mt_deinit`, `ieee80211_send_action_vendor_spec`, `ieee80211_construct_action_vendor_spec`,
    `ieee80211_post_hmac_tx` and `chm_get_band_from_chan` have no C3 ROM binding. post_hmac_tx is
    ROM-bound only on other chips.
  - None of them is weak, `--wrap`ped, or defined in ESP-IDF sources.
  - The ROM-bound helpers they call (`ieee80211_recycle_cache_eb`, `ieee80211_set_tx_pti`, eco7
    `esf_buf_alloc`) have their results discarded or only NULL-checked, so they do not reach a return
    value.

## Review

Independent review 31 approved all four sites, rejected none, and derived the same return sets and
exit addresses (`infeasible-review-31/`).

## Effect until review

- `esp_now_deinit` 4/8 -> 3/8, `mt_send` 11/15 -> 10/15, `mt_set_peer_rate_config` 38/52 -> 36/52.
- All three go from strong to partial, so **libespnow is not complete pending this review.**
- On approval, the four sites become reviewed exemptions, and the three bodies return to strong.
