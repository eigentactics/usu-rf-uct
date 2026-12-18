<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 08: hand proofs (libmesh), approved in infeasible-review-08

The domain is the amended sentence (reviews 05/06). The tools are those of review 07
(rd.analyse reaching definitions, argaddr_verify's address-taken check).

## mesh_set_id 0x8 (`bnez a0`, NULL arm = fall-through)

- The tested register is the entry a0 (no other definition reaches 0x8).
- The function's address is never taken (no non-CALL relocation in the 15 census archives).
  It has exactly two direct calls (relocation scan over every libmesh member). Each is given here
  as auipc / jalr addresses; the reviewer quotes the auipc:
  - esp_mesh_set_id +0x102 / +0x106;
  - mesh_nwk_io_process +0x10e / +0x112 (mesh_io.o).
- mesh_nwk_io_process +0x10e/+0x112: a0 is defined only at +0x10a `addi a0,s0,4`, where s0's only reaching
  definition is io_process's entry a0. That parameter is non-NULL: it is review 07's site
  mesh_nwk_io_process 0x8 (the reviewer re-derived this link independently), whose only caller, mesh_nwk_task_main+0x3396, passes &stack+436. So
  a0 = (non-NULL DRAM address) + 4, which is not 0.
- esp_mesh_set_id +0x102/+0x106: a0's only definition is +0x100 `mv a0,s0`, and s0's only reaching
  definition at +0x100 is +0x62 `mv s0,a0`. The successor of +0x62 is +0x64 `bnez a0,0xb8`, with a0
  unchanged in between. A CFG walk from the NULL fall-through (+0x66), with jump-table edges and
  without re-entering +0x62, reaches neither +0x100 nor +0x106. So every path to the call has
  taken the non-NULL arm of +0x64 on the value now in s0, and a0 != 0 at the call.
- So mesh_set_id's a0 is never NULL in the domain, and the NULL arm cannot run.

## esp_mesh_set_non_mesh_connections 0xa (`bltz a0`, negative arm = taken)

- The tested register is the entry a0.
- The function's address is never taken. Its sole direct caller is esp_mesh_set_config+0x282.
- There, a0's only reaching definition is +0x27a `lbu a0,177(s2)`, which zero-extends to 0..255.
- So a0 >= 0 at entry, and the negative arm cannot run.

