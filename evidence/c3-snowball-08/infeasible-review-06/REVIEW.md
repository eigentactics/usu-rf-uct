<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 06: per-site check of 348 libmesh class A sites (g_osi_funcs_p NULL arm)

**Verdict: all 348 sites approved. No rejections. No disagreements with the proofs' classification or with review 05's rd.py output.**

Archive: `~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libmesh.a`, sha256
`5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`. I extracted it into `reviewer/ar/`.
All 15 members are byte-identical to review 05's `reviewer/members/`.

Scope: this review covers only the per-site question. Is the tested register, on every path, exactly the value
loaded from g_osi_funcs_p, and is the arm claimed impossible the NULL arm? The global facts (ROM-owned
0x3fcdf954, single writer, no aliasing) come from review 05 and I did not redo them.

## Method (different from review 05's reaching definitions)

`reviewer/bslice.py` runs a demand-driven backward slice per site. It does not compute a forward dataflow
fixpoint.

- It disassembles each body with `riscv32-esp-elf-objdump -dr --disassemble=NAME` only. Every function
  sits in its own section at offset 0.
- It builds a CFG with predecessor lists:
  - Branch and jump targets come from the R_RISCV_BRANCH, RVC_BRANCH, JAL and RVC_JUMP relocation symbols,
    resolved through the ELF symtab of the function's own section. They agree with objdump's printed
    targets at every branch in libmesh (0 mismatches).
  - Fallthrough is kept after calls, which over-approximates noreturn calls.
  - `auipc t1 + jr t1` carrying R_RISCV_CALL* is a tail call. `ret`/`jr ra` is a return.
  - Jump tables are over-approximated. Every other `jr` counts as a predecessor of every label in the
    function's section that is referenced by any relocation from a non-text section, with section symbols
    plus addend handled.
- From the site's predecessors it walks backwards over (pc, register, mode) states until a definition of
  the register:
  - **val** mode accepts only `lw R,0(X)` with exactly one non-RELAX relocation, R_RISCV_LO12_I
    g_osi_funcs_p, addend 0. It then slices X in **base** mode from the lw's predecessors.
  - **base** mode accepts only `lui X` with exactly one non-RELAX relocation, R_RISCV_HI20 g_osi_funcs_p,
    addend 0.
  - `mv` is followed as a copy only when it carries no relocation. A relocated `addi rd,rs,%lo(sym)` prints
    as `mv`, so a relocated `mv` is rejected.
  - Calls (jal, jalr, call) define a0-a7, t0-t6 and ra, so a caller-saved register live across a call
    rejects. s-registers pass through calls under the psABI.
  - Reaching function entry rejects (live-in or argument).
  - An unknown mnemonic rejects (fail closed).
  - Any other definition rejects.
- NULL arm: for `beqz R` it is the taken target. For `bnez R` it is the fallthrough.

I ran the slice over every `beqz`/`bnez` in all 560 libmesh functions, 4,269 sites in total
(`reviewer/all-branches.tsv`). I wrote `reviewer/verdicts-before-proofs.tsv` before opening `proofs/`.

## Results for the 348 sites (157 bodies)

- All 348 are APPROVE. The test in sites-neutral.json matches the instruction and register at each site.
- Tested register: a5 at 333 sites, a4 at 13, a3 at 2.
- Every slice has exactly one `lw R,0(X)` LO12_I g_osi_funcs_p definition. No slice passes through a `mv`.
- Base register:
  - 312 sites: `lui` into an a-register with no intervening call.
  - 34 sites: `lui` into an s-register (s0 to s9) that is preserved across calls.
  - 2 sites in `print_txupQ_pending` (0xf0, base t4; 0x1cc, base t1): two `lui` definitions each, across a
    loop. I checked by hand that the `jalr t5` at 0x154 comes before the re-materialising `lui t4` at 0x162.
- NULL arm: taken at 341 `beqz` sites, fallthrough at 7 `bnez` sites. It is the NULL arm in every case.

