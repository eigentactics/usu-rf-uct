<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review: Lemma D (eb+44 descriptor pointer is never NULL)

Reviewer: independent subagent, 2026-12-18. Work under `reviewer/`. Verdicts were written to
`reviewer/verdicts-before-proofs.txt` before `proofs/` was opened.

## Verdict

**APPROVE `rcReachRetryLimit 0xa`**, for the fall-through edge only: `bnez a0` at 0xa falling
through to the wifi_log/wifi_assert block at 0xc (desc == NULL) is infeasible in the stated domain.
The branch-taken edge 0xa->0xbc always runs. The brief calls the site "0xa taken"; that label must
mean the fall-through, which is what PROOF-ebdesc.md's conclusion says ("always takes bnez").

## Independent evidence

1. **Creators.** All ebs come from `esf_buf_alloc_dynamic` (memset 96, then `+44 = eb+60` at
   0xd6/0xde; returns NULL on allocation failure and publishes nothing), or from the type-5 static pool
   in `esf_buf_setup` (`+44 = &eb_txdesc_space[i]`). The other static pools come from
   `esf_buf_setup_static`, which calls `esf_buf_alloc_dynamic` and then `esf_buf_recycle`. The ROM
   copies in rev0, rev3 (a5 == a0, checked) and rev101 also set `eb+60`. Eco7 binding needs
   REV_MIN >= 101, which is not the default. The default handlers return 0. The only direct
   `esf_buf_alloc` callers are ic_ebuf_alloc, ppPrepareBarFrame, ppTxFragmentProc,
   wDev_IndicateAmpdu and wDev_IndicateFrame. No IDF C source touches esf_buf.
2. **Stores.** I swept 282 non-sp sb/sh/sw stores at offset 44: 86 in libpp, net80211, core, espnow,
   mesh, smartconfig and wapi, plus 196 in the three ROMs. A register-provenance classifier
   (`reviewer/tools/sw44_value.py`) tagged each stored value. None writes NULL into an eb's +44.
   The RX-path stores go through the RX buffer (`eb+16` or DMA descriptor `+4`). Zero stores hit rc
   control blocks, espnow peers, or BLE/UART/jpeg ROM state.
   - Adjusted-pointer check (`addi rY,rZ,c` then a store at `k(rY)` with `c+k` in 41..44): 0 hits.
     The tool was checked on a synthetic positive.
   - Negative-offset stores hit only globals (g_cnxMgr/g_ic) or the wapi key schedule.
3. **Reach.** `rcReachRetryLimit` has exactly two callers: lmacProcessShortRetryFail +0xb8 and
   lmacProcessLongRetryFail +0x94. Its address is never taken and it has no ROM alias. The eb comes
   from the txq head or `our_tx_eb`. `our_tx_eb` lives in ROM .bss at 0x3fcdf95c and no flash or ROM
   code writes it.
   - **Extra argument not in the proof:** on every path to the call, the caller already dereferences
     the same desc: Short at 0x7c/0x7e/0x84 (`lbu`/`sb 6(desc)`), Long at 0x54/0x56/0x5c (`7(desc)`).
     A NULL desc would access address 6 or 7. PMP entry 0 (0..SOC_DEBUG_LOW, NONE) faults on that, and
     the bootloader locks the entry (`cpu_region_protect.c`). So reaching 0xc would also need eb+44 to
     become NULL between the caller's first load and its reload, which needs a concurrent NULL store.
4. **Control.** I made two mutants of esf_buf.o:
   - A: 0xd6 `addi a5,s0,60` changed to `li a5,0`.
   - B: 0xe8 changed to `sw zero,44(s0)`.

   The classifier flagged both as ZERO and the original as BASE+POSITIVE
   (`reviewer/control/control-result.tsv`).

## Disagreements with PROOF-ebdesc.md / offset44-stores.tsv

- **Factual error:** the proof says "`esf_buf_free_static` [does] not store at +44" and "none is
  known" for memset/memcpy onto a buffer. Both are wrong. `esf_buf_free_static` (type 5, reached from
  `esf_buf_setdown` on deinit) does `memset(eb,0,48)` at 0x8a-0x92, which zeroes `eb+44`. The lemma
  still holds: this touches only ebs popped from the free list, which are unreachable until
  `esf_buf_setup` re-memsets them and sets +44 again on re-init. The proof should state this
  deinit-race case explicitly, since deinit races are in domain.
- **Count:** the TSV has 193 sites (196 lines including 3 header comments), not 196. Its per-function
  counts match mine exactly: 42 from the 7 libs, 150 from the ROMs, plus 1 libcoexist site
  (`coex_rom_osi_funcs_init`, a function table).
- **Label:** "0xa taken" is ambiguous. Name the edge "0xa fall-through (not-taken) to 0xc".
- **Scope gaps (not fatal):** the proof does not cover bulk writes or adjusted-pointer stores, or the
  `our_tx_eb` source. I covered all three: no counterexample.
- **Residual, not counted against the lemma:** use-after-free or double-recycle of an eb (for
  example a type-5 eb double-owned across deinit). This needs an ownership bug that I did not find
  and cannot rule out exhaustively. The caller-side PMP fault means even such a bug would usually
  fault in the caller before reaching 0xc.
