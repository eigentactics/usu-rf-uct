<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 08: 11 one-way branch sites in ESP32-C3 libmesh.a

Reviewer: independent reviewer (Claude). Date: 2026-12-18.
Archive: `~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libmesh.a`, sha256
`5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70` (re-hashed). ESP-IDF at
`051e4c4e` (v6.1.1).

## Verdict

**I approve all 11 sites and reject none.** I reached these verdicts before I opened `proofs/`
(`reviewer/verdicts-before-proofs.tsv`), and the author's material didn't change any of them.

| body | site | test | basis | verdict |
|---|---|---|---|---|
| _mesh_check_window_open_expire | 0x0 | beqz a1 | rule chain | APPROVE |
| _mesh_find_root_competitor | 0x102 | bnez a4 | rule chain | APPROVE |
| esp_mesh_ap_list_find_invalid | 0x12 | beqz a1 | rule chain | APPROVE |
| mesh_nwk_check_no_parent_found | 0x86 | beqz s1 | rule chain | APPROVE |
| mesh_nwk_process_nvs_settings | 0x14 | bnez a0 | rule chain | APPROVE |
| mesh_nwk_process_nvs_settings | 0x1a | beqz a1 | rule chain | APPROVE |
| mesh_select_parent_try_rssi | 0x16 | bnez a0 | rule chain | APPROVE |
| mesh_select_parent_try_rssi | 0x40 | beqz a1 | rule chain | APPROVE |
| mesh_select_set_ignore | 0xc | bnez a0 | rule chain | APPROVE |
| mesh_set_id | 0x8 | bnez a0 | hand proof | APPROVE |
| esp_mesh_set_non_mesh_connections | 0xa | bltz a0 | hand proof | APPROVE |

## Method (before the proofs)

- I extracted all 19 ESP32-C3 `.a` under `~/esp/esp-idf/components` into `reviewer/libs/` (one
  directory per archive; no duplicate member names). This set includes both
  `bt/esp_ble_mesh/lib/lib/esp32c3/libble_mesh.a` variants and the btdm family directories. I
  built a symbol and relocation index with `readelf -sW/-rW` (`reviewer/tools/index.py` ->
  `reviewer/index.json`).