## Negative controls (all rejected)

Real sites in the same archive (from `all-branches.tsv`):

- **+332 slot loads (class B).** Example: `_mesh_find_root_competitor` 0x5a `beqz s2`, defined by
  `lw s2,332(a5)` at 0x56. Rejected: 688/688.
- **Other globals.** Examples: `_mesh_find_root_competitor` 0x1d8 (`lbu a5,7(a5)` LO12_I g_mesh_ie+7) and
  `candidate_monitor_timer_start` 0x8 (g_mesh_self_organized). Also g_mesh_topology, g_mesh_is_root,
  g_log_level and others.
- **Merges of several non-G definitions.** Example: `_mesh_roots_process_announce` 0xe0 `beqz s2` has five
  definitions (andi/li).
- **Call clobber.** Example: `_mesh_find_root_competitor` 0x18a `beqz a0` after `jalr` at 0x182.
- **Argument live-in.** Example: `_mesh_check_roots_gone` 0xe `beqz a0`.
- **Total:** 3,581 non-A zero-tests rejected and 688 approved.

Synthetic mutations, applied to each of the 348 accepted sites (`reviewer/controls.py`, output in
`reviewer/controls-output.txt`). Every mutation was rejected 348/348:

| Mutation | Rejected |
|---|---|
| LO12_I addend +4 | 348/348 |
| LO12_I symbol changed to g_log_level | 348/348 |
| HI20 symbol changed to g_mesh_ie | 348/348 |
| HI20 addend +4 | 348/348 |
| lw displacement 0 to 332 (slot load) | 348/348 |
| Extra predecessor edge into the site from an instruction defining R otherwise, or from entry (merge) | 348/348 |
| Call inserted between load and test (or replacing the base lui) | 348/348 |
| lw base register swapped | 348/348 |

The controls ran before I added the relocated-`mv` rule. That rule can only add rejections, and rerunning
the full scan after the fix changed no verdict.

## Comparison after step 3

- `proofs/proofs-sites-classified.json` has the same 348 (body, site, test) as the blind list, all class A.
- `proofs/rd-all.tsv` is byte-identical to review 05's `reviewer/allsites.tsv`. It covers the same 4,269
  sites as my scan.
- Site by site, review 05's class A matches my APPROVE (688 = 688), and B or OTHER matches my REJECT
  (688 + 2,893). Disagreements: **0**.
- NULL-arm sense: 0 disagreements. rd-all has 657 taken and 31 fallthrough over all 688 A sites.
- Review 05's 116 one-way class A sites are all in my 688 approvals and do not overlap the 348.
- I found 340 approved sites that are outside the 348. They are class A in rd-all too. The README explains
  why they are absent: they are not recorded two-way in partial bodies, or they belong to review 05's set.
  This does not affect any verdict here.

## Notes on rd.py (method weaknesses with no effect on these results)

- `classify_def` follows any `mv` as a copy without checking for a relocation. A relocated
  `addi rd,rs,%lo(sym)` prints as `mv`. For these 688 sites no slice passes through a `mv`, so the
  outcome does not change. I recommend rejecting a relocated `mv` in future runs.
- The addend is checked only implicitly, because `g_osi_funcs_p+0x4` would not compare equal to the symbol
  name. That behaviour is safe.

## Files

- Reviewer scripts: `reviewer/bslice.py`, `reviewer/run_all.py`, `reviewer/controls.py`
- Scan output: `reviewer/all-branches.tsv`, plus `all-branches.v1.tsv` from before the `mv` fix
- `reviewer/verdicts-before-proofs.tsv`
- `reviewer/controls-output.txt`
- `approved-sites.txt` (348 lines)
- `rejected-sites.txt` (empty apart from a comment)

To reproduce, run these from `reviewer/` after `source ~/esp/esp-idf/export.sh`:

```
python3 -I run_all.py $PWD
python3 -I controls.py $PWD
```
