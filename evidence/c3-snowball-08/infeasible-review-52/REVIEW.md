<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasible review 52: libnet80211 strength-ht (branch claude/n80-s-ht, 85c00d27)

Reviewer: independent Claude reviewer (review 52), 2026-12-20. Read-only on the repo (worktree
`git status` clean after the run; `__pycache__` is gitignored).
Archive: libnet80211.a sha256 `ce1d11b7...1290` (verified; IDF `git describe` = v6.1.1; all 17
pinned archives pass `sha256sum -c` against `tools/c3-radio-archives.sha256`). Toolchain
esp-15.2.0_20251204. ROM ELFs esp-rom-elfs 20260528 (C3 rev0/rev3/rev101).

## Verdicts

| Site | Verdict |
|---|---|
| ieee80211_setup_basic_htrates 0x0 | **APPROVE** |
| ieee80211_add_htcap 0x0 | **APPROVE** |
| ieee80211_add_htinfo 0x0 | **APPROVE-WITH-CHANGES** (text only: C1) |
| ieee80211_add_htinfo_vendor 0x0 | **APPROVE** |
| ieee80211_ht_deattach 0x4 | **APPROVE-WITH-CHANGES** (text only: C2) |
| ieee80211_ht_node_init 0x8 | **APPROVE-WITH-CHANGES** (text only: C2) |
| ieee80211_setup_htrates 0xe | **APPROVE-WITH-CHANGES** (text only: C2) |
| ieee80211_ht_attach 0x4c | **APPROVE-WITH-CHANGES** (text only: C2) |
| ieee80211_add_htcap_body 0xa | **APPROVE-WITH-CHANGES** (text only: C2) |
| ieee80211_add_htinfo_body 0xa | **APPROVE-WITH-CHANGES** (text only: C2) |
| ht_send_action_ba_addba 0xc | **APPROVE** |
| ht_send_action_ba_delba 0xc | **APPROVE** |

No verdict depends on memory contents, concurrency, scheduling, faults-first reasoning or a
retail-UB exclusion. Every NN fact is a register fact from a zero test (or a stack address / `mv`)
on all CFG paths, carried across calls only in s0-s11 (psABI). The send-action proof's guard is
inside the dispatcher, on a register, with no call between test and `jr`.

## What I re-derived independently

1. **Relocation census** (`tools/census52.py`, own code): every relocation in every section of
   every member of the 17 pinned archives that names any of the 12 bodies, the two chained
   functions (`ieee80211_beacon_construct`, `ieee80211_add_htcap_vendor`) or the two send
   handlers, **or resolves through any local/section symbol into their `.text.*` section at any
   offset**. Result: 35 named relocations, identical to `guardnn/results.txt` (30 `R_RISCV_CALL`
   for the claimed bodies + chain; 5 HI20/LO12 for the send handlers, all in
   `ieee80211_ht_attach` 0x1e4/0x1e8/0x1f8/0x21c/0x220). The other 142 hits are
   `BRANCH`/`RVC_BRANCH`/`RVC_JUMP` from inside each body's own section; none targets offset 0
   and none comes from another section. The 2 non-pinned C3-family archives (S3 libbtdm) have no
   hits. Each symbol has exactly one definition across the archives; only
   `ieee80211_beacon_construct` is weak.
2. **Mid-body entries into callers**: every relocation into the callers' sections from another
   section is an `R_RISCV_CALL` to offset 0, so the callers' CFGs from entry are complete.
3. **ROM**: none of the names is in `components/esp_rom/esp32c3/ld/*.ld` (only
   `net80211_funcs = 0x3fcdf86c`); none is a symbol in the rev0/rev3/rev101 ROM ELFs. (C2's ROM
   binds `ieee80211_ht_node_init`; irrelevant to C3.) With no address-taking relocation, no RAM
   table (net80211_funcs, g_osi_funcs, ...) can hold any of the bodies or the two chained callers.
