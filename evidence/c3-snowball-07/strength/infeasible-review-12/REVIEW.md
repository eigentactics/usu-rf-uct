<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review: ppTxPkt map ∉ {0,1} (libpp.a cc2a0cf5, pp.o .wifi0iram.11)

Reviewer: independent subagent, 2026-12-18. I worked blind first (`reviewer/verdicts-before-proofs.txt`)
and only then read `proofs/evidence/c3-snowball-07/strength/txmap/{PROOF-txmap.md,listing.txt}`.
Depends on Lemma M (`g_mesh_is_started` == 0), taken as given.

## Verdicts

| Site | Verdict |
|---|---|
| ppTxPkt 0x16c `bne a0,s2,.L809`, taken arm | APPROVE: never taken |
| ppTxPkt 0x1b0 `bne a0,a5(=2),.L818`, taken arm | APPROVE: 0x1b0 never executes |
| ppTxPkt 0x1b0, not-taken arm (0x1b4–0x1cc, wifi_log and then .L801) | APPROVE: 0x1b0 never executes |

Nothing rejected.

## What I re-derived independently

All disassembly is from `riscv32-esp-elf-objdump -dr --disassemble=NAME` on members extracted from libpp.a
(sha256 cc2a0cf532757f79…). Branch targets are resolved from relocations.

1. **pm_tx_data_process returns {0,1}.** It has two exits: 0x6a `li a0,0` → .L985, and .L1000
   `lbu a0,15(sp)`. The byte at sp+15 is set to 0 at 0x18. It is stored to only at:
   - 0x192 (a5=1);
   - 0x1a8 (s2, which is 1 because `bne s2,s4` at 0x12e fell through with s4=1);
   - 0x21a (a5=1);
   - 0x238 (s4, still 1 from 0x12c).

   Its address escapes only at 0x3e, to `esp_mesh_quick_funcs[+0x80]`. That path is dead by Lemma M
   (0x4 lbu → 0x20 beqz). No other callee gets a stack address. The g_osi_funcs_p slots
   (+264/+408/+228/+240) get non-stack arguments or the `.LANCHOR0+0x200` data address. pm_go_to_wake's
   result only gates a store of the constant 1.
2. **pm_on_data_tx** is just `auipc t1` + `jr t1` to pm_tx_data_process, so it also returns {0,1}.
3. **ppMapTxQueue returns s1 ∈ {0,1}.** Every exit was checked. The .L747/.L748/.L759 paths are entered
   only with s1==0 (`beqz s1` at 0x110) and keep it 0. The only data-dependent value is
   pm_on_data_tx(…,1) at 0x150.
4. **In ppTxPkt, a0 at 0x16c comes only from the 0xea call.**
   - .L805's only referrer is the R_RISCV_RVC_BRANCH at 0xf2 (`bnez a0`).
   - 0x168 is `jr t1`, so nothing falls through into 0x16c.
   - s2=1 is set at 0xcc. It survives the calls in between:
     - rcGetSched (libpp trc.o) does not touch s2;
     - ppCalFrameTimes is ROM-bound at 0x400016ac; its rev0, rev3 and rev101 bodies leave s1/s2 alone or save them;
     - ppMapTxQueue saves s2.
   - So a0 ∈ {1} at 0x16c, and `bne` is never taken.
5. **.L809 referrers.** I checked every relocation in every libpp member.
   - The only reference is the R_RISCV_BRANCH at 0x16c.
   - No relocation names the `.wifi0iram.11` section symbol, so there is no jump table or data pointer
     into the section.
   - The only symbols in the section are the .L labels and ppTxPkt@0.
   - The instruction before 0x1ae is `j .L818`, so nothing falls through into .L809.
