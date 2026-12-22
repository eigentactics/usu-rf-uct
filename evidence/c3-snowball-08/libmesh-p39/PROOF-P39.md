<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# P-39: only mesh_set_io_process produces nwk message id 39 (for independent review)

Author: p39 (claude/p39), 2026-12-22. Status: **approved** by review 76's follow-up (independent Claude
reviewer, coordinator-run, `~/scratch/review-76/VERDICT.md`, section "P-39 (follow-up)", 2026-12-22):
R1–R3 hold and the windows are named. Its four non-blocking changes are applied here (claude/p39-apply):
a deterministic `census.txt`, the closure size, the count argument in R3, and the @param citation in §5.
The infeasible entries that rest on this proof are listed in `tools/infeasible_sites.json` with that review.

Archives: the seven pinned C3 radio archives (`tools/c3-radio-archives.sha256`), in particular `libmesh.a`
sha256 `5158635a…2c70` and `libnet80211.a` `ce1d11b7…36791290`. Offsets are retail section offsets.
Regenerate listings with `riscv32-esp-elf-objdump -dr --disassemble=NAME`; no disassembly is committed.

## What P-39 is, and what rests on it

**P-39.** Every message with id 39 (`MESH_NWK_IO_CFG`) that `mesh_nwk_task_main` receives from the nwk
queue was sent by `mesh_set_io_process`.

Consequences, given the facts already reviewed (review 22, 2026-12-18; review 76, 2026-12-22):
`mesh_set_io_process` writes id 39, then copies the 20-byte record its caller passes. Its 13 callers each
build that record on their own stack with a constant subtype 0..12 at +0.

- **Type 3** records come only from `esp_mesh_get_subnet_nodes_list`'s +0x124 block. That block stores
  the checked non-zero `child_mac` at +4, `nodes_num` at +8 and `nodes` at +12.
- **Type 9** records come only from `esp_mesh_set_router` +0xa0..+0xa6. That block stores the checked
  non-NULL `s0` at +4.

What this premise gates:

| Entry | Status before | Effect if P-39 is accepted |
|---|---|---|
| `mesh_nwk_io_process` 0x6e (subtype > 12) | approved, review 22; later reviews treated P-39 as open | stands |
| `mesh_set_router` 0xa (NULL arm) | approved, review 22; same | stands |
| `mesh_set_router` 0x16 | review 76 CONDITIONAL on P-39 | dominated by 0xa |
| `PROOF-mesh_get_subnet_nodes_list-args` (a1222-scmesh) | P-39 open (reviews 74, 76) | §3 premise closed |
| `PROOF-mesh_get_subnet_nodes_num-nonnull` (a1222) | P-39 open (review 70) | the same premise |

If a reviewer rejects this proof, all five must be held together. That means withdrawing or holding the
two review-22 entries in `tools/infeasible_sites.json`, so that the ledger stays consistent (review 76 §1a).

## 1. Every way into the nwk queue (review 70/74 item 2): re-derived by review 76, re-checked here

- `mesh_nwk_mbox` is `.bss.mesh_nwk_mbox`, a local section of `mesh_parent.o`. Its names are
  `.LANCHOR64` and the section symbol.
- Across the seven archives, 12 relocations name either one. All 12 are in `mesh_parent.o`, in four
  functions:
  - `esp_mesh_push_to_nwk_queue` (3);
  - `mesh_nwk_task_deinit` (3);
  - `esp_mesh_nwk_task_init` (4);
  - `mesh_nwk_task_main` (2).

  Review 76 counted the same.
- The other `.LANCHOR64` is in `mesh_quick.o`. It is a different local symbol.
- What each function does with the handle (review 76 §3, item 2):
  - `push_to_nwk_queue` is the only function that sends on it.
  - init creates the queue, with 184-byte items.
  - deinit frees it.
  - task_main receives from it. The handle never leaves `s6` there.
- There are 40 `R_RISCV_CALL esp_mesh_push_to_nwk_queue` sites. Review 22's count of 41 includes a call
  made from inside the function.
