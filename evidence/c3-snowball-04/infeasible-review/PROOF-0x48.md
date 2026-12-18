<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasibility proof for review: wapi_sm_wpi_crypt.part.0 0x48 (C3 snowball 04)

One site, replacing the rejected 0x42 (infeasible-review-03). Domain: as in infeasible-review-03
(evidence/c3-snowball-04/infeasible-review/PROOFS.md), same assumptions.

Site: wapi_sm_wpi_crypt.part.0 +0x48 `bne s4,a5,94` (enter the byte-tail loop at +0x94..+0xb2).
s4 = len & 15 (`andi s4,s1,15` at +0x30, s1 = a2 = len at +0x8); a5 = 0 at +0x46 and counts the
tail bytes (+0xb0) up to s4. Never-taken arm: s4 != 0, i.e. len not a multiple of 16.

Callers (snapshot evidence/reloc-search.txt, every relocation in every section of the 17 pinned C3
archives): two R_RISCV_CALL tail calls, in wapi_sm_wpi_encrypt (+0x4) and wapi_sm_wpi_decrypt.
- wapi_sm_wpi_decrypt has no caller (no relocation names it; coordinator ruling no-c3-caller,
  evidence/c3-snowball-04/dispositions.json).
- wapi_sm_wpi_encrypt (+0x0 `beqz a2` returns 1 for 0; +0x2 `li a5,0`; +0x4 tail) passes a2
  unchanged. Its only caller (reloc-search: one R_RISCV_CALL) is wapi_process_packet_type +0x54e
  with `li a2,16` at +0x54a.
So len = 16, s4 = 0, and 0x48's taken arm (the byte tail) is unreachable. With len 16 the loop-top
test 0x42 runs both ways (one block, then exit), which the fixture's length-16 cases show
(commit 4e53b25f).
