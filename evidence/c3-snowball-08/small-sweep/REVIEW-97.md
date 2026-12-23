<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 97: PROOF-mesh-cases.md (paraphrase)

Independent Claude reviewer (coordinator-run), infeasible-review-97, 2026-12-22. The review covered
claude/mesh-cases c39d2c68; the only change to the proof in 5a6cced1 (the §2 re-check paragraph) does
not affect its checks, which were made on the retail archives. All 17 pinned archives were checked
against `tools/c3-radio-archives.sha256` (ESP-IDF v6.1.1). This file paraphrases the reviewer's
verdict; it quotes no retail instructions.

## Verdict

| Item | Verdict |
|---|---|
| §1 guarded arguments, 8 sites in 7 bodies | APPROVED, all 8 |
| The five [P-abort-PMP] call-site verdicts | all hold: one dereference on every path, at offsets 18, 0, 0 and 0, from a non-stack base |
| §2 path lemma, `esp_mesh_send_xon` 0xf0 | APPROVED (with the fixed pathconst.py and by hand) |
| Hand cases (spot check of 8) | in domain for the credited arms; one text fix (routing_table case 0) |
| Mutation control | caught by guardnn_pmp and by the reviewer's own checker |

| Body | Site | Basis |
|---|---|---|
| `esp_mesh_best_effort_tx` | 0x122 (a1) | a stack address at both calls |
| `esp_mesh_delivery_toDS` | 0x6a (a0) | [P-abort-PMP] at `esp_mesh_process_ucast` +0x94c (offset 18) |
| `esp_mesh_forward_packet` | 0x8e (a0) | [P-abort-PMP] at `mesh_rx_task_main` +0x286 (offset 0) |
| `esp_mesh_recv_xon` | 0x68 (a0) | [P-abort-PMP] at `mesh_rx_task_main` +0x1c0 (offset 0) |
| `esp_mesh_send_mgmt` | 0x90 (a2) | all seven calls pass a stack address or a guarded argument |
| `esp_mesh_send_xon` | 0x90 (a0) | a guarded value plus a constant; a stack address |
| `mesh_process_mgmt_routing_table` | 0x88 (a0) | [P-abort-PMP] at `esp_mesh_process_options` +0x1ca (offset 0) |
| `mesh_process_mgmt_routing_table` | 0x264 (a1) | [P-abort-PMP] on the base pointer plus the review-16 constant rule (+3) |
| `esp_mesh_send_xon` | 0xf0 (a2, path lemma) | the two caller constants (1 and 0) both reach only 0xf4 |

No body is promoted by the review: the pool hold and the remaining analysis-debt sites still apply.

## What the reviewer did

1. **Caller census, re-derived.** The reviewer scanned the relocations of every member of the 17 archives
   (155,022 rows). Every reference to the seven bodies is a direct call (17 in all), matching the proof's
   table and guard-rows.txt. There are no address-forming, data-word, section-symbol or cross-section
   label references. Each body is alone in its section, defined once, and absent from ESP-IDF source
   outside the archive folders and from the ROM linker scripts. Two of the calls are tail calls. Each
   site tests the entry argument. `mesh_process_mgmt_routing_table` 0x264's register has a second
   definition, but it flows only to the exit.
2. **Non-NULL at every call.** The reviewer wrote an independent checker (not guardnn) and also traced
   each verdict by hand. With the [P-abort-PMP] rule it reproduces every NN verdict. Without the rule it
   reproduces the NOT-NN verdicts the proof's "Needs [P-abort-PMP]" column names. Each of the five PMP
   verdicts has exactly one dereferencing path, an ordinary load at a non-negative offset below 2048.
3. **Text fix: a1 wording.** `esp_mesh_process_options` +0x1ca a1 is the frame pointer plus 3, not a
   copy of it. It is NN by [P-abort-PMP] on the pointer plus the review-16 constant rule. Applied in
   PROOF-mesh-cases.md §1.
4. **Path lemma.** The reviewer traced the straight-line path to 0xf0 by hand and ran the fixed
   pathconst.py (review 94's and the branch's copy) with the spec {0, 1, 2, 3, -1}. Constants 0 and 1
   reach only 0xf4; the positive controls 2, 3 and -1 reach 0x6e. The branch's controls.py passes,
   including the review-94 sign-defect mutant.
5. **Hand cases.** The reviewer checked these cases against the disassembly: send_xon 0 and 1, recv_xon
   0, routing_table 0, forward_packet 0, delivery_toDS 0, best_effort_tx 0 and send_mgmt 0. Their
   arguments and fields match the real callers.
   - **Text fix:** routing_table case 0 uses separate buffers where the real call puts a0..a2 inside one
     frame. The credited arms still stand, because the bytes the body branches on and the regions it
     reads do not overlap in the real geometry. The case's domain sentence now says so; the bytes are
     unchanged.
   - Both mesh-cases clock scripts are monotonic.
6. **Observation outside this proof.** `oracle/rv32/mesh_ret_cases/esp_mesh_ie_monitor.json` (a scripted
   case from tools/mesh_ret_search.py, not a mesh-cases hand case) makes `_esp_timer_get_time` run
   backwards: 2^32 + 4096 µs, then 4096 µs. Its credited arm is decided on the first read, so it stands.
   Under the 2026-12-22 monotonic-clock ruling, what the case reaches after the second read does not
   count (census.json `pool_notes`; README "Hand cases").
7. **Mutation control.** The reviewer patched the only PMP dereference behind the +0x94c verdict: a
   negative offset and a different base register were both caught by both checkers, and the 2047 edge
   stayed NN.

The reviewer's working files (relocation census, checker, mutants) are in the reviewer's scratch
directory and are not published.
