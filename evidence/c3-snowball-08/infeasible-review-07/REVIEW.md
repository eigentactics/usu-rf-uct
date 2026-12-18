<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 07: libmesh pointer-parameter NULL tests (58 sites, 44 bodies)

Archive: `esp_wifi/lib/esp32c3/libmesh.a`, sha256 `5158635a…1712c70` (checked).
Reviewer files: `reviewer/` (tools, extracted archives, relocation and symbol indexes, controls).

## Result

| | sites |
|---|---|
| Approved | **51** (`approved-sites.txt`) |
| Rejected | **7** (`rejected-sites.txt`) |

The blind verdicts were written to `reviewer/verdicts-before-proofs.tsv` before I opened `proofs/`
(sha256 in `reviewer/verdicts-before-proofs.sha256`, timestamp 2026-12-18T04:16). Reading the proofs
changed no verdict.

All 7 rejections come from one rule difference, not from a factual error by the author:

- **Param + constant (5 sites).** The caller passes `addi rX, <proven param>, c`, with c in {4, 10, 14}.
  The review rule accepts only `addi R,sp,c`, `mv R,sp`, a same-symbol HI20/LO12 pair, or the caller's
  unchanged parameter. The author's README widens this to "any of the above plus 0 <= c < 2048".
  - esp_mesh_monitor_nonassociated_children 0xe (refresh_routing_table a0+14)
  - esp_mesh_send_rtable_ack 0x14 (nwk_redundant_route a0+10)
  - mesh_nwk_remove_conflict_roots 0x14, mesh_send_roots_fixed 0x8, mesh_send_roots_stop 0x8
    (check_conflict_roots a1+4)
- **Chain through a parameter with no approved site (1 site).** esp_mesh_ap_enqueue 0x10: the caller
  mesh_add_invalid_rc forwards its own a0. mesh_add_invalid_rc is not one of the 58 sites. The author
  proves `(mesh_add_invalid_rc, a0)` non-NULL as an intermediate fixpoint fact, which the review rule
  does not allow.
- **Cascade (1 site).** esp_mesh_ap_list_find 0xc gets its argument from esp_mesh_ap_enqueue's a0.

I checked each underlying fact independently. Under the author's wider rule, all 7 would hold:
- The base register is solely the entry value of an approved parameter:
  - check_conflict_roots s1@0xda = E(a1);
  - refresh_routing_table a0@0xee = E(a0);
  - nwk_redundant_route a0@0x76 = E(a0).
- Every path's definition of the passed register is that single `addi`.
- mesh_add_invalid_rc is never address-taken (2 R_RISCV_CALL only, no source or ROM hit). Both of its
  callers pass `&.LANCHOR53` (`.bss.s_vote_invalid_list`).

Whether to adopt "+c" and intermediate-parameter chains is a policy decision for the coordinator.
These 7 should not count as strong until a second reviewer agrees under that rule.

## Method (independent, written before reading proofs/)

1. **Extraction.** I extracted all 17 C3 `.a` archives under `components/` into `reviewer/ext/`
   (`reviewer/c3-archives.txt`, `.sha256`). Duplicate member names went into separate `N/` dirs
   (`ar xN`). I excluded `lib_esp32c3_family/esp32s3`.
   - `reviewer/relocs.tsv`: 251,953 relocations, every section of every member.
   - `reviewer/syms.tsv`: all defined symbols.
2. **(b) Address-taken.** For each of the 44 bodies I searched every relocation by symbol name and by
   `.text.<name>` section symbol.
   - Result: only R_RISCV_CALL references exist, with no JAL, RVC_JUMP, HI20/LO12, R_RISCV_32 or
     section-symbol references.
   - Each body is GLOBAL FUNC, defined exactly once, alone at offset 0 of its own section.
   - Aliases: the only other symbols in the body sections are `.L` labels. These are referenced only
     by in-function branches and by the function's own jump table at interior offsets
     (mesh_parse_option, mesh_nwk_io_process). `review.py` now enforces this check as well.
   - ESP-IDF tree grep (all files, `-w`): 0 hits. Positive control: `esp_mesh_set_config` hits
     `esp_mesh.h`.
   - C3 ROM ELFs (rev0/3/101) and `esp_rom/esp32c3/ld`: 0 hits.
