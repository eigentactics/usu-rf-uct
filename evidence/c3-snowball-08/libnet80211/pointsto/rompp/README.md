<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Why `--rom-elf` made ppTask leaky in proofs2 context step 2 (pt-rompp)

Lane: claude/pt-rompp, 2026-12-22. For independent review. Tool change: `../CHANGES.md`, "pt-rompp".
No retail instruction is quoted here; ROM sites are named as FUNCTION+offset.

## Question

Proofs2 context step 2 (`../../proofs2/CONTEXT-census.md` §5, run npS2m) analysed the ROM bodies in place
of the 143 ROM-bound flash copies (`--rom-elf` rev3, `--rom-bound`, `--rom-init`). Single-task ppTask
functions fell from 50 to 0. ROM `ppTask` came out leaky, and 193 function atoms leaked first at ROM
`ppRecycleRxPkt` (`field-of-escaped`). Is this a modelling gap in the `--rom-elf` path or a real escape?

## Answer: a modelling gap (lost `lui` bases in ROM bodies)

1. **ppTask is one of the 193.** The step-2 write-up says ppTask's leak is "not via an FESC atom". The run's
   own output (`out.npS2m.txt` on the run host, `FESC ppTask field-of-escaped ('ppRecycleRxPkt', 0x4004148a)`)
   shows that it is an FESC atom of the same group. One cause explains both symptoms.
2. **The 193 are exactly the wdev funcs table.** Flash `wdev_funcs_init` fills a heap table of function
   pointers and stores its address in the ROM data cell `pp_wdev_funcs`. The ROM bodies call through it.
   The 193 FESC names with first site ROM `ppRecycleRxPkt` are the same set as the functions that
   `wdev_funcs_init` takes addresses of. Its other address-forming relocations name `g_osi_funcs_p` and
   two local anchors. The set comparison was done with `comm` over the npS2m FESC lines and the
   relocations of that body. This is why ppTask, the IPC handlers it dispatches (`wifi_*_process`), and
   the lmac/pm/hal functions all leak together.
3. **Why the table escaped there.** ROM `ppRecycleRxPkt` reads the `pp_wdev_funcs` cell twice. The second
   read (+0x2e) comes after an indirect call. It uses the cell's `lui` base, which the body keeps in a
   callee-saved register. `load_rom` drops every tracked `lui` at each call and at each branch target of
   the body. So +0x2e got no synthesised relocation, and the main loop read it through an X base, giving
   X | ESC. The two paths join before the final tail call through a table slot (`jr`, +0x40).
   - The target is X | ESC on one path, so the call is unresolved.
   - The value in the table register is {the table object, X | ESC}.
   - Under `--channels` an unresolved call escapes its argument registers and their contents. The table
     register is an argument register, so the table object escaped. `field-of-escaped` then took every
     function the table holds.
   - The `('A', v)` absolute-address path in the main loop would have recovered the base. It is enabled
     only by `--fnptr`, and `--channels` refuses `--fnptr`. Every `--channels --rom-elf` run therefore
     hit this.
   - In the flash-only run (step 1) the flash twin of `ppRecycleRxPkt` calls its callees directly, so
     the table is never read there.
4. **Not a real escape.** In retail the second read loads the same cell (`pp_wdev_funcs`) as the first,
   because the base register still holds the same constant. The model's value for the cell is the union
   of everything stored there: the table pointer from `wdev_funcs_init`, the store in `wdev_funcs_deinit`,
   and 0 under `--rom-init`. So with the base recovered, the tail-call target is the table slot's function
   atoms, whatever ran in between. The escape exists only because the model forgot that the register
   holds a constant.
5. **How widespread.** In the rev3 closure of the 143 bound names (156 bodies), 109 load/store/addi
   instructions in 28 bodies had a `lui` base that `load_rom` dropped, though every path still carried
   it. ROM `ppTask` alone has 26 of them: its reads of `g_osi_funcs_p` (OS-adapter calls),
   `pp_wdev_funcs`, `net80211_funcs`, `g_net80211_tx_func` and `pp_sig_cnt_ptr`. These are its own
   unresolved calls. Even without the table escape they make its callees' arguments escape, and they
   make it call PARAM_IND. Next: `ppResortTxAMPDU` 20, `wdevProcessRxSucDataAll` 7, `wifi_rf_phy_enable` 6.
   The full list comes from the cmp script under "Reproduce".

The other step-2 suspects, checked:
- ROM data/bss init. `--rom-init` reads `pp_wdev_funcs` as 0 or the stored table: correct.
- Contents of the `pp_wdev_funcs` table. These are the flash stores, which are correct.
- ROM function-pointer tables. These do not apply: the call goes through the flash-filled heap table,
  not a ROM table.
