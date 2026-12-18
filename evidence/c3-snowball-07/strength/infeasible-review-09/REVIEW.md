<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review: Lemma M, `g_mesh_is_started` is never written (ESP-IDF v6.1.1, ESP32-C3)

Reviewer: independent subagent, 2026-12-18. I did the work in `reviewer/` before I opened `proofs/`.
My verdicts from before I read the proofs are in `reviewer/verdicts-before-proofs.txt`. They did not
change after I read them.

## Verdict

**Lemma: TRUE.** Every site is **APPROVED** (10 sites, listed in `approved-sites.txt`). No site is rejected.

The lemma has the same limits the author gives: there are no DMA or debugger writes, and nothing outside the
pinned archives (for example, project C replacements) defines or writes the byte. It also assumes no
memory-safety corruption (a stray out-of-bounds store into `.dram0.data`). That is not a code path,
but it is the only route left.

The author's conclusion is right, but the ROM evidence in the proof is incomplete in two places
(see "Weaknesses"). The lemma should cite the CFG-based scan below rather than the straight-line one.

## (a) Archives

- I scanned all 19 `.a` files under `components/` whose path contains `esp32c3`. That is the 17 pinned
  archives plus the two `esp32s3` copies in `lib_esp32c3_family`. Relocations that name
  `g_mesh_is_started` or `g_mesh_is_started_ptr` appear only in libpp (53), libnet80211 (4) and libmesh (2).
  The list is in `reviewer/relocs-names.txt`.
- I classified each relocation by the instruction it relocates:
  - **29 loads.** All are `lbu`: 28 in libpp `pm.o`, `pp.o`, `lmac.o`, `trc.o` and `if_hwctrl.o`, and 1 in
    libmesh `mesh_parent.o:mesh_wifi_event_cb`.
  - **27 upper halves (`lui`).**
  - **1 address formation**, at `ieee80211_api.o:net80211_data_ptr_init+0xa6`
    (`addi a4,a4,%lo(g_mesh_is_started)`). It is followed immediately by `sw a4,%lo(g_mesh_is_started_ptr)(a3)`,
    the only relocation that stores to the ROM slot.
  - **0 stores.**
- Where the `%hi` base register is kept in a callee-saved register (`s2` in `pm_sleep` and `rcUpdatePhyMode`,
  `s5` in `pm_tx_null_data_done_process`, `a3` in `ppProcTxDone`), I checked that no relocation-free store
  uses that base. None does.
- **Section-symbol plus addend.** `.dram1.2` in `ieee80211_mesh_quick.o` is 1 byte, holds `00`, and contains
  only `g_mesh_is_started`. No relocation in that object refers to the section symbol. Section symbols are
  local, so no other object can refer to it.
- **Absolute addressing.** No archive instruction does `lui x,0x3fce0`, and no archive contains the literal
  word `0x3fcdf8d8`. So no archive code reaches the slot without a relocation.
- **Positive control.** The same relocation scan finds 14 `LO12_S` stores to sibling `g_mesh_is_root`,
  2 to `g_mesh_topology` and 1 to `g_mesh_init_ps_type` (`reviewer/controls/reloc-classifier-positive.txt`).
  The mesh code writes its sibling globals but never `g_mesh_is_started`.

## (b) Mask ROM: rev0, rev3 and rev101

I wrote `reviewer/romflow.py`, a forward may-dataflow scan over each ROM function's control-flow graph. It:
- propagates constants through `lui`, `addi`, `auipc` and `mv`;
- follows both arms of every branch and every in-function `j`, and joins the tags at merge points;
- tracks stack spills and reloads;
- reports stores through the loaded pointer, stores to the slot, the pointer escaping to memory, an argument
  register, a return value or an unresolved `jr`, derived arithmetic, and any `±lo12(slot)` access whose base
  it cannot resolve;
- re-analyses unreachable code as additional entries.

It also runs in a second mode (`--keep-across-calls`) that keeps tainted caller-saved registers across calls,
which is a deliberately conservative over-approximation.

| ROM | loads of slot | reads through pointer | stores through | stores to slot | escapes (ABI mode) |
|---|---:|---:|---:|---:|---:|
| rev0 | 15 | 15 (`lbu …,0(ptr)`) | 0 | 0 | 3 (stale `a2`, `ppProcTxDone`) |
| rev3 | 15 | 15 | 0 | 0 | 3 (stale `a2`, `ppProcTxDone`) |
| rev101 | 15 | 15 | 0 | 0 | 2 (stale `a3`, `ppProcTxDone`) |

- The only word `0x3fcdf8d8` in any ROM ELF is in `.symtab`. There is no data-table copy of the slot address.
- **rev101 `UNRESOLVED_LO` hits.** The two hits in `r_llm_env_adv_dup_filt_deinit_eco` are false positives:
  the base is `r_ip_funcs_p + 0x1000`.