3. **(a) Site slice.** `reviewer/tools/slice.py` runs a forward abstract interpretation over the CFG.
   - Branch targets come from relocations (`.L` label value + addend).
   - `jr` through a register gets the function's jump-table targets from `.rela.rodata.*`, or all
     instructions if there are none.
   - Calls clobber ra/t*/a*.
   - Only an unrelocated `mv` (or `addi rd,rs,0`) copies a value. A relocated `addi …,%lo(sym)` shown
     as `mv` is not a copy.
   - Every site's tested register is a single entry-parameter atom. This covers s0/s1 copies:
     - lookup_route 0xe0 (s0 = a2);
     - root_process_disconnect 0x20 (s0 = a2, across memset);
     - parent_check_root_conflict 0x38 (s0 = a0, across two calls);
     - root_process_connect 0x36/0x38 (s0 = a0, s1 = a1).
4. **(c) Call arguments.** `reviewer/tools/review.py` uses a set-valued domain, so every path's
   definition must be acceptable.
   - It recognises `addi R,sp,c` / `mv R,sp`, and lui HI20 S+a followed by addi/mv LO12_I of the same
     S+a. The symbol must be defined, not weak, in .bss/.data/.rodata.
   - It accepts E(k) of the caller only when that caller has an approved site on parameter k, applied
     as a least fixpoint.
   - All ADDR symbols used are defined in libmesh: `.LANCHOR*` in .bss, `.LC*` in .rodata,
     `g_mesh_ie`/`g_mesh_ext_cfg` in mesh.o .bss.
5. **Hand checks** (objdump `--disassemble=NAME`). I read these by hand:
   - mesh_send_roots_gone/stop/fixed, mesh_nwk_check_conflict_roots, mesh_nwk_remove_conflict_roots;
   - esp_mesh_send_rtable_ack's caller nwk_redundant_route, and refresh_routing_table@0xee/0x38e;
   - ap_enqueue, ap_list_find and mesh_add_invalid_rc;
   - mesh_is_new_found_conflict_root (to add_conflict_root: a1 = s0 = entry a1, unrelocated `mv`);
   - mesh_nwk_task_main around 0x2c32/0x2c7a (all `addi aK,sp,c`), lookup_route,
     root_process_connect/disconnect, and parent_check_root_conflict.

   Two chains pass under the strict rule: send_roots_gone (via check_conflict_roots a1 E(1), site
   0x12) and remove_conflict_roots 0x88 (via check_conflict_roots a2, site 0x7e).

## Controls

Synthetic controls are in `reviewer/controls/src/ctl.S` (results in `controls/results.txt`, and
`controls/run2/` with the alias case). There are 3 positives and 12 negatives, and all 15 behave as
expected:

| control | expected | my tool |
|---|---|---|
| pos_ok (`&stack`, `&gvar+4`) | APPROVE | APPROVE |
| pos_chain_mid / pos_chain_leaf (chain via approved site) | APPROVE | APPROVE |
| neg_loaded (`lw` argument) | REJECT | REJECT (c) |
| neg_addrtaken (`.word f` in .data) | REJECT | REJECT (b) |
| neg_zero (`li a0,0`) | REJECT | REJECT (c) |
| neg_hilo_mismatch (lui %hi(A) + addi %lo(B)) | REJECT | REJECT (c) |
| neg_clobber (sp address set, then an intervening call) | REJECT | REJECT (c) |
| neg_weak (address of a weak-undefined symbol, which can be 0) | REJECT | REJECT (c) |
| neg_onepath (sp on one path, 0 on the other) | REJECT | REJECT (c) |
| neg_param_plus (`&stack` then `addi a0,a0,4`) | REJECT under the review rule | REJECT (c) |
| neg_chain_unproven (forwarded by a caller with no approved site) | REJECT | REJECT (c) |
| neg_relocmv (site register from `addi a1,a0,%lo(gvar)`, printed `mv a1,a0`) | REJECT | REJECT (a) |
| neg_mixed_site (site register is the entry value on one path, `lw` on the other) | REJECT | REJECT (a) |
| neg_secsym (address taken through a local alias label at the function start) | REJECT | REJECT (b, alias) |