- ROM `jr` tail calls. ptsto already models them: an indirect `jr` that is not a switch is an indirect
  tail call. The gpm-close finding is about globflow/romflow, not ptsto. Here the tail call was
  unresolved only because of the lost base.

## The fix: `--rom-lui-flow` (opt-in)

`load_rom` gets a must-constant dataflow for `lui` values over each ROM body (`rom_lui_flow` in
`../ptsto.py`).
- A register holds a value at an instruction only when every path into it sets the register to that
  value.
- The transfer is unchanged: `lui rd` sets rd, and any other write kills it.
- At a call, only the callee-saved registers survive: s0-s11, sp, gp and tp.
- Edges:
  - fall-through, branch and `j` targets inside the body;
  - a switch `jr`'s table targets, or every instruction when no table was found;
  - nothing after `ret` or any other `jr`.
  - Extra edges only remove values, so over-approximating the edge set is safe.
- An instruction that code outside the body may enter starts with nothing known. That covers a branch,
  `j` or `jal` from any other ROM code, and any ROM data word other than the body's own switch-table
  words.
- The body is rescanned with these values. Only the relocation synthesis changes; the switch
  classification is identical.

**Soundness argument (for review).**
- A synthesised relocation still names exactly the address the instruction accesses, provided the base
  register holds the `lui` constant on every execution that reaches the instruction.
