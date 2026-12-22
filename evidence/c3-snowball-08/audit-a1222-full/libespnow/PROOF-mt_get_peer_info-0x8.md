<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_get_peer_info 0x8: the NULL-address arm is infeasible (one residual premise)

Status: for independent review. Author: a1222-wifi-small (Claude). Audit A-1222-full WRONG
(mt_get_peer_info; fork-espnow_mt WRONG 4).

Site (retail libespnow.a `manatick.o`, `.text.mt_get_peer_info`): 0x08 `bnez a0, 0x3e`. The
arm 0x08 -> 0x0a is `mac == NULL`. It runs the class A/B guards 0x12/0x18 and returns NULL.
The only witness is generic case 0 (a0 = 0).

## 1. Callers

Relocation scan of the 17 pinned archives (symbol and `.text.mt_get_peer_info`): exactly two
`R_RISCV_CALL`s, at `esp_now_switch_channel_tx` +0xc6 (libespnow `espnow.o`) and
`offchan_txop_start` +0x7c (libnet80211). No data relocation, so it is not address-taken. No
ROM alias, no ESP-IDF source reference.

## 2. esp_now_switch_channel_tx +0xc6: a0 = config + 17

- 0x0e `mv s2, a0` (the public `config` argument).
- 0x20 `beqz s2, 0x4c` returns ESP_ERR_INVALID_ARG; 0x24 `lhu a5, 24(s2)` dereferences it.
- Every path from 0x24 to 0xbc reaches it without writing s2 (the only write, `lw s2, 332(a5)`
  at 0x8c, lies on the create-failed path that jumps to the return at 0x4c).
- 0xbc `addi s1, s2, 17`; 0xc4 `mv a0, s1`.

By the review-16 rule (pointer tested non-zero and dereferenced, plus a constant 17 < 2048),
a0 != 0.

## 3. offchan_txop_start +0x7c: a0 = ctx + 4

`offchan_txop_start` is itself address-taken: its only references are HI20/LO12 at
`offchan_action_tx_sess_handler` +0x14/+0x1e, which pass it as the start callback to
`chm_start_op` together with ctx = `lw 0(msg)` (+0x30). `chm_start_op` stores callback and
context together at `g_chm`+20/+16 (+0x30/+0x38). `chm_change_channel` loads both (+0x36/+0x3a)
and calls `s4(s5, 0)` at +0x90, after `beqz s4`.

ctx is msg+0, which `offchan_action_tx_req` stores at +0x232 (`sw s2, 0(s1)`): s2 is the
allocation result of +0x10c, tested `bnez` at +0x116 and written through at +0x1ee
(`sb s3, 36(s2)`) and by the memcpy at +0x1d0. msg (s1) is itself an allocation tested at
+0xe6. In `offchan_txop_start`, s0 = a0 is unchanged from +0x20 to +0x78 (`addi a0, s0, 4`).
So a0 = ctx + 4 with ctx a non-NULL, dereferenced pointer (review 16).

## Residual premise (heap field)

That `g_chm`+16 holds the ctx stored with `offchan_txop_start` when +20 holds that callback.
Writers found by scanning every function that references `g_chm` (22 in libnet80211): only
`chm_start_op` stores +16/+20 (both, from one call), and `chm_end_op` / `chm_change_channel`
clear +4..+27 together by memset. `g_chm` is a heap object, so a points-to lemma (no other
interior pointer into it) is still owed; until then this is analysis debt, not a proof gap in
the instruction facts.

## Claim

With that premise, mt_get_peer_info is entered only with a0 != 0, and the arm 0x08 -> 0x0a is
never taken in domain. 0x08 then goes to `tools/infeasible_sites.json` after approval. The
class A/B sites 0x12/0x18 are only on that arm and become unreached. Case 0 is labelled.