Retail controls (`controls/retail-candidates*.{json,tsv}`): I ran the same pipeline on the first
entry NULL test of every libmesh function (195 sites).
- Loaded pointer: mesh_recv_process_flag 0x8 is rejected (mesh_recv passes `lw`@0x2a4).
- Address-taken: mesh_timer_do_process 0x8 and esp_mesh_pm_go_to_sleep 0x6 are rejected (HI20/LO12
  in task/quick-funcs init).
- Caller passes 0: mesh_set_root_candidate_ie 0x1c and mesh_ps_set_new_duty 0x2 are rejected
  (`li aK,0`).

## Comparison with the author (proofs/)

- **Agreement.**
  - For all 58 sites, the parameter matches the author's.
  - The direct-call sets match exactly. The author's offsets are the `jalr`; mine are the `auipc`.
  - The argument classification matches at every call.
  - The 51 approvals are exactly the author's sites with no "+c" and no non-site chain.
- **argaddr_verify.py, run on my controls** (`reviewer/controls/author-run/out.json`). It has two
  real soundness gaps; neither affects these 58 sites.
  1. **Weak or undefined symbols.** It accepts `&wundef` (neg_weak gets CANDIDATE). It never checks
     that the symbol is defined, and an undefined weak symbol resolves to 0.
     - On this batch every ADDR symbol is a defined libmesh .bss/.rodata object.
  2. **Aliases.** The address-taken scan is keyed by the exact symbol name. A reference through
     another symbol at the function's address (a local alias label, or a `.text.<name>` section
     symbol) is missed: neg_secsym gets CANDIDATE.
     - On this batch my alias and section-symbol scan found none.
  3. Its HI20 check compares symbol names without the addend (`s.split('+')[0]`). The resulting
     address is still non-NULL, so this is a minor imprecision.
  4. Callers come from `census-full.json`, which is not shipped, and the scan covered 15 archives,
     which are not named. My scan of all 17 C3 archives, the ROM ELFs and the ESP-IDF tree found the
     same callers and no other references, so this has no effect here. The census should still ship
     with the proof.
  5. It depends on review 05's `rd.py` (from `~/scratch/infeasible-review-05/reviewer/scripts`).
     - `rd.py` takes `j`/branch targets from objdump's printed immediates. It cross-checks them
       against labels only when the label is inside the function.
     - A `j <extern>` tail call would become a self-edge rather than an exit.
     - All references to these 44 bodies are R_RISCV_CALL, so this does not matter here.
- **The author's controls** (`argaddr-controls/`).
  - Every negative prints the same message ("not proven non-NULL"), so the output does not show which
    check caught each case.
  - There is no control for: a weak or undefined symbol, a call clobber, a mixed path (0 on one path),
    an alias or section-symbol reference, or a relocated `mv` at the site. The D3 control uses a
    `lw` base, not a lui of a different symbol.
  - Gaps 1 and 2 above would have been caught by these missing controls.
- **addrscan.py / triage*.py.**
  - Not load-bearing for this argument; addrscan's README says so too.
  - triage-both.json has 1,608 entries, of which ARG-ADDR-ONLY + ARG-MIXED = 247, matching the
    README's 247 considered.

## Domain notes

- The argument depends only on the argument values at entry. Stack and .bss/.rodata addresses cannot
  be NULL, under concurrency or otherwise.
- Values held in s-registers across calls (e.g. check_conflict_roots s1 across mesh_mutex_lock)
  rely on callees following the ABI. Those callees include ESP-IDF's default OS adapter, which is
  within the domain.

## Reproduce

```sh
source ~/esp/esp-idf/export.sh
cd ~/scratch/infeasible-review-07/reviewer
python3 -I tools/relidx.py ext > relocs.tsv
for f in $(find ext -type f); do riscv32-esp-elf-readelf -sW $f | awk -v f=$f '$7!="UND" && NR>3 {print f"\t"$0}'; done > syms.tsv
python3 -I tools/review.py ../blind/sites-neutral.json > verdicts-auto.tsv
REVIEW_ROOT=$PWD/controls python3 -I tools/review.py controls/sites.json
```