- **Escapes.** All of them are the pointer left in a caller-saved register on the "flag == 0" path of
  `ppProcTxDone`, where it is live at indirect calls through `pp_wdev_funcs`. I decoded the table from
  libpp `wdev_funcs_init` (`reviewer/wdev_table.txt`):
  - +692 is `ppDequeueTxDone_Locked`;
  - +304 is `esf_buf_recycle`;
  - +700 is `trc_onPPTxDone`;
  - the conservative mode also reaches +696 `pp_coex_tx_release`, +140 `pp_process_hmac_waiting_txq`,
    +732 `ppProcTxCallback` and the +704 tail call to `pm_tx_data_done_process`.
- **Arity check on those callees** (`reviewer/usebeforedef.py`). In the libpp, rev0, rev3 and rev101 bodies,
  none of them reads incoming `a2` or `a3` before defining it. Switch tables are over-approximated as "all
  instructions are successors". The one exception is `pm_tx_data_done_process`, which reads `a2`, but
  `ppProcTxDone` sets `a2` explicitly (`mv a2,s6` / `mv a2,s2`) before that tail call. Its incoming `a3` is
  unused. Further nested indirect calls are typed C calls whose arguments these functions set, so I rely on
  the psABI there.
- **Controls:**
  - *Positive control on a different ROM slot.* `pTxRx` (0x3fcdf968) on rev0 gives 75 `STORE_THROUGH`,
    including `ppDequeueTxDone_Locked 0x40040b1e sw a4,836(a5)`, which I checked against the listing
    (`reviewer/controls/positive-pTxRx-full.txt`).
  - *Mutation control for control flow.* In a copy of the rev0 listing I put
    `sb s9,0(a2)` at 0x40040d04, the branch-taken target, and `sb zero,0(a2)` at 0x40040c3e. The second one is
    reachable only through `j 0x40040bf2` and then four more branch and jump hops. Both are reported as
    `STORE_THROUGH` (`reviewer/controls/mutation-ppProcTxDone.txt`). The author's straight-line scan would
    miss both, because the `lui a2,0x1` on the fall-through ends its trace.

## (c) ESP-IDF

I grepped `components/`, `tools/` and `examples/` across all file types, plus `*.ld`, `.lf`, `.S`, `.h`, `.c`,
cmake, Kconfig and `.py` files specifically:
- The only hits are the ROM linker scripts defining `g_mesh_is_started_ptr`. For the C3 that is
  `esp32c3.rom.ld:861`, `= 0x3fcdf8d8`.
- No linker script, fragment or `.S` file names `.dram1.2`, `ieee80211_mesh_quick` or 0x3fcdf8d8.
- `.dram1+` is mapped into `.dram0.data` (`soc.lf`, `ld.dram.sections`). That is initialised data, not bss,
  so the startup bss zeroing does not touch it, and the image byte is `00` in any case.
- The symbol is defined once (`D`), so another definition at the same address would fail to link.

## (d) Writes by memory-wide operations

- **Init.** `.dram1` is loaded from the image with the value 0. No memset or zeroing runs over `.dram0.data`.
  Even if one did, it would write 0.
- **Struct memset.** The byte is alone in its own 1-byte section, and no relocation forms an address that
  covers it apart from the one `net80211_data_ptr_init` site.
- **DMA.** Not plausible. Wi-Fi DMA buffers are heap or descriptor memory, and nothing gives a DMA engine
  this address. Only a memory-safety bug could reach it.

## (e) Sites

All offsets are section-at-zero offsets in libpp.

- **`pm_allow_tx` 0x18.** `lbu a1,0(%lo(g_mesh_is_started))` at 0x4, then `beqz a1,.L45` at 0x18.
  0x22, 0x2c, 0x30 and 0x38 lie on 0x1a–0x42, which can be entered only through the fall-through of 0x18.
  There are no labels in that range. **APPROVE ×5.**
  - **Caveat.** `esp32c3.rom.ld:820` assigns `pm_allow_tx = 0x4000181c`, so a stock ESP-IDF C3 link resolves
    calls to the ROM body. The ROM body reads the flag through the slot (rev0 0x4003e1fa). The libpp body is
    normally not linked in at all. The claim stays true, but coverage accounting should not count that body as
    exercised.
- **`rcReachRetryLimit` 0x9c.** `lbu a5` of the flag at 0x90, then `beqz a5,.L515` at 0x9c. `a5` is not
  redefined at 0x94 or 0x98. 0xa4 (`bgeu`) is reachable only through the fall-through of 0x9c, and `.L516`
  is reached only from 0xa4 and 0xa8. **APPROVE ×2.**