- The must-analysis guarantees that over the intraprocedural edges it models. Those edges over-approximate
  the real ones:
  - Branch, `j` and switch targets come from the body itself. With no table found, a switch goes to
    every instruction.
  - Entries from outside the body are reset. A mechanical scan finds no such entry in the analysed rev3
    closure, apart from switch-table words. The tool itself takes entries from data words of every
    non-executable PROGBITS section, ALLOC or not (the real ROM's interface and data sections are
    non-ALLOC). Review 90's independent scan (`s/midscan.py`) also covered the sources the tool does not
    treat as entries, and found none pointing inside a body: words in executable sections (`.text`
    literals; its 17 hits there are instruction bytes with odd targets), code-formed addresses (every
    `lui+addi` and `lui+jalr` in the ROM, and every `auipc`; none lies in the closure), the ROM symbol
    table, and the ROM linker scripts (the run host's three and every ESP-IDF `esp_rom/esp32c3/ld/*.ld`).
  - Interrupts restore every register they use.
- Across a call, the premise is the RISC-V psABI callee-save rule for s0-s11 and sp; gp and tp are never
  written by C code. Review 90 measured it rather than assuming it: of the 2,040 rev3 ROM functions, every
  one saves the s-registers it writes except `longjmp` (not in the analysed closure); the 32-function
  direct-call closure of the 28 changed bodies has no exception; the flash archives libpp, libnet80211,
  libcore, libmesh and libcoexist, and all 5,578 functions of `c3_diagnostic.elf` (OS adapter, FreeRTOS,
  newlib included), have 0. All 109 new relocations use an s-register base (none sp, gp or tp). The main loop already applies the same rule at every call: only the caller-saved
  registers become X. ROM callees are compiled C. Callees through the flash tables and the OS adapter
  are ESP-IDF or archive C.
- Where the analysis finds nothing, the old behaviour stands: no relocation, so an X base and X | ESC.
- On the real rev3 ROM the option only adds relocations: 212 become 321. None of the 109 changed
  instructions had a relocation before, and no existing relocation changed or disappeared. This is
  checked by `controls-rompp.sh` with `ROM_ELF`.

**Old-path observation (no impact).**
- The old per-label tracking did not reset at entries from outside the body (controls `rom_lf_mid` and
  `rom_lf_dw` are named without the option).
- The analysed rev3 closure has no such entry, so no earlier `--rom-elf` conclusion rests on it.

## Controls

`controls-rompp.sh` (synthetic ROM ELF `rom_lf.S` + `rom_lf.ld`, flash stub `c_lf.S`).
- Positives, named only with the option:
  - `rom_lf_call`: an s1 base across a call;
  - `rom_lf_join`: the same base on both paths.
- Negatives, never named with it:
  - `rom_lf_disagree`: two different bases;
  - `rom_lf_clob`: an a5 base across a call;
  - `rom_lf_mid`: entered by another body's `j`;
  - `rom_lf_dw`: a ROM data word points at it;
  - `rom_lf_dwn` (review 90): the data word lies in a non-ALLOC section (`.iface_tbl`).
- `MUTANTS=1` runs four mutants, each caught:
  1. a call keeps every register;
  2. the join keeps either path's value;
  3. entries from outside the body are ignored;
  4. (review 90) data-word entries are taken only from ALLOC sections (fails on `rom_lf_dwn`).
- Option guard: `--rom-lui-flow` needs `--rom-elf`.
- The existing `ppbases/controls-ppbases.sh` (the other `--rom-elf` controls) still passes 37/37. Its
  path is the default one, and the refactor into `scan(None)` leaves that path unchanged.

## Measurement (scoped run)

**Setup.**
- Host: the large-memory build host, nice 15, `ulimit -v`, oom_score_adj 1000.
- Tool: this branch's `ptsto.py` as first committed (207796ed, main b0c7efa0 plus this option). The rebase onto
  b17b5b5e brought in only opt-in options (review 82: `--null-index`, `--const-add`), which these runs do not use.
- Options: step 2's (`../../proofs2/pt/run-s2m.sh`): `--dispatch`, `--ctx-guard`, `--channels`, the
  C3 entry list, and the old OS-adapter table.
- Scope: libnet80211 + libpp. libmesh is left out to fit memory and time; the full step-2 run took
  3 h 10 min and 74 GB.
- Script: `run-scoped.sh`. npC drops the three ROM options (step 1's configuration). Extracts:
  `npB-report.txt`, `npC-report.txt`, made with `report.sh`.

| run | ROM | leaky addr-taken | ppTask-only | FESC | ppTask | time / max RSS |
|---|---|---|---|---|---|---|
| npC | flash only (step 1) | 384 of 553 | 50 | 264 | root, not leaky | 1 h 06 min / 15.9 GB |
| npB | rev3 bodies + `--rom-init` + `--rom-lui-flow` | 376 of 554 | 49 | 256 | root, not leaky | 56 min / 15.6 GB |
| npA | rev3 bodies + `--rom-init`, no flow (step 2) | stopped | | | | at pass 5 after 2 h, ≥ 27 GB |

For comparison, the full-scope step-2 run (npS2m, old tool) had 531 of 622 leaky functions, 0 ppTask-only
functions and 503 FESC atoms; step 1 (npS1m) had 438 of 621, 50 and 318.

- **The regression is gone.**
  - With the flow, ROM `ppTask` is a root and not leaky.
  - `ieee80211_ioctl_process` runs only on `task:ppTask`, as in the flash run.
  - The 193-atom group at `ppRecycleRxPkt` no longer exists.
  - Every FESC atom of npB is also an FESC atom of npC, so the ROM path adds no leak.
- **Step 2's purpose is met.** The 8 atoms that npC has and npB lacks are the
  `net80211_softap_funcs_init` group: `hostap_input`, `wifi_softap_*` and `wifi_create/destroy_softap`.
  That group is what `--rom-elf` was added for (CONTEXT-census §5 step 2).
- **One ppTask-only function difference: `pm_on_tsf_timer`.**
  - Flash `ppTask` calls it directly, so in npC it is `task:ppTask`.
  - In ROM mode its only reference is the wdev funcs table slot at +740, and no rev3 (or rev0/rev101) ROM
    instruction loads offset 740 off any base, checked with an objdump scan of the whole ROM. So it has no context at all in npB, and the count falls from 50 to 49.
  - That is the ROM-closure reading (ROM code outside the analysed closure does not run), not a leak.
- **Cost.** The old path was the expensive one. npA (the same scope without the flow) passed 27 GB and
  was still at global pass 5 after 2 h, against npB's 20 passes in 56 min. I stopped it, PID-checked,
  because it could not finish by the handover.
- **Not fixed by this option.**
  - The `WILD` at ROM `ppTask` +0xc2 (a byte store through the `pp_sig_cnt_ptr` array plus an index:
    the stored byte is X | ESC) remains in npB. It does not make ppTask leaky.
  - The timer-table dispatch sites stay void (smeared non-function atoms in `g_timer_info` /
    `g_pp_timer_info`), as in steps 1 and 2.
  - The remaining FESC groups are step 1's: the IPC-handler stores (100, now first seen elsewhere because
    libmesh is outside the scope), `indirect-ext-content` sites and the registration tables. Step 3 owns
    them.

**Proposal.** Run step 3 (or a step-2 rerun) with `--rom-elf --rom-bound --rom-init --rom-lui-flow`
stacked on step 1, once this option is reviewed. A full-scope run with the option (npD,
libmesh included) was stopped unfinished at global pass 5 after 1 h 30 min and about 32 GB, to free the host
before the handover; it gives no numbers. The full-scope effect is still to be measured.

## Reproduce

```sh
# controls (riscv32-esp-elf binutils on PATH)
MUTANTS=1 ROM_ELF=$ESP_ROM_ELFS/esp32c3_rev3_rom.elf ROM_BOUND=rom_bound_wifi.txt rompp/controls-rompp.sh
# scoped runs (large-memory host, nice 15, ulimit -v, oom_score_adj 1000), from a directory holding in/ and objs/ (see run-scoped.sh):
VLIM=20000000 rompp/run-scoped.sh npB "libnet80211 libpp" --rom-lui-flow
# npC: the same script with the three ROM options (--rom-elf, --rom-bound, --rom-init) removed (step 1's configuration)
rompp/report.sh npB > npB-report.txt
```