- `reviewer/tools/argnn.py` is my own checker; I didn't reuse the author's tool. It disassembles
  each body with `objdump -dr --disassemble=NAME` only. It resolves every branch, jump and tail
  call from its relocation (the `.L` label value in the function's own section). It resolves
  `jr` jump tables from the `R_RISCV_32` relocations in `.rela.rodata*`, and falls back to every
  instruction if it finds no table. It then runs a forward union analysis with these atoms:
  - entry `a<k>` + c;
  - stack + c;
  - `HI(sym,add)`, and `ADDR(sym,add)` + c, the latter only when the `LO12_I` relocation's base
    register holds exactly `HI` of the same symbol and addend;
  - a constant;
  - TOP, for anything else.

  A call or `jalr` clobbers the caller-saved registers. A `j`/`jal` whose relocation names an
  external symbol is a call site (a tail call when it is `j`). The checker caps the width of a
  register's value set.
- **Callers and address-taken checks.** I scanned every relocation in all 19 archives for the
  function's name, every other symbol at the same section and value (aliases and `.L` labels),
  and the `.text.<name>` section symbol. A CALL/CALL_PLT/JAL/RVC_JUMP from outside the body
  counts as a call site. Anything else counts as address-taken: data words, HI20/LO12, or an
  interior section-symbol reference from outside the body.
- **Values I accept.**
  - Stack, plus any constant.
  - `ADDR` of a defined data symbol, with 0 <= addend + c < 2048. The symbol is either local and
    defined outside `.text`, or a global or weak definition of type OBJECT. A weak-undefined
    reference fails.
  - Entry `a<j>` + c, with 0 <= c < 2048, when that caller's `a<j>` is proven by the same rule.
    Recursion uses a least-fixpoint stack, so a cycle fails.
- I also searched all ESP-IDF `.c/.h/.ld/.lf/.S/.cmake` sources for every function in every chain
  and found no hits. The only one in a public header is `esp_mesh_set_id`, which the
  path-sensitive hand proof covers. The rest are not public API, so application calls are not a
  path.
- **Cross-check and hand checks.** I compared every chain link against review 07's slicer
  (`reviewer/tools/xcheck07.py` and `xcheck07b.py`, which drive
  `~/scratch/infeasible-review-07/reviewer/tools/slice.py`, read-only). It checked 36 links. All
  32 rule-chain links agree, and so does `esp_mesh_set_id -> mesh_set_id` (E:0) and
  `mesh_nwk_task_main -> mesh_nwk_io_process` (stack). The 07 slicer doesn't model `+c` or
  `lbu`, so it shows TOP at the 2 remaining hand-proof links (`addi a0,s0,4` and the `lbu`), as
  expected. I re-derived these three chains by hand from the disassembly, listing every
  definition of each register and every branch into each block:
  - mesh_select_parent_try_rssi 0x40 (4 levels);
  - mesh_nwk_check_no_parent_found 0x86;
  - esp_mesh_ap_list_find_invalid 0x12 (6 callers, 10 links).

  The tool's output matched in every case.

## Chains (call addresses are the `auipc`; the author quotes the `jalr`, 4 bytes later)

- **_mesh_check_window_open_expire 0x0.** The site register is entry a1.
  - Callers: `_mesh_timer_process_fixed+0x4e` and `_mesh_timer_process_gone+0x48`, each passing
    its own entry a0.
  - Each of those has one caller, `esp_mesh_get_vnd_roots_len` (at +0x28e and +0x298), which
    passes sp+32.
- **_mesh_find_root_competitor 0x102.** The site register is entry a4, on the path
  0x36 (a1!=0) -> 0xc6 -> 0xc8 (a2!=0) -> 0x100, with no write to a4.
  - Callers: `mesh_find_root_competitor+0x144` and `+0x1c6`, both passing its entry a4.
  - Its callers: `mesh_vote_root_candidate+0x142` and `+0x45a` (sp+210), and
    `esp_mesh_parent_select+0x7d0` (sp+250).
- **esp_mesh_ap_list_find_invalid 0x12.** The site register is entry a1. It has 6 callers:
  - `esp_mesh_ap_list_update_invalid+0x38`, passing its entry a1, which comes from
    `mesh_find_root_competitor+0xb0` and `+0xc0` (&.LANCHOR53);
  - `mesh_add_invalid_rc+0x98`, passing its entry a0 (s1, set at 0x6c), which comes from
    `_mesh_find_root_competitor+0x224` and `mesh_is_last_rc_existing+0x8e` (&.LANCHOR53);
  - `_mesh_find_root_competitor+0x422` (&.LANCHOR53);
  - `mesh_check_last_rcandidate+0x182`, passing its entry a4 (s3, set at 0x2c in the entry
    block), which comes from `mesh_find_root_competitor+0xda` (a4 = s4 HI + LO12 .LANCHOR53);
  - `mesh_vote_root_candidate+0x384` (&.LANCHOR53);
  - `esp_mesh_parent_select+0x696` (&.LANCHOR53).
- **mesh_nwk_check_no_parent_found 0x86.** The site register s1 holds entry a2: `mv s1,a2` at
  0x2e dominates 0x86, since .L610 is reached only from 0x30, 0x3c, 0x42 and the fall-through
  from 0x84.
  - Callers: `mesh_nwk_process_look_for_network+0xc8`, passing its entry a2 (s0, set at 0x16 and
    next written at 0xd4, after the call), and `mesh_nwk_task_main+0xdda` (sp+304).
  - `look_for_network`'s only caller is `mesh_nwk_task_main+0xcae` (sp+304).
- **mesh_nwk_process_nvs_settings 0x14 and 0x1a.** The site registers are entry a0 and a1.
  - The only caller is `esp_mesh_parent_select+0x150`, passing its entry a0 (s1) and a1 (s0),
    set at 0xc6 and 0xc8.
  - `esp_mesh_parent_select`'s only caller is `mesh_nwk_task_main+0xd10`, passing sp+216 and
    sp+192. `esp_mesh_parent_select` also tests a0!=0 at 0x38 itself.
- **mesh_select_parent_try_rssi 0x16 and 0x40.** The site registers are entry a0 and a1.
  - The only caller is `mesh_select_parent+0x108`, passing its entry a0 (s0) and a2 (s2, set at
    0x42). No back edge from the later s2 writes reaches 0xfe..0x108.
  - `mesh_select_parent`'s only caller is `esp_mesh_parent_select+0x24c`. It passes a0 =
    &.LANCHOR35 and a2 = its entry a0 (s1 is written only at 0x58, on the a0==0 exit path, at
    0x94 in the epilogue, and at 0xc6).
  - `esp_mesh_parent_select`'s caller passes sp+216, as above.
- **mesh_select_set_ignore 0xc.** The only caller is `mesh_select_parent+0x76`, passing its entry
  a0, which comes from `esp_mesh_parent_select+0x24c` (&.LANCHOR35).
- **None of the bodies or intermediate functions is address-taken.** That covers all 9 bodies
  and these intermediates:
  - _mesh_timer_process_fixed/gone;
  - mesh_find_root_competitor;
  - esp_mesh_ap_list_update_invalid;
  - mesh_add_invalid_rc;
  - mesh_check_last_rcandidate;
  - mesh_nwk_process_look_for_network;
  - esp_mesh_parent_select;
  - mesh_select_parent;
  - mesh_nwk_io_process.

  libmesh has no duplicate FUNC names and no text address with two names.

**Interpretation note on rule (b).** `.LANCHOR53` and `.LANCHOR35` are LOCAL NOTYPE labels at
offset 0 of `.bss.s_vote_invalid_list` and `.bss.s_parent_map_list` in mesh_parent.o. The symbol
table has no OBJECT symbol for those statics. The HI20 and LO12 relocations name the same label
with the same addend (0). I count these labels as "a DEFINED object symbol" because each is a
defined allocated data address and cannot be NULL. If the coordinator reads rule (b) as requiring
an `st_type == OBJECT` symbol, esp_mesh_ap_list_find_invalid 0x12,
mesh_select_parent_try_rssi 0x16 and mesh_select_set_ignore 0xc would need that ruling. The other
6 chains use only stack addresses.

## Hand proofs

- **mesh_set_id 0x8 (`bnez a0`; the NULL arm is the fall-through).** The site register is entry
  a0, and the function is not address-taken. It has **two** direct callers.
  - `esp_mesh_set_id+0x102`. a0 comes from `mv a0,s0` at 0x100, and s0 = a0 from `mv s0,a0` at
    0x62. The next instruction, 0x64, is `bnez a0,.L649`. Branch relocations show:
    - .L649 is entered only from 0x64. 0xb6 is `j .L663`, so nothing falls through into 0xb8.
    - .L650 is entered only from 0xd8, .L651 only from 0xfe, and .L652 only from 0x122.
    - There is no jump table.
    - s0 is written only at 0x28 and 0x7c, on paths that exit through .L646 or .L663.

    So every path to the call has taken the a0!=0 arm on the value now in s0. The function is
    public API, but its own guard decides the arm, so it doesn't matter what the application
    passes.
  - `mesh_nwk_io_process+0x10e` (mesh_io.o). a0 = s0+4 (`addi a0,s0,4` at 0x10a).
    - s0's only reaching definition is `mv s0,a0` at 0x6a. 0x154 `lw s0,4(s0)` doesn't reach
      0x10a. I checked the jump table in `.rela.rodata.mesh_nwk_io_process`, which has 13
      targets.
    - `mesh_nwk_io_process` is not address-taken. Its only caller, `mesh_nwk_task_main+0x3392`,
      passes sp+436.
    - So this is a rule chain with c = 4. I re-derived it myself rather than relying on the
      author's citation of review 07.
- **esp_mesh_set_non_mesh_connections 0xa (`bltz a0`; the negative arm is taken).**
  - The site register is entry a0; only `mv a5,a0` comes before it.
  - The function is not address-taken, is not in any public header, and has no ESP-IDF source
    reference.
  - Its only caller is `esp_mesh_set_config+0x27e`, where a0 = `lbu a0,177(s2)` at 0x27a. That
    is straight-line code into the `auipc`, with no label in between and no extension or
    arithmetic.
  - So a0 is in 0..255 at entry, and the `bltz` cannot be taken. A concurrent write to the byte
    can't change this, because `lbu` always zero-extends.

**Domain.** Every value in these chains is a register value fixed at the time of the call: a
stack address, a link-time data address, or an `lbu` result. Concurrency, deinit races and
allocation failure can't make any of them NULL or negative. No link depends on the OS adapter.

## Negative controls (mine)

These are on real libmesh code (`reviewer/controls/`):

| control | example | result |
|---|---|---|
| caller passes 0 | `mesh_nwk_process_reselect` a2 | REJECT: `look_for_network+0x18a` and `allow_switch+0xb6` pass `C 0` |
| loaded pointer | `esp_mesh_ap_list_update_invalid` a2 | REJECT: `mesh_find_root_competitor+0xb0`/`+0xc0` pass `lw` results |
| address-taken | `mesh_nwk_task_main` a0 | REJECT: HI20/LO12 in `esp_mesh_nwk_task_init` |
| site register not a parameter | `mesh_select_parent_try_rssi` 0x36 (`beqz s0`, s0 = `lw 0(a0)`) | REJECT |

These are on synthetic objects (`reviewer/controls/synth/`). My checker matches the expected
result on all 16 of the author's controls (the `ctl.o` was rebuilt from `ctl.S` and is
byte-identical), plus 3 new ones of mine. Each line below is a control and my checker's result.