4. **IDF sources**: `grep -rnwI` over components/examples/tools (excluding `.a`) for all 16 names
   plus `ieee80211_send_action{,_register}`: one hit, the `wifi_init.c:663` stub of
   `ieee80211_beacon_construct` under `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (it calls nothing;
   the same block also stubs `ieee80211_assoc_resp_construct` and `ieee80211_alloc_proberesp`,
   which likewise only removes callers).
5. **Retail link cross-check** (`local/cumulative-check/retail/c3_diagnostic.elf`): all 14 bodies
   bind to flash; no 32-bit word in `.dram0.data`, `.flash.rodata`, `.flash.appdesc` or
   `.flash.tdata` equals any of their addresses; the instruction before each body in the link is an
   unconditional `j`/`ret` (no fall-in).
6. **Dominance / register liveness**: my own must-NN analysis (`tools/nn52.py`; own parser and CFG,
   not rd.py; checks each body is whole, last insn end == section size; aborts on non-tail `jr`;
   **no** plus-constant rule and **no** LO12 defined-object rule) gives NN at all 30 call/tail
   sites, with `--entry a3` only for beacon_construct (0x1da/0x1e6) and `a1` only for
   add_htcap_vendor (0x30). Without those entry facts both chained sites are NOT-NN, which is the
   expected negative. Agreement with guardnn on every site, plus agreement with `GUARDNN_NO_PLUS=1`,
   shows neither tool rule beyond plain zero tests is load-bearing.
7. **Entry-site claims**: whole-function listings of all 12 bodies. Before each site there are only
   `addi sp` and `sw` (ht_attach: `mv s0,a0` at 0x24, and s0 is not written at 0x26..0x4a; the only
   branches into 0..0x4c are forward, from 0x36 and 0x3e to 0x4c). No body has a branch back to
   an address at or before its site.
8. **Chains**: beacon_alloc 0x1b4 `mv a3,s2`, where s2 = beacon_alloc's a0 copied at 0x28 on the
   non-zero arm of `beqz a0` at 0x22. beacon_construct copies a3 to s7 at 0x2c and passes
   `mv a1,s7` at 0x1d2 and 0x1e0. add_htcap_vendor never writes a1 before its tail jump at 0x2c.
9. **Dispatch** (ieee80211_action.o): I re-read send_action, send_action_register and
   send_action_unregister whole, plus the symbol, section and relocation tables.
   - Anchor map: LANCHOR0=.data.ba_send_action (12), LANCHOR1=ht (4), LANCHOR2=vendor (4),
     LANCHOR3=sa_query (8), LANCHOR4=public (136).
   - Relocations naming them occur only in register (stores 0x32, 0x4c, 0x58, bounds 2/1/33 or
     `a1==0`) and send_action (loads 0x36, 0x50, 0x5a). unregister only calls register with
     `send_inval`. Data initialisers are `send_inval` only. No relocation names the
     `.data.*_send_action` section symbols. All are local, so no other member can name them.
   - Paths to `jr a5` at 0x62: from 0x60 (fall-through after `beqz a0` at 0x5e, then `beqz a5`)
     and from `j` at 0x20 (after `beqz a0` at 0x16). 0x5e is reached only from 0x3a, 0x52 and
     0x5a. The only write of a0 in the body is `li a0,1` at 0x8e (exit). `nn52` with `jr` treated
     as exit gives a0 NN at 0x62.
   - send_action has no frame, so the `jr` passes the caller's a0..a7 and sp unchanged.
   - ht_attach 0x1e4..0x22c: the handler address exists only in a2 for the three register calls
     (BA, indices 1/0/2, in bounds). s0 holds only the HI20 part, the path is straight-line to the
     0x230 restore and the tail jump, and both register functions are frameless leaves.

## Checks of guardnn itself

- `results.sh` regenerated byte-identical to `results.txt`; `controls/run.sh` 10/10.
- My extra controls (`ctl52/ctl52.S`, run through both tools):
  - assert self-loop guard: NN.
  - s0 guarded then `li s0,0`: NOT-NN.
  - loop with redefinition at the bottom: NOT-NN.
  - tail `jr t1`: NN.
  - `beq a0,zero`: NN.
  - call through a0: NOT-NN.
  - stack address: NN.
  - branch to next instruction: NOT-NN.
  - s1 across a call: NN.
  - t2 across a call: NOT-NN.

  Both tools agree on all of these.
- **Mutation on retail**: in a copy of `ieee80211_sta.o`, I replaced `sta_recv_assoc` 0x22
  `beqz a0` with `c.nop`. Both guardnn and nn52 flip 0x330/0x34e/0x35a (ht_node_init,
  setup_htrates, setup_basic_htrates) to NOT-NN. Neither tool lets the `lw s2,0(a0)` at 0x24
  stand in for a guard (no faults-first).
- Tool caveat (non-blocking, no verdict uses it): guardnn's LO12 "defined-object" rule reports
  NN for `lui/addi %lo(wsym)` of a **weak undefined** symbol (control `r_weak`), whose address
  is 0. The docstring puts this on the caller ("states the symbol is defined"). Suggest refusing
  weak undefined symbols in the tool.

## Required text changes

- **C1** (PROOF-ht-guarded-args step 3): "`ieee80211_add_htinfo` (0x1de)" — 0x1de is
  `sw a0,32(s1)`. The argument move `mv a1,s7` is at 0x1e0, and the call relocation is at 0x1e2.
  0x1d2 for add_htcap is correct.
- **C2** (PROOF-ht-guarded-args step 1 and "Known limits"): `callers.py` only matches the body
  name, its section symbol and offset-0 aliases. It would not flag an outside reference to a
  mid-body `.L` label at or before a non-zero site, which would be an entry with an untested
  register. Add one sentence: an all-offset census of relocations into each `.text.<body>` from
  other sections finds none. Review 52's `census52.py` gives that result. Alternatively, extend
  `callers.py` to report them. The fact holds, so this is text only.
- Optional: note in step 1 that the SoftAP-off stubs also replace `ieee80211_assoc_resp_construct`
  and `ieee80211_alloc_proberesp`, which only removes callers.

PROOF-ht-send-action-dispatch needs no changes. Every instruction reference I checked is correct.
Scope stayed at the entry NULL test: I did not analyse frame parsing or receive paths.

## Reproduction (this directory)

    source ~/scratch/infeasible-review-51/env.sh
    python3 -I tools/census52.py <targets,...> $(cat ars.txt) > census.tsv
    python3 -I tools/nn52.py m/<member>.o <caller> <jalr-hex> <reg> [entryregs]
    # dispatch: tools/nn52_jrexit.py m/ieee80211_action.o ieee80211_send_action 62 a0
    # controls: ctl52/ctl52.S ; mutation: mut/ieee80211_sta.o