- Of the 40 sites:
  - 38 push an object whose word 0 is a load-immediate constant other than 39 on every store, or the id 39 of
    `mesh_set_io_process` (review 76);
  - `esp_mesh_nwk_task_init` pushes its sp+72 object only when the id is not 48, and the values reaching
    it are 6, 43 and 36 (review 76 item 1, sp+72 half);
  - `mesh_nwk_task_main` +0x2c2 pushes its follow-up object at sp+616 (§2).
- No ESP-IDF header or source, and no C3 ROM script, names `push_to_nwk_queue`, `mesh_set_io_process`,
  `mesh_nwk_io_process` or `mesh_nwk_mbox` (review 76).

## 2. The sp+616 follow-up object (item 1): a machine census replacing overflow-closure.md

`p39flow.py` (this directory) is a new tool. It is flow-sensitive within each function and interprocedural
through context-insensitive summaries, iterated to a fixpoint over the direct-call closure of
`mesh_nwk_task_main`: 357 functions, out of the 2,901 in the seven archives' listings. `run.sh` also
asks for the summaries of seven functions outside it (the progress functions of R1/R2, the ioctl pair,
and R3's callees), so 380 functions are analysed in all. The census header prints both figures. The
earlier text's 379 came from a run with two of those seven added. Its root is the **whole
frame** of `mesh_nwk_task_main` (864 bytes), not only sp+616. Any frame address handed to any callee is
therefore followed, at any distance from the type word, through any depth of calls.

How the tool works:

- **Addresses.** They come from relocations only: `%hi`/`%lo` pairs, `.LANCHORn` and section symbols,
  with addends. objdump's `# <sym>` comments are never used.
- **Atoms.** A value is a set of atoms:
  - S: this frame plus an offset;
  - P: an argument register plus an offset;
  - constants;
  - globals;
  - OS-adapter slots;
  - X, any other scalar.
- **Pointer atoms are never dropped.** Arithmetic the transfer does not model keeps an S or P atom at an
  unknown offset. Each of these is reported:
  - a store of an S or P atom anywhere but the frame;
  - a frame address reaching an indirect call;
  - an external without an ext-table entry, or with a retaining one;
  - an OS-adapter slot outside stackuse's `OSI_QUIET`;
  - a callee reading a frame slot that holds an address.
- **Externals.** They use `libnet80211/pointsto/ext/ext_table.json`: pt-arity's per-function table with
  provenance and its own checker. This is the A-EXT discharge the 12-21 ruling requires.
- **OS-adapter slots.** They come from `osi_arity.py`'s table, generated here from ESP-IDF v6.1.1
  `wifi_os_adapter.h` (`osi_arity.json`). Three slots are modelled explicitly:
  - `_queue_recv` writes one item (184 bytes) at its a1;
  - `_queue_send_to_back` and `_queue_send_to_front` read 184 bytes at a1 and keep nothing. FreeRTOS
    `xQueueGenericSend` copies `uxItemSize` bytes into queue storage. The item size is 184, from
    `esp_mesh_create_mbox(&mbox, 96, 184)`.
- **`_log_write`/`_log_writev`** only format what they read. `pct_n.py` finds no `%n` conversion
  anywhere in the seven archives (0 hits). Its controls find `%n`, `%hhn` and `%-08.3ln`, and do not
  find `%%n` or `%d`.
- **Frame memory.**
  - A store through one known S atom is a strong update.
  - Callee writes through frame addresses are weak.
  - Writes at unknown offsets join into every slot and are reported as UNKNOWN.
- **Branch refinement.** Branches drop the constants that contradict each edge. Loops that count with
  constant bounds of up to 16 trips are therefore exact.
- **Widening.**
  - Constants give way to X after 24 visits of a block, and only when more than 16 are present.
  - X absorbs constants.

**Result.** `census.txt` comes from `run.sh`. The `PUSH` line for the only push of sp+616 is:

    PUSH  mesh_nwk_task_main+0x2c2  a0={sp-248}  sp+616:{17,26,31,32,33,34,36,43,48,6,8}

The set has no 39 and no non-constant. The `STORE` lines list every store that can reach
[sp+616, sp+620), with its site, value and the callee path. They are:

- the direct stores 48, 6, 32, 8, 17, 34, 33, 0/48/X (+0x30d4, §3) and 48 (+0x3144);
- the callee stores 26 (`yield_roots_monitor`/`announce`), 32 and 43 (`scan_request`, `scan_done`),
  6, 43 and 36 (`look_for_network` → `parent_organized`), 6 and 43 (`no_parent` → `allow_switch`),
  31 and 26 (`ie_change`), 43 (`reselect`) and 6 (`node_`/`root_process_disconnect`).

This is review 22's set, including its erratum (+0x10a4, 17).

The `CALLEE` table lists the 196 (function, register) pairs that receive a frame address transitively,
with each pair's read ranges, write ranges with values, and escapes. It replaces the hand table:

- The conflict-roots writers are now computed exactly by the counting-loop refinement, with no hand bound
  and no UNKNOWN line:
  - `add`/`remove`/`find_conflict_roots`;
  - `yield_roots_announce`/`monitor`;
  - `check_conflict_roots` a2, whose writes stay in the 72-byte table at sp+360.
- `leaf` → `remove_children` → `pack_rmv_announcement`, `esp_mesh_nwk_redundant_route`, `scan_done`
  (a1 at offsets 0 and 1), and the libc and OS-adapter calls are all in the table.

**Escape rows** (the `ROOT FLAGS` FRAME-ESCAPE lines). There are seven, in three groups. Each has its own
justification, so none rests on a bare premise:

- **R1, `esp_mesh_set_router_bssid` (+0xf36 with sp+469; +0x34d0 with sp+436).** The function stores the
  frame address at +12 of a 24-byte request it zallocs, sets the progress function
  `wifi_mesh_router_bssid_set_progress` at +4, and tail-calls `ieee80211_ioctl`.
  - The progress function's summary is `a0 reads=12:4 writes=-`. Its listing loads +12 and passes it to
    `memcpy` only as the source, length 6, into `.LANCHOR178`. That is a read.
  - `ieee80211_ioctl_process` writes +12 (the result) and never loads it.
  - `ieee80211_ioctl` loads +12 only as the status it returns. `mesh_nwk_task_main` discards that return
    at both sites: a0 is overwritten at +0xf3a/+0x34d8 before any read.
  - Lifetime: the 2026-12-20 request-block ruling, narrowed by review 75, applies.
    - On an aborted wait, `ieee80211_ioctl` frees the request before it returns. Any later access by
      ppTask is past the UB point.
    - Until then the address names `mesh_nwk_task_main`'s live frame, and only reads go through it.
- **R2, `mesh_nwk_check_conflict_roots` → `mesh_send_roots_gone` (+0x2c36, +0x2cac, +0x2dd0; a1 = sp+224).**
  `send_roots_gone` +0x68..+0x70 builds, on its own stack, {word 262, a0 at +4} and passes it to
  `esp_wifi_vnd_roots_set`.
  - `esp_wifi_vnd_roots_set` stores that address at request +12, with `wifi_mesh_roots_ie_set_progress`
    at +4.
  - The progress function loads the record's word (type = (262 >> 1) & 127 = 3), its +4 (the frame
    address) and its byte +1 (n = 1). It tail-calls `ieee80211_vnd_mesh_roots_set(type, ptr, n)`.
  - That function's a1 summary is `writes=0:1,1:1` (X) with no escape. These are `_mesh_remove_gone`'s
    two bytes, so the writes land at sp+224 and sp+225, which is 392 bytes below the word.
  - Lifetime: as in R1. The request is freed before `send_roots_gone`'s frame can die, so a stale record
    is read only past the UB point.
