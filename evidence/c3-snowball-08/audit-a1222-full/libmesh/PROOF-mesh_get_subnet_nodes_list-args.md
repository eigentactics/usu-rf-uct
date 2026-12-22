<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mesh_get_subnet_nodes_list: child_mac, nodes and nodes_num are nonzero in domain (for review)

Author: a1222-scmesh-ma (claude/a1222-scmesh-ma), 2026-12-22. Status: **approved**. Review 74 left §1–§2
unchallenged. Its premise P-39 (§3) is closed by `../../libmesh-p39/PROOF-P39.md`, which review 76's
follow-up approved (2026-12-22). Sites 0x8, 0x66 and 0x96 are in `tools/infeasible_sites.json` (reviewer
"independent Claude reviewer (coordinator-run), infeasible-review-76, 2026-12-22"); 0x14 and 0x72 were
already there (class L). The cases are labelled (`w5x_msg_fields.json`, "nonnull" a0, a1, a2).

Archive: pinned C3 `libmesh.a` (sha256 `5158635a…2c70`), member `mesh_route.o`.

## Claim

At entry of `mesh_get_subnet_nodes_list(const mesh_addr_t *child_mac, mesh_addr_t *nodes, int nodes_num)`,
a0 ≠ 0, a1 ≠ 0 and a2 ≠ 0. Hence:

| Site | Instruction | Arm(s) without in-domain execution |
|---|---|---|
| 0x8 | a branch to .L853 when a0 is non-zero | fall-through 0xa (a0 = 0) |
| 0x14 | a branch to .L854 when a5 < (unsigned) a4 (2 < g_log_level) | both: only reached from 0xa |
| 0x66 | a branch to .L857 when a1 is non-zero | fall-through 0x68 (a1 = 0) |
| 0x72 | a branch to .L878 when a5 >= (unsigned) a4 | both: only reached from 0x68 |
| 0x96 | a branch to .L878 when a2 is zero | taken, 0x18 (a2 = 0) |

(0x2e/0x34 and 0x7e/0x84 lie only behind 0x14 and 0x72; they already have approved class A/B entries.)

## 1. References

The relocation scan of the 17 pinned archives (every type, symbol or section, any addend) finds two,
both `R_RISCV_CALL` in `libmesh.a`: `esp_mesh_get_subnet_nodes_list` +0x11c (`mesh.o`, tail call) and
`mesh_nwk_io_process` +0x12c (`mesh_io.o`). ESP-IDF declares only the public wrapper (`esp_mesh.h`).

## 2. The public wrapper (`esp_mesh_get_subnet_nodes_list`)

- +0x62 s0 copied from a0; +0x64 a branch to .L1675 when a0 is non-zero, else return ESP_ERR_MESH_ARGUMENT.
- `.L1675` +0xba a branch to .L1676 when a1 is non-zero, else return.
- `.L1676` +0xf0/+0xf2 spill a1 to sp+12 and a2 to sp+8; +0xf4 a branch to .L1687 when a2 is zero returns.
- Then either the tail call at +0x11c with a0 = s0, a1 = an instruction of kind lw, a2 = an instruction of kind lw (reloaded at
  +0x10e/+0x10c), or (+0x124) an io record built at sp+28: type 3 at +0, s0 at +4, a2 at +8, a1 at
  +12, passed to `mesh_set_io_process`.

## 3. The io route

`mesh_nwk_io_process` +0x126..+0x12c calls the body with a0 = an instruction of kind lw, a2 = an instruction of kind lw, a1 =
an instruction of kind lw of the io record (the type-3 case of its dispatch). The records of type 3 come only from
the wrapper's +0x124 block above (of `mesh_set_io_process`'s 13 callers, only this one stores 3 at +0;
list in PROOF-mesh_get_subnet_nodes_num-nonnull.md §2), so +4, +8 and +12 hold the checked values.

**Premise P-39 (closed):** every nwk message with id 39 (`MESH_NWK_IO_CFG`) was sent by
`mesh_set_io_process` (`../../libmesh-p39/PROOF-P39.md`, approved in review 76's follow-up). So a type-3
record is built only by the wrapper's +0x124 block, and its +4, +8 and +12 are the checked values. The
same premise closes PROOF-mesh_get_subnet_nodes_num-nonnull.md §3.

## Cases

Searched cases 16–21 (a0 or a1 NULL) and the base cases with a2 = 0 (0, 4, 8, 11) are labelled; twins
of the a0/a1 NULL cases from the A-1222 log/max_connection rules are labelled with them.
