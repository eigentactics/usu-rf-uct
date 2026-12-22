<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mesh_get_subnet_nodes_num: child_mac (a0) is never NULL in domain (for review)

Author: a1222-mesh (claude/a1222-mesh), 2026-12-22. Status: **approved**. Review 70 checked §1 and §2;
the open premise P-39 (§3, §3a) is closed by `../../libmesh-p39/PROOF-P39.md`, which review 76's
follow-up approved (2026-12-22). Site 0x6 is in `tools/infeasible_sites.json` (reviewer "independent
Claude reviewer (coordinator-run), infeasible-review-76, 2026-12-22"); 0x12 (class L) and 0x2a (class A)
were already there. The cases it concerns are labelled beyond domain (`oracle/rv32/w5x_msg_fields.json`,
"nonnull").

Archive: the pinned C3 `libmesh.a` (sha256 `5158635a…2c70`). Offsets are from the named function.

## Claim

At entry of `mesh_get_subnet_nodes_num` (member `mesh_route.o`), a0 (`const mesh_addr_t *child_mac`)
is non-NULL. Hence these arms have no in-domain execution:

| Site | Instruction | Arm without witness |
|---|---|---|
| 0x6 | branch to `.L832` if a0 ≠ 0 | fall-through 0x8 (a0 = 0) |
| 0x12 | branch to `.L833` if a5 < a4, unsigned (2 < `g_log_level`) | both arms: only reached from 0x8 |
| 0x2a | branch to `.L851` if a5 = 0 (`g_osi_funcs_p`) | both arms: only reached from 0x12 taken |

(0x2a is also a class A site; this proof does not rely on that.)

## 1. Direct callers

A relocation scan of all 17 pinned archives (`R_RISCV_CALL`/`_PLT`, `R_RISCV_32`, `%hi/%lo` against
the symbol or `.text.mesh_get_subnet_nodes_num`) finds two references, both calls in `libmesh.a`:

1. `esp_mesh_get_subnet_nodes_num` +0xe0 (a tail call), reached only through `.L1662` (0xba).
   `.L1662` is the taken arm of the a0 ≠ 0 branch at 0x64, with s0 = a0 (copied at 0x62); at 0xd6 a0 = s0.
   No instruction between 0x62 and 0xd6 writes s0 (the indirect call at 0xc8 and the call at 0xca
   preserve s0 under the psABI; review 40 item 4 states this assumption for the same archive).
   So a0 ≠ 0 at this site.
2. `mesh_nwk_io_process` +0x11c (`.L175`): a0 = the word at s0+4, a1 = the word at s0+8, the io record's words
   +4 and +8. `.L175` is the io-type-2 case of the function's dispatch.

No ESP-IDF source or header outside the prebuilt libraries names `mesh_get_subnet_nodes_num`
(grep of `components/`; only `esp_mesh_get_subnet_nodes_num` is declared, in `esp_mesh.h`).

## 2. Who builds io records of type 2

`mesh_nwk_io_process` gets its record from `mesh_nwk_task_main` (+0x3390, a0 = sp+436), i.e.
bytes 4.. of a received nwk-queue message whose id (+0) is `MESH_NWK_IO_CFG` (39).

- `mesh_set_io_process` is the only function that copies an io record into such a message: it
  stores id 39 at +0 of a 184-byte stack message and `memcpy`s 20 bytes of its argument to +4
  (0x9c..0xa8), then calls `esp_mesh_push_to_nwk_queue`.
- Its 13 callers (all in `libmesh.a`) each build the record on their stack with a constant type at
  +0: `esp_mesh_stop_parent_reconnection` 7, `esp_mesh_set_router` 9, `esp_mesh_set_id` 1,
  `esp_mesh_set_type` 8, `esp_mesh_set_self_organized` 0, `esp_mesh_set_parent` 4,
  `esp_mesh_set_ie_crypto_funcs` 5, `esp_mesh_set_ie_crypto_key` 6,
  **`esp_mesh_get_subnet_nodes_num` 2**, `esp_mesh_get_subnet_nodes_list` 3,
  `esp_mesh_switch_channel` 10, `esp_mesh_look_for_network` 11, `esp_mesh_ps_get_duties` 12.
- In `esp_mesh_get_subnet_nodes_num` the type-2 record is built at `.L1663` (0xe8: type 2 at
  sp+28, s0 at sp+32 = record+4, a1 at sp+36), reached only from 0xd4, i.e. after the same
  the a0 ≠ 0 branch at 0x64 with s0 = a0. So record+4 ≠ 0.

## 3. Other producers of nwk message id 39 (premise P-39, for the reviewer)

The record reaches the body only if no other path posts a nwk message with id 39 whose +8 word
(record+4) can be 0. Of the 40 `esp_mesh_push_to_nwk_queue` call sites in `libmesh.a`, 38 store a
constant id at +0 of the pushed stack object shortly before the call (window scan; ids 6, 10, 18,
19, 21, 22, 23, 25, 31, 32, 34, 35, 37, 38, 43, 45 and 39 only in `mesh_set_io_process`). Two push a
variable id:

- `mesh_nwk_task_main` +0x2be pushes its sp+616 object. Its direct stores at sp+616 are the
  constants 48 (skip: not pushed), 6, 8, 17, 32, 33, 34 and 0 (0x30d4, a2 = 0); it also passes
  sp+616 to callees (`mesh_nwk_process_scan_done` stores 32 or 43 at +0; the others, at 0x340,
  0x496, 0x56a, 0x79c, 0xcaa, 0xe46, 0x1072, 0x13ba, …, are not yet checked here).
- `esp_mesh_nwk_task_init` +0x3ba pushes sp+72 after `mesh_process_parent_organized(sp+72)`.

**Closed (2026-12-22):** none of these callees stores 39 at +0 of the object it is given.
`../../libmesh-p39/PROOF-P39.md` §2 has the census (sp+616 holds only {6, 8, 17, 26, 31, 32, 33, 34,
36, 43, 48} at its push; review 76 re-derived the sp+72 half), with every escape row argued per function.
Review 76's follow-up approved it.

## 3a. What closes P-39 (review 70; recorded as debt)

Review 70 checked §1 and §2 and listed what a closing proof must show. All three are open:

1. **Store-through-argument census.** Transitive and anchor-aware, over every callee handed
   `mesh_nwk_task_main`'s sp+616 object and every callee handed `esp_mesh_nwk_task_init`'s sp+72 object:
   none stores 39 at +0, or any id-39 store comes with a non-zero +8.
2. **Every enqueue path to the nwk queue**, not only `esp_mesh_push_to_nwk_queue` call sites: all loads of
   the nwk queue handle global and its anchors, every adapter `_queue_send*` using it, that the handle
   does not escape, and a public-header check that no app-callable function posts to the queue (today no
   ESP-IDF declaration of `push_to_nwk_queue` or `mesh_set_io_process` is found).
3. **The receive side.** In `mesh_nwk_task_main`, the record at sp+436 that reaches `mesh_nwk_io_process`
   (+0x3392) is written only by a successful queue receive: show what a failed (aborted `portMAX_DELAY`,
   review 21) receive does, and that no other handler writes the sp+432.. buffer between the receive and
   the type-2 dispatch (else a stale buffer could carry a modified +8).

All three items are done: (1) PROOF-P39 §2; (2) PROOF-P39 §1 (review 76); (3) PROOF-P39 §4 (review 76).
Sites 0x6, 0x12 and 0x2a are proven.

## 4. Consequence for the cases

Searched cases 13, 14 and 17 of the A-1222 regrade (a0 = 0) are labelled "child_mac NULL". The
NULL `nodes_num` (a1) cases stay in domain: the public wrapper passes a1 unchecked.