- **R3, `esp_mesh_scan_done` a1 (+0xc7c, sp+192) and `esp_mesh_scan_done_vote` a1 (+0xb74, sp+620).**
  Each spills its a1 (a `mesh_nwk_task_main` address) into its own frame: scan_done at entry−308, vote at
  entry−180 and entry−184. Each then passes the address of its own candidate record (scan_done sp+116 =
  entry−284; vote sp+84 = entry−172) to `mesh_parent_insert_candidate`, and scan_done also passes it to
  `scan_result_print`.
  - `rows_r3.py` lists the spilled slots and every call in the two callees that passes an address
    derived from their pointer argument, with the callee's unknown-offset reads.
  - **Count 1 at every call.** All six calls of `mesh_parent_insert_candidate` pass a1 = 1 (a load of the
    constant 1 into a1 immediately before the call):
    - `esp_mesh_scan_done` +0x3a6, +0x428, +0x516 and +0x5ec;
    - `esp_mesh_scan_done_vote` +0x21a and +0x268.

    In the callee, +0x8e copies a1 into s4 and +0x90 sets s1 to 0. The loop test at +0xa2 is a branch
    when s1 != s4, and the step at +0xf4 adds 1 to s1. So the element loop runs for element 0 only, and
    the step that adds 108 to s0 never reaches a second element.
  - The a0-derived accesses are therefore a0+0, +6, +8 and +92 (a pointer load). The only write through
    a0 is `memcpy(a0+6, …)` of at most 32 bytes (`strnlen` bound), inside the 108-byte record.
  - The additions of 8 to s0 at +0x30/+0xc2 complete an upper-immediate load of 0x4000 into s0: a log
    constant (0x4008), not an address.
  - `scan_result_print` passes a1+0 (memcmp) and a1+6 (`mesh_ie_type2str`, `mesh_printf`). Its summary's
    single `?` read is the unknown extent of memcmp/`mesh_printf` from those non-negative starts.
  - Every offset is non-negative. The spilled slots lie 24 bytes (scan_done) and 8 to 12 bytes (vote)
    below the record, so the spilled task_main address is never loaded by either callee.
  - `rows_r3.py` lists the spilled slots and every call in the two callees that passes an address derived
    from their pointer argument, with the callee's unknown-offset reads. The tool's `?` offsets in
    `insert_candidate` come only from widening the +108 step, which the count argument makes moot.
  - This is the census's only hand row. Review 76 re-derived it by hand.

