<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasibility review 31: libespnow stub-audit sites (PROOF-infeasible-4)

Reviewer: independent Claude subagent, 2026-12-19. I did this without reading `proofs/` until
`reviewer/verdicts-before-proofs.txt` had been written.

Pinned archives (`~/esp/esp-idf/components/esp_wifi/lib/esp32c3/`):
- libespnow.a `5e12275896a7d56ca2cef900ad8a0a8a6dc8a0279c58bf4a7bf55f996620c226`
- libnet80211.a `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`

I extracted the members myself into `reviewer/espnow/` and `reviewer/net/`. Member hashes are in
`reviewer/hashes.txt`. Listings come from `riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=NAME`.

## Verdicts

| Site | Verdict |
|---|---|
| esp_now_deinit 0xc6->0xd0 | APPROVED infeasible |
| mt_send 0x10e->0x112 | APPROVED infeasible |
| mt_set_peer_rate_config 0x134->0x184 | APPROVED infeasible |
| mt_set_peer_rate_config 0x184 (both arms) | APPROVED infeasible (site never executed) |

## Independent derivation

### 1. esp_now_deinit 0xc6 -> 0xd0
- Site: 0xbc `call mt_deinit`, 0xc4 `mv s0,a0`, 0xc6 `bnez a0,.L44`. Nothing writes a0 between the
  call and the branch. The rela table shows that only 0xc6 references `.L44`. Execution reaches 0xc6
  only by falling through from the call.
- mt_deinit (manatick.o, GLOBAL T; the only definition in the seven C3 archives):
  - It has one `ret`, at 0x1fa, preceded by `li a0,0` (0x1f6). It makes no tail call.
  - Four other exits are `j` at 0x98, 0x128, 0x176 and 0x1bc. Their R_RISCV_RVC_JUMP targets are
    .L141 to .L144. The symbol values I read from the symtab, 0x98, 0x128, 0x176 and 0x1bc, equal
    each jump's own address, so these exits really are `j .`.
  - Each hang is reached either after the optional log call, or directly when the log function
    pointer is NULL.
  - The list-walk loop at .L100 can only reach a hang or 0x1fa.
- Result: mt_deinit returns {0} or does not return. The 0xd0 arm is infeasible.

### 2. mt_send 0x10e -> 0x112
- Site: 0xf8 call, then 0x100 `li a5,257`, then `beq`/`blt`, then 0x10c `li a5,-1`, then 0x10e
  `bne a0,a5`. Nothing writes a0 in this sequence, and no labels fall between 0xfc and 0x112.
- ieee80211_send_action_vendor_spec:
  - If construct returns nonzero, the function returns that value at 0x22.
  - Otherwise it tail-calls `ieee80211_post_hmac_tx` (`auipc t1`, `jr t1`).
- ieee80211_construct_action_vendor_spec has one `ret`, at 0x110. Its a0 comes from:
  - 0xb0, 257 (`ieee80211_alloc_action_vendor_spec` returned NULL, which is the allocation-failure path);
  - 0xf0 and 0xf2, 0x3004;
  - 0x346, 0.

  These are constants only, with no pass-through.
- ieee80211_post_hmac_tx (ieee80211_output.o, in section `.wifiextrairam.2`) returns:
  - 0x3002 after `ieee80211_recycle_cache_eb`, whose result is discarded;
  - 0 or 0x3012, depending on whether `pp_post` returned zero. The `pp_post` result is only tested with
    `beqz` and is never passed through.
- Return set: {0, 0x101, 0x3002, 0x3004, 0x3012}. -1 is impossible.
- ROM and override check:
  - The C3 ROM ld files bind `ieee80211_recycle_cache_eb`, `ieee80211_set_tx_pti` and (on eco7)
    `esf_buf_alloc`. All of their results are discarded, or tested only through construct's NULL check.
  - send, construct and post_hmac_tx have no C3 ROM binding. Bindings for post_hmac_tx exist only for
    the C2, C5, C61 and S31.
  - None of these symbols is weak, `--wrap`ped, or defined in IDF sources.

### 3 and 4. mt_set_peer_rate_config 0x134 -> 0x184, and site 0x184
- chm_get_band_from_chan (wl_chm.o, GLOBAL T, 4 bytes) is `li a0,1; ret`. It is the only definition
  and has no C3 ROM binding. This agrees with review 29.
- Site 0x134:
  - The call is at 0x106. Up to 0x134, only a3, a4 and a5 are written. The path runs either
    0x116 -> 0x120 or by fall-through.
  - 0x12a sets a4 = 1, so `bne a0,a4` can never be taken.
- Site 0x184 (.L473) is reached only through the branch at 0x134; rela and the label scan show no other
  reference. The instruction before it, at 0x182, is `j 0x140`, so nothing falls through into it.
  Site 0x184 is therefore never executed, and both of its arms are infeasible.

## Controls (`reviewer/retset.py`, `reviewer/controls.txt`, `reviewer/retset-original.txt`)

`retset.py` performs an over-approximating forward dataflow on a0. It:
- takes both arms of every branch;
- treats calls as returning `call:NAME`;
- treats tail calls as pass-through and resolves them recursively;
- treats `j .` as a hang.

It agreed with the hand derivation on the unmodified members:
- mt_deinit {0};
- send_action_vendor_spec {0, 0x101, 0x3002, 0x3004, 0x3012}. This includes the known nonzero 0x3002 and
  0x3012 found through the tail call;
- chm {1}.

I then patched one instruction in a copy of a member for each control:

| Mutation | Patch | Detected |
|---|---|---|
| M1 | post_hmac_tx 0x44 `li a5,0` -> `li a5,-1` | send set gains -1 |
| M2 | mt_deinit 0x1f6 `li a0,0` -> `li a0,1` | mt_deinit set {1} |
| M3 | chm `li a0,1` -> `li a0,2` | chm set {2} |
| M4 | construct 0xb0 (allocation-failure path) `li a0,257` -> `li a0,-1` | send set gains -1 through the non-tail exit |
| M5 | post_hmac_tx 0x44 `li a5,0` -> `mv a5,a0` | `UNRESOLVED(call:pp_post)` |

M5 passes the `pp_post` result through. The tool reports it as unresolved, which shows that a callee
pass-through would be flagged rather than silently dropped.

The tool found one bug of its own during the controls: it handled signs wrongly, so `li -1` printed as
-4294967297. I fixed it and reran everything.

## Comparison with PROOF-infeasible-4.md

I agree on all four sites, with the same return sets and the same exit addresses. Minor points, none
of which changes a verdict:
- Section 1 says the `li a0,1/7/3` instructions "set up wifi_log arguments". Only the `li a0,1` at
  0x94, 0x124, 0x172 and 0x1b8 and the `li a0,3` at 0x1ea are log levels. The others are arguments to
  real calls:
  - 0x4 `li a0,1` is for `esp_wifi_internal_offchan_cancel`;
  - 0x2c `li a0,7` is for `pp_unregister_tx_cb`;
  - 0x178 `li a0,1` is for `ieee80211_mt_key_is_mask_zero`.

  None of them reaches the `ret`.
- The proof does not state the ROM, weak-symbol or override check, or the no-clobber check on a0 at
  each site. I did both, and both are clean. Its citation of review 29 for chm is correct, and I
  confirmed the finding directly.
- The proof's side claim also holds: the other `>0x101` arm (0x120 -> 0x5c) is reachable with 0x3002
  or 0x3012.

## Disagreements
None material.