- **`pm_tbtt_process` 0x14e.** `bnez a0` on the return value of `pm_mesh_set_next_tbtt`. That function
  loads `s0 = flag`, and `beqz s0` goes to a return of `a0 = s0` (0). Its other exits return `s0` or 0, so
  it returns 0 when the flag is 0, and the taken arm is dead. Neither function is in the ROM ld scripts
  (`pm_tbtt_process` is commented out), so the libpp body runs. **APPROVE.**
- **`lmacSetTxFrame` 0xa2.** `lbu a5` of the flag at 0x9e, then `beqz a5,.L34` at 0xa2. 0xb2 (`bltu`) is
  reachable only through 0xa6–0xb2, after the fall-through of 0xa2. The ROM version is commented out in the
  ld scripts. **APPROVE ×2.**

## Comparison with the author (`proofs/`) and weaknesses

Agreement: the lemma, the site list, the archive relocation counts (29 loads, 27 upper halves, 1 address
formation, 0 stores) and the ESP-IDF result.

Disagreements and weaknesses:
1. **ROM loads were undercounted (14/14/13 against 15/15/15).** `mesh_started_scan.py` identifies slot loads
   only by objdump's `# 3fcdf8d8 <g_mesh_is_started_ptr>` annotation. It misses loads whose base register was
   set earlier or across a join:
   - rev0 `pm_sleep` 0x4003d65c;
   - rev3 `pm_sleep` 0x4003e12a;
   - rev101 `pm_sleep` 0x40040868 and `pm_enable_active_timer` 0x400405e4.

   My CFG scan shows all four are followed only by `lbu`, so the conclusion is unaffected. The proof's table
   is still wrong, and it gives no coverage guarantee.
2. **Straight-line tracing missed a rev0 escape the author never hand-checked.** In rev0 `ppProcTxDone`, the
   trace from 0x40040ce8 ends at the fall-through `lui a2,0x1`. On the taken arm of `beqz s9` (0x40040d04 to
   `j 0x40040bf2`), `a2` still holds `&g_mesh_is_started`, and with `g_tx_done_cb_func == NULL` it reaches
   the indirect calls at 0x40040b7c, 0x40040c40 and 0x40040ca8.
   - The author's "three jump sites" are rev3 and rev101 only. The rev0 row of their table claims 0 escapes,
     but that path was never examined.
   - My mutation control shows a store on exactly this path would have gone undetected.
3. **The rev101 hand trace reasons about calls the wrong way.** "Every path calls through `jalr` (which
   clobbers `a3`)": a call does not clobber `a3` before the callee runs, so the callee receives the stale
   pointer. The real question is interprocedural: does `trc_onPPTxDone`, `esf_buf_recycle` or
   `ppDequeueTxDone_Locked` read `a2` or `a3`? I checked, and none does (see (b)). The same question applies
   to rev3 and rev0, and the author addresses it for neither.
4. **Other limits of the straight-line scan.** It ends the trace on any instruction whose first operand
   matches, including branches such as `beqz a5`, which define nothing. It tracks copies only through `mv`
   (not `addi rd,rs,0` or stack spills) and uses a 24-instruction window. My scan covers these cases.
5. **Section-symbol relocations are not checked in the proof.** I checked them and there are none. The proof
   also does not mention the ROM override of `pm_allow_tx`, which matters for coverage but not for
   infeasibility.
6. **Controls.** The author's controls (`g_pm_ptr`, `g_mesh_is_root`) are valid positive controls. They do
   not exercise control flow, which is the weak point above. The mutation control in `reviewer/controls/`
   covers that.

Recommendation: accept the lemma and the 10 sites. Replace or supplement the ROM part of the proof with
`reviewer/romflow.py` (CFG-based) and the callee arity check, and correct the per-revision load counts.

## Reproduce

```sh
source ~/esp/esp-idf/export.sh
cd ~/scratch/infeasible-review-09/reviewer
for r in rev0 rev3 rev101; do
  riscv32-esp-elf-objdump -d --no-show-raw-insn ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf > rom-$r.dis
  python3 -I romflow.py rom-$r.dis 3fcdf8d8                       # ABI mode
  python3 -I romflow.py rom-$r.dis 3fcdf8d8 --keep-across-calls   # conservative
done
python3 -I romflow.py rom-rev0.dis 3fcdf968 | grep -c STORE_THROUGH            # positive control (pTxRx)
python3 -I romflow.py controls/rom-rev0-mutated.dis 3fcdf8d8 | grep STORE_THROUGH  # mutation control
riscv32-esp-elf-objdump -dr --no-show-raw-insn ~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libpp.a > libpp-r.dis
for R in a2 a3; do python3 -I usebeforedef.py libpp-r.dis $R ppDequeueTxDone_Locked,esf_buf_recycle,trc_onPPTxDone,trcResumeAmpdu.constprop.0,pm_tx_data_done_process,pp_coex_tx_release,pp_process_hmac_waiting_txq; done
```