ROM: no function in the closure is bound to ROM by a C3 ROM script except memset, strnlen, memcmp,
memcpy and `__floatunsisf`, which all have ext-table entries.

**Controls.**

- `controls/controls.sh` plants 13 cases in `c_p39.S` (19 checks, all ok). They cover:
  - a callee constant write;
  - an overlapping callee write of 39;
  - a variable-offset writer;
  - a callee that keeps the address;
  - a function-pointer call;
  - a frame address in a slot a callee reads;
  - a direct store that reaches the push, and one that is killed;
  - a two-level write with an argument value;
  - an untabled external;
  - a conditional write;
  - a bounded counting loop, exact;
  - a counting loop that reaches the word.
- `controls/mutations.sh` mutates the retail listing:
  - M1 (`reselect` stores 39 instead of 43): 39 appears in PUSH;
  - M2 (the +0x3144 kill's store offset changed to 620): PUSH becomes {X};
  - M3 (the `remove_conflict_roots` loop bound 10 → 90): PUSH becomes {X};
  - M4 (the +0x30d4 store's offset changed to 612): PUSH unchanged.

  All four behave as stated.

## 3. The +0x30d4 → +0x3144 kill (item 2), on every path

- `.L3338` (+0x30ce) is entered from +0x30ca (a branch when a5 is non-zero) and by fall-through from +0x30cc.
- +0x30d4 (a word store of a2 to sp+616) is followed by straight-line code to the call of
  `esp_mesh_send_rmv_announcement` (+0x30e0). Its a2 = sp+616 summary reads only.
- Then +0x30e8 is a branch to `.L3339` when a0 is zero. The fall-through runs +0x30ea..+0x313c without a branch: calls to
  `mesh_mutex_lock`, `memset(.LANCHOR60 + 64·k + 40, 0, 24)` and `mesh_mutex_unlock`.
- That code falls into `.L3339` (+0x3140): the constant 48 is loaded into a5, +0x3144 stores that word to
  sp+616, and +0x3148 jumps to `.L3084`.
- No label lies between +0x30d4 and +0x3140. `.L3339`'s only relocations are +0x30e8 and the fall-through.
  So every path from +0x30d4 passes +0x3144 before `.L3084` and the push.
- A callee that never returns, by hang or fault, reaches no push. This is not used as an infeasibility
  basis: the claim is about the pushed value, and a hang pushes nothing.
- Mechanically: the census shows the +0x30d4 STORE, and PUSH has no 0 and no X. Mutation M2 shows that
  without +0x3144 the value reaches the push.

## 4. Receive side (item 3): review 76, re-cited, plus the dispatch into mesh_nwk_io_process

- Review 76 §3 item 3 covers the receive:
  - every iteration resets [432, 616) and the id before the receive;
  - a failed or aborted receive (12-18 ruling) branches to `.L3082`, which only pushes a non-48
    follow-up;
  - entry 38 (`.rodata`+0x98) is the only way into `.L3091`;
  - nothing stores to [432, 616) before `mesh_nwk_io_process(sp+436)`.
- Inside `mesh_nwk_io_process` (+0x66..+0x80), the subtype load, the 0x6e bound and the jump through
  `.rodata.mesh_nwk_io_process` contain no store. Entry 3 (`.L174`, +0x126) and entry 9 (`.L168`,
  +0x18e) load the record's fields directly.

## 5. Review 22's assumptions, restated as named windows (item 3)

- **W-OOB (retail or app out-of-bounds store).** This is the case where a store through an address *not*
  derived from `mesh_nwk_task_main`'s frame lands in that frame, or in nwk queue storage, or in a sender's
  record between its build and the queue send. Examples are a heap overflow or a wild app pointer. It is
  undefined behaviour, and executions are outside the domain from that store on (2026-12-18 ruling:
  "executions that pass through undefined behaviour in retail ... are outside the domain, as memory
  corruption already is").
  - Every frame-derived store is in the census (§2), so this window covers only stores the census cannot
    see by construction.
  - Not a lead. If such a store were peer-reachable it would be one, and this proof does not claim to
    know of any.
- **W-OUTPARAM-ALIAS.** An application passes a public API an output pointer into the nwk task's stack:
  `esp_mesh_get_subnet_nodes_list`'s `nodes`, `get_subnet_nodes_num`'s `num`, `ps_get_duties`'s
  pointers. These run on the nwk task through the io route and write through that pointer. That pointer
  does not point to the "valid objects" the @param text promises the caller provides. The 2026-12-22
  @param ruling (COORDINATOR-NOTES, "(review 76) A pointer argument whose @param says it points to the
  stated objects … must point to that many valid objects: passing a pointer that doesn't … violates the
  documented contract and is out of domain. Covers review 22's 'arguments valid for their contract'
  assumption.") puts such calls out of domain. Review 22's "a user buffer ... must not alias the network
  task's stack" is this window. Review 76's follow-up confirms the ruling covers it.
- **W-LOG-HOOK-WRITE.** An application `vprintf` hook (`esp_log_set_vprintf`) that writes through the
  pointer arguments it is given to format violates the vprintf contract and is out of domain.
  - A hook that *calls Wi-Fi or mesh APIs inline* stays in domain. Such calls run below
    `mesh_nwk_task_main`'s frame and can produce id 39 only through `mesh_set_io_process` (§1).
- **W-APP-RACE** (review 70) and the **2026-12-20 request-block ruling** (narrowed by review 75), as used
  in R1 and R2.

The census also checks the app-callback points the brief asks about:

- log calls (`_log_write`/`_log_writev`: quiet, no `%n`);
- event posts (`esp_mesh_send_event_internal` → `esp_event_post` copies the data, ext-table contract
  entry);
- no indirect call in the closure receives a frame address (no `indirect-call` escape).

## 6. Verdict

Review 76's follow-up approved: P-39 holds in domain, with §5's windows named. The census closes item 1 mechanically except for one hand
row (R3, non-negative offsets) and the two ioctl hand-offs (R1, R2), each argued per function.

Had R1, R2, R3 or the W-OUTPARAM-ALIAS window failed, the five entries in the table above would have been
held together, including withdrawing the review-22 entries `mesh_nwk_io_process` 0x6e and
`mesh_set_router` 0xa.

## Reproduce

    source ~/esp/esp-idf/export.sh
    bash evidence/c3-snowball-08/libmesh-p39/run.sh /tmp/p39   # listings, census.txt, pct_n, controls, mutations

Committed outputs of that run: `census.txt` (the census itself, about 35 s; `run.sh` runs it twice under
different `PYTHONHASHSEED` values and requires identical bytes), `run-log.txt` (pct_n, controls,
mutations; the whole script about 4 minutes) and `rows-r3.txt` (`python3 rows_r3.py OUTDIR/lst`). The
listings stay in OUTDIR.