- t_pos, t_chain, t_pos_j: APPROVE.
- load, taken, redef, chain, d3, zero, weak, clobber, mixed, alias, relmv, addend, secsym: REJECT.
- x_dup, x_undef, x_sec (mine): REJECT.

## Tool check: argaddr_verify.py v2

I ran it from `reviewer/tool-check/`: I rebuilt `ctl.o` from `ctl.S` (identical to the shipped
file) and used the empty census. **All 16 controls land as the README claims.** All 5 claimed
fixes are real:

1. **Weak undefined:** `t_neg_weak` gives C5.
2. **Aliases and section symbol:** `t_neg_alias` and `t_neg_secsym` give C2.
3. **HI20/LO12 symbol and addend:** `t_neg_addend` gives C4. `ctl.S` really does pair
   `%hi(gsym+8)` with `%lo(gsym)`.
4. **Caller census:** it ships in `meta`. Callers come from relocations: an empty census still
   finds them (t_pos is a CANDIDATE).
5. **Rejections name their check:** every one does.

**Gaps.** My 3 extra controls (`reviewer/tool-check/x1.S`, `x2.S`) are all wrongly accepted as
CANDIDATE by v2:

- **x_dup.** Two members each define a *local* `cdup` that calls the target; one passes the stack
  and the other passes 0. v2 keys callers and members by name only, so it analyses only the last
  member listed. It is CANDIDATE or REJECT depending on member order.
