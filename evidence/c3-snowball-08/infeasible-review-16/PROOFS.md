<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Argument-chain sites (c3-snowball-08, approved by infeasible-review-16)

Ten libmesh conditional-branch sites. Each is a NULL (or zero) test whose one arm no in-domain call can
take, because every real caller passes a non-NULL value. The arm rule is the coordinator's of
2026-12-18: arguments are judged from the real callers. The chain rule is the same day's: a parameter
plus a constant c < 2048, chained through proven parameters, is sound; untyped local anchors at offset 0
of a defined .bss section count as defined addresses.

For each site:
- the **site**: body+offset, the instruction, and which arm is infeasible;
- the **callers**: every reference to the body in the 17 pinned archives (argaddr_verify v3 check C2
  passes for all ten: no address is taken anywhere; calls only);
- the **argument**: how every reaching definition at every call site is non-NULL.

argaddr_verify (v3, reviewed in infeasible-review-16; shipped here as v4 with that review's four soundness
fixes and the site-kind check, `argaddr_verify/`) is shipped with its controls (`argaddr-controls/`, 18
synthetic controls plus the reviewer's x1/x2; README lists the expected verdicts). It accepts sites 8-10
outright. It rejects sites 1-7 at exactly the step the hand proof covers (`v3/hand-sites-v3.json`):
a stack spill slot, a dominating guard, a bounded loop induction, or a caller outside libmesh. Per the
coordinator, its output is supporting evidence only; every site below is also argued by hand.

## Hand proofs

**1. esp_mesh_send_rtable_request +0x8 `bnez a0` (NULL arm infeasible).**
- Only caller: esp_mesh_nwk_redundant_route +0xcc, with a0 = a1 = `lw 44(sp)` at +0xa2.
- The 44(sp) slot has three stores: +0x7e, +0xfc and +0x17e. Only +0x7e reaches +0xa2: +0x7e..+0xa2
  is straight-line, nothing branches into that range, and `bne a4,a5` at +0xa4 goes to +0xca, which
  calls. No stack address escapes the function (review 16).
- +0x7e stores a0+10, where a0 is redundant_route's own parameter. That function's only caller,
  mesh_nwk_task_main +0x22b8, passes `addi a0,sp,432`. So the argument is stack+432+10: inside the
  coordinator rule by itself. The `bnez a0` guard at +0xc is redundant.

**2. mesh_malloc_rmv_announcement +0x2a `beqz a0` (NULL arm infeasible).**
- Only caller: mesh_pack_rmv_announcement +0x26.
- a0 is s3 (= its a1) if `bnez s3` at +0x1a is taken, else `addi a0,sp,30` at +0x1e. Both are non-NULL.

**3. esp_mesh_get_optlen +0x0 `bnez a0` (NULL arm infeasible).**
- Only caller: mesh_process_mcast_cover_node +0x16a, with a0 = s8 = s3+14 (+0x15c).
- s3 = `lw 0(a0)` at +0xde (the mesh context's packet-data pointer), tested `bnez s3` at +0xe2 →
  .L216 (+0x118).
  - The block before +0x118 ends in `j` (+0x116), and nothing else targets +0x118..+0x16a.
  - s3 has no other definition in the function; the other `lw s3` (+0x74) is the epilogue restore.
- Under the coordinator's ruling of 2026-12-18 (guarded value + constant), s3 is a pointer the program
  dereferences: the caller loads `lbu 15(s3)` at +0x18a, and the callee reads through its argument.
  Every C3 memory region lies far below 0xFFFFF800, so s3+14 cannot wrap to 0.

**4. esp_mesh_create_mbox +0xa `bnez a0` (NULL arm infeasible).**
- All callers, with their a0:
  - esp_mesh_start (+0x16c / +0x184 / +0x19c: .LANCHOR2 / .LANCHOR1 / .LANCHOR33);
  - esp_mesh_nwk_task_init (.LANCHOR64);
  - esp_mesh_send_block_init (.LANCHOR3);
  - esp_mesh_rx_task_init (.LANCHOR0);
  - esp_mesh_tx_task_init:
    - +0xae: .LANCHOR4;
    - +0xc8: .LANCHOR4+24;
    - +0x1e6: .LANCHOR6;
    - +0x200: .LANCHOR10;
    - +0x150: the loop pointer s7.
- Every anchor sits at offset 0 of a defined .bss section (rule b).
- The loop: s7 = .LANCHOR0 at +0x104, then `addi s7,s7,12` at +0x15a per iteration. s3 runs 0..13
  (`li a5,14; bne s3,a5` at +0x158/+0x15c), so the argument is .LANCHOR0 + 12k with k <= 13: offset at
  most 156 < 2048.

**5. esp_mesh_free_mbox +0x8 `bnez a0` (NULL arm infeasible).**
- Callers pass:
  - anchors: esp_mesh_stop ×3, mesh_nwk_task_deinit, mesh_send_block_deinit, mesh_rx_task_deinit,
    mesh_tx_task_deinit +0x15e / +0x19a;
  - loop pointers in mesh_tx_task_deinit:
    - s1 = .LANCHOR0 + 12k, k = 0..13 (`bne s1,s3`, s3 = .LANCHOR0+168);
    - s0 = .LANCHOR0 + 144 + 12k, k = 0..1 (same bound);
    - s1 = .LANCHOR4 + 24k, k = 0..1 (bound s2 = .LANCHOR4+48).
- Every offset is at most 156.

**6. ieee80211_vnd_mesh_quick_get +0xe `beqz a0` (taken arm infeasible).**
- The only reference in the pinned archives is libnet80211 ieee80211_ioctl.o wifi_mesh_ie_get_progress
  +0xa, a tail call (`auipc t1; jr t1`) with a0 = `lw 12(a0)` (+0x4).
- That value is tested `beqz a0` at +0x6, which returns 258 without the call. So a0 is non-NULL at the
  call. (libnet80211 is read only, not changed.)

**7. mesh_set_ie_crypto_config +0x0 `beqz a0` (taken arm infeasible).**
- The only references are libnet80211 ieee80211_ioctl.o wifi_mesh_ie_crypto_funcs_set_progress +0x1e
  and wifi_mesh_ie_crypto_key_set_progress +0x36. Both pass `addi a0,sp,12` immediately before the
  call (straight-line from +0x1a / +0x34).

## v3-accepted sites, also checked by hand

In each, the tested register is the entry value of that parameter (no earlier definition), and every
call site sets the argument with `addi rX,sp,c` in straight-line code just before the call, with no
branch into that window:

**8. mesh_find_root_competitor +0x1a `bnez a4`.**
- esp_mesh_parent_select +0x7d0: a4 = sp+250 (+0x7c0).
- mesh_vote_root_candidate +0x142: a4 = sp+210 (+0x132).
- mesh_vote_root_candidate +0x45a: a4 = sp+210 (+0x44e).

**9. mesh_select_parent_try_rssi +0x42 `beqz a3`.**
- mesh_select_parent +0x108: a3 = sp+24 (+0x100).

**10. mesh_select_set_ignore +0x2e `beqz a2`.**
- mesh_select_parent +0x76: a2 = sp+28 (+0x6e).

## Held

mesh_add_invalid_rc +0xa. One caller (_mesh_find_root_competitor) passes a guarded parameter (`bnez a2`
at +0xc8). The other, mesh_is_last_rc_existing, walks a list by its stored count (`bne s5,s2`), not by
the next pointer. Its proof needs the list-count invariant written down first.