6. **ROM binding and other archives.**
   - In `esp_rom/esp32c3/ld`:
     - ppMapTxQueue appears only as comments in eco3.ld and eco7.ld, and not at all in rom.ld;
     - ppTxPkt appears only as `//ppTxPkt` in rom.ld;
     - pm_on_data_tx and pm_tx_data_process are absent everywhere.
   - Empirically, local/rate-retail/c3_diagnostic.elf (REV_MIN_FULL=3) puts ppTxPkt and ppMapTxQueue in
     IRAM, and pm_* in flash. **ppTxPkt is not ROM-bound under any C3 config.** eco7 (REV_MIN ≥ 101)
     adds nothing for it.
   - No other C3 archive under components defines any of the three functions. The other references are
     only `U` symbols: in libnet80211 ieee80211_output.o, in if_hwctrl.o (both call ppTxPkt), and the
     address-of uses in wdev.o.
7. **pp_wdev_funcs slots** (`wdev_funcs_init`; base a5, plus 128 or 256):
   - +172 is ppTxPkt;
   - +212 is ppMapTxQueue;
   - +328 is pm_on_data_tx.

   A heuristic scan of ROM rev0, rev3 and rev101 found these readers:
   - ieee80211_output_process reads +172 (rev101 also ieee80211_output_pending_eb);
   - ROM ppTxPkt reads +212;
   - ROM ppMapTxQueue reads +328.

   These are extra *callers* of the libpp ppTxPkt (relevant to reach) and ROM copies. None of them can
   affect a0 at 0x16c, which comes from a direct R_RISCV_CALL. That is a simpler and stronger reason than
   the author's "ROM callers don't feed map".

## Mechanical check and control

`reviewer/tools/absint.py` is a small constant-set abstract interpreter over objdump -dr text. It is
interprocedural through the call summaries and refines values on branch edges. It applies Lemma M as
`lbu g_mesh_is_started` → {0}, and sets any escaped stack slot to TOP at each call.

- Retail bytes: pm_tx_data_process, pm_on_data_tx and ppMapTxQueue all return {0,1}. At ppTxPkt 0x16c,
  a0={1} and s2={1}. 0x1ae, 0x1b0 and 0x1b4 are unreached.
- Controls: I byte-patched the .o files, re-disassembled them and re-ran the analysis.
  Results are in `reviewer/control/control-results.txt`.
  - A: `li a0,0` → `li a0,2` at pm_tx_data_process 0x6a (a non-mesh exit). map {0,1,2}, .L809 and both
    arms of 0x1b0 are **reached**. Caught.
  - B: `li a5,1` → `li a5,2` at 0x18c (sp+15 stored with 2). **Reached.** Caught.
  - C: `li s1,1` → `li s1,2` at ppMapTxQueue 0x106. **Reached.** Caught.
  - D: dropping Lemma M gives TOP and **reached**. The claim depends on Lemma M, as the author states.

## Comparison with PROOF-txmap.md

I agree on every point. `listing.txt` matches my own disassembly byte for byte, apart from one cosmetic
objdump annotation on 0x28. Some notes, none of which changes the verdict:

- "0x1b0 `bne a0,2`" is shorthand. The actual code is `li a5,2` followed by `bne a0,a5,.L818`.
- The proof leans on "ROM code does not feed ppTxPkt's map". The decisive fact is the direct call at 0xea.
  The slot readers listed above should be recorded as extra ppTxPkt callers for reach purposes, not as
  feasibility evidence.
- The proof says s2 has "no other write before 0x16c". That also assumes the ROM-bound ppCalFrameTimes
  follows the psABI. I checked this for rev0, rev3 and rev101.
- The proof checks only `.rodata` relocations for .L809. I checked every relocation section and the
  section symbol plus addend, and found no extra referrer.
- The proof does not discuss whether ppTxPkt itself is ROM-bound. It is not: it is commented in rom.ld
  and confirmed in a linked ELF.
- Domain items (races, allocation failure, public API, init-config fields, peer frames) cannot change
  any of these value sets:
  - the only data-dependent inputs pick between constant 0 and constant 1;
  - sp+15 is a private frame slot whose address never escapes off the mesh path.