- **x_undef.** `&nowhere_sym` is a strong undefined symbol with no definition anywhere. v2 checks
  only weak-undefined, not "defined object".
- **x_sec.** The target is also called, with 0, through a `.L` label at its entry from another
  section. v2 excludes `.L` names from aliases and doesn't map `CALL` against `.text.<name>` to
  the function, so that call is invisible.

Minor points:

- In rd.py, an indirect `jr` in a function with no jump-table relocations gets no successors
  (treated as an exit).
- The archive list has 15 entries and omits the two esp32c3 `libble_mesh.a`.
- `proofs-sites-argaddr.json` doesn't ship the evidence for intermediate parameters, and
  `caller_map` covers only site bodies (for example, `mesh_select_parent` and
  `esp_mesh_parent_select` are absent).

**None of these gaps affects this batch.** I checked:

- libmesh has no duplicate FUNC names;
- across all 19 archives, no CALL/JAL/RVC_JUMP/BRANCH relocation names a `.L` label or a `.text.*`
  section symbol in another section;
- the only data symbols in these chains are locally defined `.LANCHOR`s;
- no libble_mesh relocation references any of these functions.

Fixing these before wider use would be good.

**Method hazard I found along the way.** `objdump --disassemble=NAME` prints *nothing* when
objdump labels the address with an alias. The author's `t_neg_alias` shows this: it prints only
as `a_alias`. My checker failed closed with an assertion. I then made it retry with the alias
names. No libmesh text address has two names, so this doesn't affect the batch, but a
NAME-only workflow should know about it.

## Comparison with the author

- **All 9 rule chains match mine at every first link:** the same callers, the same parameters,
  and &.LANCHOR53 / &stack+304. The intermediate links match my re-derivation.
- **Hand proofs:** they agree with mine, including the second caller of mesh_set_id, which the
  brief didn't mention.
- **Disagreements:** none on any verdict. These are the only differences:
  - The author quotes call addresses at the `jalr` (+4).
  - The README glosses .LANCHOR53 as "s_vote_invalid_list". That is right by section name, but
    the symbol table has no OBJECT symbol (see the interpretation note).
  - `PROOFS-hand.md` is still headed "draft ... not yet sent".
  - The brief calls the last body "set_non_mesh_connections"; its real name is
    `esp_mesh_set_non_mesh_connections`.

## Files

- `reviewer/verdicts-before-proofs.tsv`: verdicts written before I read `proofs/`.
- `reviewer/out/*.txt`: chain logs per site, plus the `param` logs for the two hand-proof
  bodies.
- `reviewer/controls/`: real-code and synthetic negative controls.
- `reviewer/tool-check/`: the v2 control rerun (`out.json`) and my extra controls (`xout.json`).
- `reviewer/tools/`: `index.py`, `argnn.py`, `xcheck07.py`, `xcheck07b.py`.
- `approved-sites.txt` and `rejected-sites.txt` (empty).
