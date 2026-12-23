<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ptsto.py interface log

The vap lane (claude/n80-pointsto) owns `ptsto.py`. The node lane (claude/n80-pt-node) and the
eb/TX-descriptor lane (claude/n80-pt-eb) branch from it. Any change to the command line, the output
format or the soundness assumptions is listed here, newest first, so they can rebase.

## claude/pt-wpafuncs: two opt-in options, cb-tables data

See `stack/README.md`, steps 19-20, and `stack/wpafuncs/README.md`. Without the options the output is unchanged.

- `stack/cb_tables.json`: all 28 `wpa_funcs` slots (21 new ext entries; slot 64 NULL).
- `--ind-multi-ext` (with `--fnptr` and `--ext-table`): an indirect call or tail call whose target holds only the
  addresses of two or more undefined symbols, each with an ext-table entry of kind `call` (NULL allowed), applies each
  entry to the same caller state and joins the states after the calls (registers and frame slots, an absent entry
  reading X; the stack-escape flag by or). Before, such a target was unresolved (every argument escaped). A function
  atom among the targets, any other atom, or an untabled or non-`call` external keeps the old rule. The stackuse
  resolution of the site is TOP (unchanged, conservative). Output: `## MULTIEXT N` and `MULTIEXT site names`.
  Control `stack/c_mext.S` (7 cases, 3 mutants).
- `--ptr-ne-refine`: on the not-equal edge of `beq`/`bne p, q` (bne taken, beq not taken), when q holds exactly one
  atom `('G', sym, k)` with an integer k and sym not a pseudo-global (`@...`), that atom is removed from p if p holds
  others. Output: `## PTRNE N` and `PTRNE site p= q= removed=`. Control `stack/c_pne.S` (3 cases, 2 mutants).
  Review 96 added a fail-closed guard. The option refuses to run on duplicate member basenames, repeated section
  names in one member, or a global defined by two members. Only `member:section` keys of analysed members that
  define no ROM linker-script or `--rom-bound` name are refined. Controls `stack/c_pn96.S` and `stack/c_mx96.S`
  were added, with mutants `pne-heap-q`, `mext-escst-all` and `pne-no-premise`.

## claude/pt-maclist (MAC-info list elements): one opt-in option, two diagnostics, cb-tables data

Branched from claude/pt-stack's step-17 tip (dbf2be94). See `stack/README.md`, "Step 18". Without the option the
output is unchanged (the diagnostics only print under `PTSTO_DEBUG`).

- `--range-copies-heap` (needs `--range-copies`): a block copy of a known or bounded length into a tracked heap
  type at a known offset (no `--layout`, `--stride` or sub-range) writes only the words at byte keys
  `o-3 .. o+n-1`, with no smear. Before, it reached every word of the type and its smear. Output: `## RCHEAP N`
  plus one `RCHEAP site length` line per call site. Control `stack/c_hcopy.S` (4 cases, 2 mutants) in
  `stack/controls-stack.sh`.
- `PTSTO_DEBUG=fm:SUBSTR` (`FM-SITE` lines) and `PTSTO_DEBUG=val:SUBSTR` (`VAL-SITE` lines: the first memory word,
  smear, `PARAM`, `PIND` or `RET` to receive a tracked atom of a type containing SUBSTR).
- `stack/cb_tables.json`: `wpa_funcs` slot 88 (`wpa_config_done`) and a new `wpa2_funcs` table at `g_ic+440`
  (ROM census `stack/romflow440.txt`).
- Review 88 (shared copy path, so also step 11's `--range-copies` and the frame branch):
  - The copy length comes from the ext entry's `len_args`; built-in `memcpy`/`memmove` keep `a2`. A copy with no
    length argument, such as `strcpy`, has no length and keeps the old rule, and `--copy-bounds` needs a length
    register. This is a soundness fix; the C3 pass-1 output is byte-identical before and after it.
  - `--range-copies-heap` also requires `0 <= o` and `o + n <=` the type's smallest constant allocation size
    (`HSIZE`, monotone).
  - `RCHEAP` lines now read `site len N off O size S`.
  - Controls: `stack/c_r88.S` and `stack/c_r88g.S`. Mutants: `hcopy-no-lowpad`, `hcopy-any-len`, `hcopy-no-size`.
- `stack/cb_tables.json`: `wpa_funcs` slots 12 (`wpa_sta_connected_cb`) and 0 (`wpa_attach`), pt-getie's entries, committed here.

## claude/pt-stack (stack-address escape refinement): one opt-in option, one shared-path fix

Branched from claude/pt-index (8cc7400c, which holds pt-channels and pt-index). Everything except the shared-path fix
below is behind `--stack-summaries` and marked `pt-stack` in the source. Without the option the output is unchanged
except where that fix applies. Controls: `stack/controls-stack.sh` (`stack/c_stack.S`, `c_cb.S`, `c_osi.S`, `c_tmr.S`, `c_ecopy.S`), 118 checks and 38 mutants;
`controls/run.sh`, `node/controls/run.sh`, `eb/controls-eb.sh`, `types/controls-types.sh`, `ext/run.sh`,
`index/controls-index.sh` and `controls-chan/run.sh` pass as before.

- `--stack-summaries` (`stackuse.py`). Before this, a caller's stack address in a0-a7 handed to any analysed callee
  escaped the frame's contents (`stack-escape`). It also marked the frame escaped for the rest of the path, so every
  later spill escaped too (`spill-to-escaped-stack`; e.g. `hostap_input+0x64`, `&g_ic`). Now, before the fixpoint,
  `stackuse.summarize` computes for every analysed function and argument register what the function, and
  everything it calls, does with the pointer that register holds at entry:
  - the byte ranges it may load (`reads`) and store (`writes`), relative to the pointer;
  - `retain`: the pointer may outlive the call or reach code the summary does not see. That covers a store
    anywhere but the function's own frame, an indirect call or tail jump, an external that the ext table does
    not list or lists as retain, wdeep or xfer, an unknown external without a table, a callee without a body,
    and a spill into a frame whose address leaves the function;
  - `ret`: the registers (a0, a1) it may come back in.
  Externals use pt-arity's table (`--ext-table`): `nargs`, the write ranges, `cesc` (read extent unknown),
  `kind` copy/zero with a constant length from `len_args`, and `ret` derived. Without a table they use the
  built-in COPY/ZERO/CHARW/NOESC sets, and every other name retains. The analysis is flow-sensitive within a
  function, tracking registers and its own sp-relative slots. Across the call graph it is a fixpoint from the
  empty summary. Any instruction it does not model keeps a pointer at an unknown offset, and any use it does not
  understand is a retain.
  A returned pointer flows on only where the caller may read the register: a backward a0/a1 liveness pass, in
  which every call, tail call and indirect jump reads a0-a7 and only plain register writes and calls kill.
  At a direct call (or one `--fnptr`/`--channels` resolved exactly) to analysed callees, the caller uses the
  summaries only if all of these hold: every callee has a body; no summary for a register holding a stack
  address retains; every range is known; every stack address that a callee dereferences or returns has a
  known offset; and every range lies below the caller's entry sp. A register whose summary is empty (no reads,
  writes or returns: e.g. a stale a1) is ignored whatever its offset. Then:
  - each frame slot that a read range overlaps escapes (`stack-read:CALLEE`). If such a slot holds a stack
    address, the old rule applies;
  - each word a write range overlaps joins X | ESC. It is added if absent, because a never-stored slot reads X.
    The callee's own analysis sees the pointer as X (unchanged), so what it stores there is X or has already
    escaped;
  - for `ret`, each returned register that is live after the call also gets `('S', None)`, so the existing
    stack rules see whatever the caller does with the result. A tail call adds nothing: its return leaves the
    function, as `nost` does for `ret`;
  - the frame is not marked escaped.
  In every other case the old rule applies: the indirect or unresolved targets, `--indirect-ext`, unknown
  offsets, retain, unknown ranges, ranges at or above the entry sp, and callees without bodies.
  Each such call site prints `STACK site callees refined:reads=..:writes=..[:ret]` or `fallback:REASON`.
  With the option, two external paths are refined the same way:
  - a table `write` range at a known frame offset joins only the words it covers (before: every slot, and the
    frame escaped for `wval: ptr`). These sites print `refined-ext`;
  - a constant-length memcpy into the frame puts the copied content into the words it covers instead of
    escaping it (`refined-copy`).
- Step 2 (second commit on this lane; ruling 2026-12-21: A-RET32 is not an assumption, only a fact checked per
  call site). `--diag-stack-a1-noret` (step 1's diagnostic) is removed.
  - Liveness per call site. A returned stack address reaches a0/a1 only where that register may be read before
    it is written. A call now reads only what its callee may read: `USE` (entry liveness for the callee's own
    use) plus `PASS & live-out` (registers that may reach one of its returns unwritten). Both are computed per
    function, transitively, in the summary fixpoint (`stackuse.Summaries`). For externals they come from the ext
    table's `nargs`, with every register passing through; untabled externals, bodiless functions and unresolved
    indirect calls read a0-a7.
  - Indirect calls inside summaries. With `--fnptr` or `--channels`, ptsto reports what each indirect call site
    resolved to (`ires_note` -> `Summaries.note_indirect`):
    - function atoms: those functions' summaries and liveness;
    - one external: its table entry;
    - an OS-adapter slot: its arity; kept unless every slot is in `OSI_QUIET`;
    - anything else: `TOP`, the old rule.
    A site not reached yet calls nothing. A summary change bumps the `('SU',)` dependency, which reruns every
    function that read a summary or a liveness result. Without either option, every indirect call is `TOP`.
  - `--stack-ires FILE`: reads seeds (if the file exists) and writes the resolutions at the end, keyed by member,
    function, function address and site. A seed is a value the site already reached, so seeding is sound. It
    removes the pass-1 optimism for sites in functions analysed later in the same pass.
- Step 3, after merging claude/pt-recheck (52b97b7d, which holds pt-ppbases' load_rom addend fix):
  - An OS-adapter slot in a summary now retains only its declared arguments (arity from `--osi-arity`; 8 for a
    variadic or unknown slot). Before, any slot outside `OSI_QUIET` retained all eight registers. A stale a1 at
    `_free` (arity 1) was what kept `ic_ebuf_recycle_rx` at `hostap_input+0x532` a fallback once
    `pp_wdev_funcs` resolved.
  - The `pp_wdev_funcs` table's escape at `lmacDiscardAgedMSDU` was the addend bug, not pass-1 ordering. The
    controls cover the ordering case (CASE 16/17).
- Step 4 (all opt-in except the `zext.b` line, which is under pt-index's `--index`):
  - `--cb-tables FILE` (cb-tables/1; needs `--fnptr` and `--ext-table`): callback tables registered from outside.
    - A holder word (`SYM:OFF`) loads as `NULL | ('G', '@cb:NAME', 0)`.
    - The pseudo-global's census-listed slots hold `('G', FN, 0)` for an undefined ESP-IDF function `FN`, so a
      call through one is a call to that external. Other slots read X.
    - The file's `ext` entries join the ext table, and must not duplicate it.
    - `setGM` voids a table when a holder word is stored by a function not in its `writers` list with a value
      other than NULL. SMEAR and an escaped holder global still apply.
    - New output line: `CBTABLE name holder applied|void:written by SITE`.
    - C3 file: `stack/cb_tables.json` (`g_ic+436` -> `struct wpa_funcs`, slot 48 `wpa_ap_rx_eapol`, with its
      provenance).
  - `--osi-tail`: a `jr` whose target holds only OS-adapter slot atoms is that adapter call followed by the
    return. Before, it was an unresolved indirect tail call.
  - `--index`: `zext.b rd, rs` is `andi rd, rs, 255` (0..255). Before, it fell to the generic transfer (X).
- Step 5:
  - `--osi-timer-extent`: for `_timer_setfn`, `_timer_arm`, `_timer_disarm`, `_timer_done` and `_timer_arm_us`,
    a0 (the ETSTimer) is not retained.
    - Its 20 bytes take X: an `EXTW` write `off 0 width 20`, with setFM/setGM or smear, and zblock.
    - `_timer_setfn`'s callback and argument escape (`osi-timer-cb:_timer_setfn`); the other arguments are scalars.
    - Basis: ESP-IDF `esp_timer/src/ets_timer_legacy.c`, behind the C3 adapter wrappers.
  - `--index`: a block copy from a global at an element set copies only the words its elements cover. Before,
    it copied every word of the global.
  - Soundness fix (with `--fnptr`): a block copy from an escaped global (GESC) carries X | ESC, as `loadfield`
    already does.
  - `--stack-subword-scalar` (with `--stack-summaries`): a callee's byte or halfword loads are not frame reads,
    as the main loop treats sub-word loads as X.
- Step 6 (ruling 2026-12-22: sub-word scalars only with a byte-assembly guard):
  - `--subword-store-scalar`: an `sb`/`sh` writes X, except in functions where a right shift has a possible
    pointer as its source (`SHIFTPTR`). The function reruns at once when its guard fires.
    - A `srli/srai r,k` whose source r was set by `slli r,_,k` in the same straight-line run (`zext_pair`) is
      an extension of r's low bits and does not trip the guard.
    - New output: `## SUBWORD` and `SUBWGUARD fn+0xaddr`.
  - `--stack-subword-scalar` guard: a dropped sub-word load through a parameter tags its result `('B', i)`. A
    tag that is combined (an ALU op other than andi/zext), stored, passed to a call or returned
    (call: a0-a7; return: a0/a1) restores the dropped reads.
- Step 7:
  - Shared soundness fix, the byte-copy guard (ruling 2026-12-22). A sub-word load adds `('BL', fid, site)`.
    `LOADC` holds the pointer atoms the loaded byte's words may hold (the whole object at an unknown offset).
    An `sb`/`sh` of a tagged value is a block copy of that content: smear, frame join, or
    `bytecopy-to-untracked` / `bytecopy-to-stack`. Tags pass through moves, `andi`/`zext`, and `--index` edge
    narrowing (`nobl` strips them inside `idx_op`/`cbr_refine`).
  - `--scalar-objects FILE` (scalar-objects/1): census-backed pointer-free ranges of globals.
    - Loads inside a range read X.
    - Block copies whose extent lies inside a range copy X. The extent is the constant length; or, under
      `--index`, the length's range; or the rest of the section when the length is unknown.
    - Byte loads inside a range carry no content.
    - An exact-offset write by an unlisted function, through a base that can only be the object, voids the claim.
      Unknown-offset or aliased writes are counted.
    - New output line: `SCALAROBJ`.
    - `writers_sha256` lists writers by hash.
- Step 8:
  - `--scalar-objects`: `setGM` into a claimed range stores X, so nothing escapes through an escaped claimed
    object. A smear into a wholly claimed object is X.
  - `--scalar-rodata-strings`: mergeable string sections (AMS) without relocations are claimed objects with no
    writers. Output: one `SCALAROBJ @rodata-str` line (sections, void ones, aliased writes).
- Step 9:
  - `--ret-uses FILE` (ret-uses/1): an entry whose outside callers, by a source census, only test its result
    against NULL (`null-test`) does not escape its return while its address has not escaped (`FNADDR`, now
    recorded for entry points too).
  - cb-tables/1 `smear_census`: a holder load skips the holder object's smear (unknown-offset writes the census
    covers). An escaped holder object still adds X | ESC.
  - `stack/cb_tables.json` slot 60 (`wpa_parse_wpa_ie_wrapper`, interface-only ext entry).
  - `stack/scalar_objects.json` excludes [1052, 1140) (held rows from the order-independent globflow re-run).
- Step 10: cb-tables/1 `null_in_default_config` with `disabled_writers`. A holder whose only non-NULL writers are
  reachable only under a non-default Kconfig option (by a ruling) loads NULL. `stack/cb_tables.json` adds
  `wapi_funcs` (`g_ic+628`). `stack/scalar_objects.json` is back to `[0, 1484)` (the held rows were verified
  privately; coordinator, 2026-12-22).
- Step 11:
  - `--range-copies`: a block copy of a constant (or `--index`-bounded) length into a global at a known offset or
    element set writes the overlapping words (`setGM` on each key `o-3 .. o+n-1`) instead of smearing the object.
  - Diagnostics `PTSTO_DEBUG=smear:SUBSTR` and `gunk:SUBSTR` print the sites that smear a global, or that turn a
    global address into an unknown-offset one.
- Step 12:
  - `--cb-tables` C3 file: the `wps_funcs` table (holder `g_ic+444`, writer `wifi_set_wps_cb_process`; slot 0
    `wps_parse_scan_result` reads its argument only).
  - `--osi-event-copy`: the adapter `_event_post` copies `size` bytes of its data argument; a frame argument with
    a bounded size escapes only the overlapping frame words.
  - Diagnostic `PTSTO_DEBUG=gleak:SUBSTR:OFF` prints the sites that store a global's address `SUBSTR+OFF`.
- Step 13: `--osi-event-copy` in the stack summaries. `_event_post`'s data argument is read over
  `[data, data + size)` instead of retained; a size that is a parameter becomes a `vreads` entry (offset, j), whose
  length each caller supplies as its argument j.
- Step 14:
  - `--bytecopy-offsets`: a byte-copy-guarded sub-word store at a known offset writes the overlapping words
    instead of smearing the object.
  - `--coa-arity FILE` (`osi_arity.py IDF_PATH --coex`): `g_coa_funcs_p` is an adapter table like
    `g_osi_funcs_p` (slots at offset + 0x10000).
- Step 15: `--copy-bounds FILE` (copy-bounds/1): a reviewed per-site bound on a block copy's length, used by
  `--range-copies`; each run reports every entry as used or unused. C3 file: `stack/copy_bounds.json`
  (`scan_profile_check+0x644`, at most 13).
- Fix (shared): `osi_arity.py` parses slots with callback parameters (slots 456 `_coex_schm_register_cb`,
  2 arguments, and 460 `_coex_register_start_cb`); both are in `OSI_RETAIN`. Control `stack/controls-osiarity.sh`.
- Step 16: `--ind-arity FILE` (ind-arity/1): a reviewed callee type at an indirect call passes only its first n
  argument registers (ptsto and stackuse.py); each run reports every entry as used or unused. C3 files:
  `stack/ind_arity.json` (`coex_schm_change_phase+0x126`, 1) and `cb_tables.json`'s two coex-scheme holders
  (NULL in the default configuration).
- Step 17 (data): `ind_arity.json` covers the libpp rate-control calls through `+116` (one argument);
  `cb_tables.json` declares `wpa_funcs` slot 28 (`hostap_init`, untracked result).
- `PTSTO_DEBUG=stackuse` prints the summary fixpoint's progress.
- Fix (shared path, not opt-in): before, a block copy (`kind: copy`, memcpy/memmove/strcpy) into the caller's own
  frame escaped the content and left the slots unchanged. A later load of a slot that was never stored then
  read X without the copied pointers (unsound; `stack/c_stack.S` CASE=7 shows the missing writer). Now the copied
  words hold the content, at a known offset and length. Otherwise every slot gets it and the frame counts as
  escaped. Likewise, an `xfer` into the frame of content that holds pointers now escapes that content and marks
  the frame escaped (before, only existing slots got it). Both fixes only add values.
- Gaps found and not changed, as they predate this lane and apply with or without the option:
  - a stack address passed in a stack argument slot (a 9th or later argument) is not seen by `stk` (`ARGS`
    only);
  - a callee's loads from its caller's outgoing-argument area read the default X.
  No C3 function was checked for either.
- pt-getie (claude/pt-getie, on step 16; `stack/RETM.md`), two opt-in additions marked `pt-getie` in the source:
  - `--null-edges`: on the zero edge of `beqz`/`bnez r`, r is exactly `{C 0}` (pointer atoms dropped; byte tags
    kept);
  - `--ret-uses` use `read-bytes` {max: N} (needs `--fnptr --exact-ret`): the outside callers only read
    `[p, p + N)` of the returned a0. The contents of the overlapping words escape (`ret-read-content`), p does
    not. a1 escapes as before, and the claim is void once the function's address escapes. C3 entry:
    `esp_wifi_sta_get_ie`, 257.

  - follow-up, both `--index` add transfers: `--null-index` (a scalar base plus a bounded index stays an exact R
    below 0x1000, so A-NULL applies, instead of X) and `--const-add` (a pointer set plus an exact constant is
    shifted, as `addi` does, instead of an unknown offset plus X).

  Review 82 fix: a `--layout` sub-object view escapes its whole base's contents.

  Review 83: `--const-add` keeps a shifted offset only inside its object (`GSIZE`, or a fixed `--alloc` size), and
  otherwise falls back; each run prints a `## CONSTADD` summary.

  - follow-up 7: `--queue-items FILE` (queue-items/1): at a reviewed OS-adapter queue-send site the adapter copies
    `size` bytes of the item and keeps nothing (out arguments receive a scalar); ptsto and the stack summaries. C3
    file `stack/queue_items.json` (`pp_post+0x7e`, 8 bytes). Control `stack/c_queue.S`.
  - follow-up 6: `--bl-arith-clears`: an `addi` of a non-zero constant drops the byte-copy tag (BL) of a loaded
    sub-word value (a counter increment is not a block copy). Control `stack/c_blarith.S`.
  - follow-up 5: `--event-types FILE` (event-types/1, with `--stack-summaries`): a frame payload that the event-post
    wrapper reads for a declared pointer-free event id (constant id, size within the type) does not escape its
    contents. C3 file `stack/event_types.json` (WIFI_EVENT_STA_CONNECTED, 48 bytes).
  - follow-up 2 (stackuse.py and ptsto.py, all with `--stack-summaries`):
    - `--a1-live` (with `--exact-ret`): A-RET32 as a checked fact. Interprocedural a1 liveness at returns, X for a
      dead a1 after calls, and no PARAM binding of a register that is dead into the callee.
    - `--su-quiet-frame`: an own-frame address handed to an `OSI_QUIET` slot, or word-stored at a known own-frame
      offset, does not leak the frame (wifi_log's va_list).
    - `--su-copy-bounds` (with `--copy-bounds`): the summaries use the reviewed copy bounds. C3 entry
      `ieee80211_phy_mode_show+0x3a`, 6.

  Controls: `stack/controls-retm.sh` (`stack/c_retm.S`, `c_nidx.S`, `c_cadd.S`, `c_r83.S`, `c_r83b.S`, `c_a1.S`,
  `c_qf.S`, `c_r86.S`, `c_evtype.S`, `c_blarith.S`, `c_r95.S`, `c_queue.S`, `c_qframe.S`, `c_qparam.S`, `c_qparam3.S`,
  `c_qmore.S`), 138 checks and 54 mutants. Review 100: `--queue-items` makes the frame escape when an own-frame address
  lies inside the item; `queue_items.json` gains `pp_post+0x10a`. Review 86: the `--a1-live` re-scan of functions whose liveness
  changed (`la_dirty`), the `note_indirect` version order, and seeded `--stack-ires` targets forced.
  `stack/controls-stack.sh` passes unchanged.
## claude/pt-ppbases (libpp bases the model could not track): one shared-path fix, four opt-in options

Branched from claude/pt-index (8cc7400c). Sibling claude/pt-stack (stack rule) changes the stack/escape path; nothing
here touches it (`stack-escape`, `spill-to-escaped-stack` and the frame model are unchanged). Every change is marked
`pt-ppbases` in the source. Controls: `ppbases/controls-ppbases.sh` (`c_pp.S`, `rom_mini.S`, `rom_mini.ld`; 37 checks,
`MUTANTS=1` adds three mutants that must fail). `controls/run.sh`, `node/controls/run.sh`, `eb/controls-eb.sh`,
`types/controls-types.sh`, `ext/run.sh`, `index/controls-index.sh` and `controls-chan/run.sh` pass unchanged.

- **Fix (shared path, not opt-in): `load_rom`'s synthesised relocation addend.** For a ROM load or store
  `lw/sw rX, imm(rB)` with `rB` from `lui`, the relocation named `NAME + (k - imm)` (k: the address's offset in the
  named object). Since stage 0e the main loop takes symbol+addend as the address and drops the displayed
  immediate, so every such ROM access went to `NAME + k - imm`: `lw a4,-1688(a5)` in a ROM body read `pTxRx+0x698`,
  a word nothing stores, i.e. X; and ROM stores to named DRAM globals were recorded at the wrong offset (a writer
  census of the real field missed them). The addend is now k. It changes every `--rom-elf` run. Control: `rom_set`
  in `rom_mini.S` writes `p_set+0` (not `+0x698`); mutant 1 restores the old addend and fails.
- `--rom-init` (needs `--rom-elf` and `--zero-init`): what the mask ROM leaves in ROM data at application start.
  - A never-stored word of a ROM data name (linker scripts, ROM symbol table) that lies in a range the ROM reset
    code zeroes reads 0 (ZBLOCK applies as for `.bss`). The ranges are read from the ROM ELF: the reset code's clear
    loop (`_init` → `clearloop`) walks the table between `_bss_start` and `_bss_end` (entries start, end, 0); rev3
    has 20 non-empty ranges, including the libpp interface cells 0x3fcdf870..0x3fcdf96c (`pTxRx`, `wDevCtrl_ptr`,
    `lmacConfMib_ptr`, `g_eb_list_desc_ptr`, `our_tx_eb`, `pp_wdev_funcs`, ...).
  - A linker-script name in the ROM's read-only data (0x3ff00000..0x3ff40000) holds the word the mask ROM holds:
    NULL, the ROM data object it points to (by the ROM's own names, e.g. `our_instances_ptr` → `our_instances`), or
    else X. ROM bodies' absolute loads of those addresses map to the same names.
  - Assumption **A-ROMBSS** (needs a ruling): nothing writes the cleared ranges between the ROM reset code and the
    first application store. Evidence: ESP-IDF v6.1.1's 2nd-stage bootloader segments end below 0x3fcdc710
    (`bootloader.memory.ld.in`), the application's static DRAM ends at 0x3fcce710 (`memory.ld.in`), and the heap
    excludes `[ets_rom_layout_p->dram0_rtos_reserved_start, 0x3fce0000)` (`memory_layout_utils.c`; rev3 value
    0x3fcdf060); every chip reset, including `esp_restart` and deep-sleep wake, runs the ROM reset code again.
- `--data-zero` (needs `--zero-init`): pt-channels' `zero_word` without `--channels`: a never-stored, unrelocated
  word of an analysed member's initialised data whose bytes are 0 reads NULL (e.g. the RX/TX queue words of
  `TxRxCxt` before `pp_attach` links them). With `--channels` nothing changes (channels.py already does this).
- `--count-loops` (needs `--index`): `for (r = c; r != K; r++)` compiled as a do-while ending in `bne r, K, H`.
  When the structural check passes (r callee-saved; the only write of r in [H, B] is one `addi r, r, 1`; no other
  backward branch or jump and no indirect `jr` in [H, B]; every branch into (H, B] comes from inside) and r is in
  [0, K-1] on every edge into H from outside the loop, r is clamped to [0, K-1] in the joined state at H. Before,
  the back-edge widening took r to 0..15/255/4095 and the `bne` could not trim it (e.g. `pp_attach`'s loop over the
  four-iteration initialisation loop, whose store then addressed NULL + 0x320 + 4i past the no-access page). New output line:
  `CLOOP fn+0xaddr reg K`. Mutant 2 (every loop accepted) fails four checks.
- `--ctz-range` (needs `--index`): a direct call to `__ctzsi2` returns {0..31, 0xffffffff}: the archives' calls
  bind to the ROM body (`esp32c3.rom.libgcc.ld` sets `__ctzsi2 = 0x400007a8`, the ROM jump-table stub, a single `j`
  to the body; 0x40053020 is the rev3 body behind it: `neg`/`and` isolate the lowest set bit, `__clz_tab` lookup plus
  the shift count minus 1, so 0 gives -1), read by hand. The body makes no stores; its one memory access is a read of
  ROM `__clz_tab` (read-only data, no pointers). Used by `ppProcTxCallback`'s callback-table index. Before, X.
  Review 67 approved the reading; its negative control `f_ctzlo` (`ppbases/README.md`, "Controls") catches a model that drops -1.
- `PTSTO_DEBUG` and the output format are otherwise unchanged; `--rom-init` prints `# rom-init: N zeroed ranges,
  M read-only names` and one `# rom-init RO` line per name on stderr.

## claude/pt-index (indexed global tables): additions, all opt-in

Branched from claude/pt-types (4773341c). Every change is behind `--index` and marked `pt-index` in the source;
without it the output is unchanged (`controls/run.sh`, `node/controls/run.sh`, `eb/controls-eb.sh`,
`types/controls-types.sh` and `ext/run.sh` pass as before). Sibling claude/pt-channels changes other paths
(OS-adapter channels); nothing here touches them. Controls: `index/controls-index.sh` (`index/c_idx.S`).

- `--index`: a scalar range atom `('R', lo, hi, step)` (an unsigned 32-bit value with lo <= v <= hi and v = lo
  mod step, no wrap; or, with hi None, only v = lo mod a power-of-two step). Every path that does not know R
  treats it as X, so R never stands for a tracked object. Sources and transfers:
  - `lbu`/`lhu` load a value below 256/65536 (a byte cannot hold a pointer);
  - `andi` with a mask 0..0xfff gives 0..mask (below 0x1000: no object address, A-NULL);
  - `slli`, `srli`, `mul` by a constant and `add` of two ranges (only on operands without pointer atoms);
  - under `--index` a constant (or the allocation NULL) moved by `addi` is the exact value as an R (before: X, or
    `('C', 0)` for NULL plus a small offset); an R below 0x1000 is a no-access address like such a constant
    (`isnull`, A-NULL), so loads and stores through NULL plus an offset still read and write nothing;
  - branch guards narrow the compared register on each edge (`bltu/bgeu/bgtu/bleu` and the zero forms against a
    constant; signed compares only for values known non-negative; `bne`/`beq` trim a range's end). An upper bound
    below 0x1000 also drops pointer atoms on that edge (an object address is never below 0x1000, A-NULL), so a
    guarded index parameter that also carries X | ESC becomes a range;
  - joins hull ranges; a bound that grows snaps to 15/255/4095/65535/2**32-1 at back edges and in
    interprocedural joins (termination); forward edges inside a function do not widen, so a guard's narrowing
    survives the next join. The join cache keys on that flag.
- `--index`, element offsets: a global atom plus a pointer-free index is `('G', sec, ('E', lo, hi, step))`, the
  offsets lo, lo+step, ..., hi, instead of the unknown offset. A load reads each element's word (stored, initial
  R_RISCV_32, zero default, else X, plus the smear); a `sw` is a weak update of each element; WRITE/GWRITE records
  keep the set (`off=E<lo>..<hi>/<step>` in GFIELD output; a field matches when an element overlaps it). A range
  is kept inside the object (the section), the assumption the unknown-offset atom already makes; more than 512
  offsets fall back to the unknown offset (work bound). Heap (`T`) atoms plus an index keep the old transfer.
- `--index`, join blocks: an `add` that is the first instruction of a join block is evaluated on each incoming
  edge's state and the results joined (ieee80211_crypto_decap's `.L36` gets base and index in a5/a4 on one edge
  and a4/a5 on the other; the joined state alone would pair base with base). The edge states are kept per
  function run (`EDG`); the entry state counts as an edge.
- `--index`, bottom: an operand of andi/slli/srli/mul/add with no value yet (not reached in this pass) gives no
  value; before, the generic transfer gave X, which then stayed in the fixpoint. So a one-pass snapshot with
  `--index` reaches less code than one without it: compare fixpoints, or several passes, not single passes.
- `--gtable SYM:OFF:STRIDE:N` (anchor-aware): a table of N elements of STRIDE bytes at SYM+OFF (C3:
  `g_ic:320:4:25`, the key table, from the `idx <= 24` guards of ieee80211_get_key/set_key/clear_ic_key). A
  range that starts in element 0 and that the guards bound inside the table is `bounded` (no assumption). One
  that the guards do not bound inside the object (e.g. a byte index, 0..255) stays inside the table only under
  A-TIDX (an index used to address a table lies inside it); otherwise it is clipped to the object.
- `--tidx-sites none|FILE|all`: A-TIDX only at the listed `FN+0xADDR` sites (the `add` that forms the address).
  The default is `none` (ruling 2026-12-21, "A-TIDX": not a bare premise). `all` is a DIAGNOSTIC mode and prints a
  `## DIAGNOSTIC --tidx-sites all` line. A FILE lists the sites whose own proof keeps the index inside the table.
  Every table site prints `TIDX site table bounded|applied|refused`.
- Coexistence with claude/pt-channels (merged into this lane at 654bb3da):
  - `--index` works with either function-pointer model, `--channels` or `--fnptr`;
  - the element-set load also applies channels' `zero_word` (a zero, unrelocated `.data` word reads NULL) to
    each element;
  - `channels.py` writes a channel message into a global at an element-set offset as an unknown-offset write
    (two lines, marked `pt-index`);
  - `index/controls-index.sh` repeats the table checks under `--channels`.

## claude/pt-channels (step 3 of the unblock plan): channels, resolved calls, entry list, contexts

Coexistence with pt-types (merged at 4773341c): `--channels` and pt-types' `--fnptr` are alternative
function-pointer models (both resolve indirect calls through function atoms, seed data words and use a
closed entry list) and are refused together. pt-types' other options (`--exact-ret`, `--auto-alloc`,
`--zero-init`, `--copy-exact`, `--merge-writes`, `--asub-sites`) combine with `--channels`. For pt-index:
channels.py reads FM/GM/SMEAR through the namespace passed at construction; element-level indexing that
keeps those maps' shape needs no change here. The largest remaining source of leaky functions under
`--channels` is indexed tables: ieee80211_timer_do_process (a 28-entry `{u8 id; fn}` table at
ieee80211_timer.o .LANCHOR36, stride 8, indexed by the message id) and pp_timer_do_process. A load at an
unknown offset of a global returns every word of it plus X, so the call is unresolved and the 40
handlers' addresses (passed on as arguments) leak. Element-level indexing that drops that X makes those
calls resolve, and channels.py's resolution then applies unchanged.

Coordination note for claude/pt-arity and claude/pt-types: everything here is opt-in (`--channels`,
`--entry-list`, `--contexts-out`) and lives in `channels.py` and `entries.py`. `ptsto.py` gains only
hook lines, each marked `pt-channels`: the OS-adapter branch asks `CHN.osi_call` first and skips the
argument registers it handled (the OSI_RETAIN/OSI_NOWRITE tables and the `extern:` branch are
untouched, so an arity/retain table can replace them); `do_call` records call edges; the two indirect
call sites ask `CHN.resolve`; `loadfield`, `esc_add`, `setRET` and the store path have one hook each;
`entry_ext` reads `--entry-list`. With `--channels` the OS-adapter slots `_queue_create`,
`_wifi_create_queue`, `_queue_send*`, `_queue_recv`, `_timer_setfn`, `_task_create*`, `_set_isr` and
`_event_post` belong to channels.py; an arity table should leave those eight to it (or keep their
argument counts only).

New options:
- `--channels`: queue handles are atoms `('Q', site)` (`('QB', site)` for `_wifi_create_queue`'s box,
  whose word +0 is the handle); send copies the item's words into the channel of each handle; receive
  writes them back (with X and ESC). A timer, task or ISR callback's argument binds to the callback's
  a0 (contexts `esp_timer`, `('task', fn)`, `isr`). Event data is copied: its words escape
  (`event-copy`), the pointer does not. jalr/jr through function atoms call exactly those functions;
  any other target is unresolved: its arguments escape through pt-arity's `indirect-ext` (with
  `--channels`, "may be outside" means "did not resolve"), and function atoms among them become leaky. PARAM_IND reaches
  only leaky address-taken functions (named by the entry list, an unfollowed relocation, or a function
  atom that reached outside code). R_RISCV_32 data words seed GM, so initialised function-pointer
  tables are followed. Returns of entry and escaped functions escape (`return-to-outside`).
- `--entry-list FILE` (`entries.py`): only these names are external entries, instead of every GLOBAL
  or WEAK function.
- With `--channels`, a never-stored word of initialised data (.data/.sdata/.rodata/.dram*) whose
  initial bytes are 0 and that has no relocation reads NULL instead of X (`zero_word`; the section
  bytes are read from the object). pt-types' `--zero-init` covers .bss; this covers DRAM_ATTR pointer
  variables such as `ptr_beacon_offset_funcs`.
- `--contexts-out FILE`: execution contexts per function, the task-only sets and an evidence chain.
- New output lines: `DELIVER kind site callees`, `CHANNEL site size senders receivers contents`,
  `## FESC`, `## leaky`, `## ONLY`.
- Controls: `controls-chan/run.sh` (including two mutants of channels.py that must fail).

## claude/pt-types (step 2 of the unblock plan): additions, all opt-in

Sibling lanes claude/pt-arity (external arity/retain table) and claude/pt-channels (OS-adapter
channels) change ptsto.py in parallel. Every pt-types change is behind one of the options below and is
marked `pt-types` in the source; with none of them given the output is unchanged (`controls/run.sh` and
`eb/controls-eb.sh` pass as before). Controls: `types/controls-types.sh` (`types/c_fp.S`).

- `--exact-ret`: a direct call to an analysed function returns exactly what the callee's `ret` and
  tail-exit sites hold, a0 and a1 kept apart (RET/RET1), instead of that join plus X. Calls to
  externals, to bodiless functions and unresolved indirect calls keep X (and ESC). This removes the X
  that made `esf_buf_alloc_dynamic`'s own eb an untracked base after `esf_buf_alloc_dynamic_default_handler`
  (which returns 0) and that a1 = X added to every allocation wrapper's result.
- `--auto-alloc`: every OS-adapter allocation call (`ALLOC_SLOTS`: `_malloc`, `_wifi_malloc`, `_wifi_zalloc`,
  `_wifi_calloc`, `_malloc_internal`, `_zalloc_internal`, `_calloc_internal`, the two reallocs) that no
  `--alloc` names is its own tracked type `@FUNCTION+0xADDR` (allocation-site abstraction). Heap containers
  (function tables, queues, BA/reorder state, per-node TX structures) are then tracked objects, so a
  vap/node/eb pointer stored into them is a field write, not an escape. A realloc result is also the old
  block, and the new block holds the old block's contents.
- `--fnptr` (function-pointer and global-escape model):
  - a function address is the G atom of its defining section and offset (`FNKEY`); an indirect call or
    indirect tail jump whose target register holds only function atoms (and NULL, which faults) calls
    exactly those functions, binding their parameters directly;
  - an indirect call whose target holds only the address of one undefined symbol is a direct call to that
    external (COPY/ZERO/NOESC/CHARW, the escape of its arguments, and the sibling arity/retain table apply);
  - an indirect call through an unknown pointer (X) reaches only the functions an unknown pointer can name:
    external entry points (named outside, or escaped: `FN-ESC`) and the ROM bodies whose entry address is a
    word of the ROM ELF's data segments (a ROM table may hold it; other ROM code is outside the closure),
    not every address-taken function. A function address is never hidden in X except by escaping, the same
    invariant ESC gives tracked objects (`xcallable`; PARAM_IND/RET_IND follow it). Function atoms that the
    target also held are bound directly;
  - a `lui` without a relocation is an absolute-address atom `('A', v)` (moved by `addi`); a load or store
    through it inside ROM-visible DRAM is the global `load_rom` names there. ROM bodies keep callee-saved
    bases (e.g. `lui s6,0x3fce0` for `pp_wdev_funcs`) across labels, where load_rom's synthesised
    relocations stop (it resets its lui tracking at every branch target). Elsewhere an `A` base behaves as X,
    as before. Exercised only with `--rom-elf` (no assembled control);
  - an unresolved indirect target may be code outside the model (an application or ESP-IDF callback):
    its arguments and their contents escape (`indirect-unresolved`; before, nothing escaped there), and
    its result includes ESC;
  - initial contents: each R_RISCV_32 data relocation seeds the word it initialises (function tables,
    callback structs); before, a load saw only stored values;
  - an escaped function address makes the function an external entry point (`FN-ESC` under
    `PTSTO_DEBUG=esc|esctype|fnesc`): its parameters become X | ESC from then on;
  - an escaped global (`GESC`: its address reached an external, untracked memory or an unresolved call;
    or code outside the set names it) escapes its stored and initial contents, and later stores into it;
    a load from it also returns X | ESC (outside code may have stored there);
  - what an external entry point returns (a0 and a1) escapes (`return-to-external`; before, nothing
    escaped there), unless every C declaration of it returns `void` or a non-pointer scalar
    (`--entry-refs` third column; assumption A-PROTO: outside callers follow the C declarations, which
    needs a ruling) and its address has not escaped;
  - store-through-untracked also escapes G atoms (function and global addresses), not only T atoms.
- `--entry-refs FILE` (with `--fnptr`; FILE from `types/entry_refs.py IDF_PATH OBJ...`): the closed world.
  Only functions that code outside the analysed archives names (ESP-IDF sources and headers, other
  prebuilt archives' undefined symbols) and `--extern-entry` are external entry points from the start (ROM
  bodies under `--rom-elf` too: ROM code outside the analysed closure does not run); others become entry points only when their
  address escapes. Without it every global or address-taken function is an entry point, as before.
  Globals named by FILE start escaped; so do globals named by `--rom-ld` scripts in a flash-only run (with
  `--rom-elf` or `--rom`, the ROM code that runs is the analysed closure: the eb lane's ROM-closure
  assumption).
- `--asub-sites FILE|all`: A-SUB (an unknown-offset pointer into a `--layout` sub-object, or one moved by a
  known amount, stays in that sub-object) applies only at the arithmetic sites FILE lists (`FN+0xADDR`); at
  every other site the pointer becomes "anywhere in the object". `all` applies it everywhere (the old
  behaviour) but still reports. Each site that needed A-SUB gets an `ASUB site sub applied|refused` line,
  so the ruling's per-site proofs have an exact list. Without the option, A-SUB is applied silently as before.
- `--copy-exact`: a copy of constant length n from a known offset k of a tracked heap object copies only the
  words overlapping [k, k+n) plus the object's smear (as the merged tool already did for globals), and
  X | ESC when the source object has escaped. Before, any copy from a node (a 6-byte MAC copy) carried every
  pointer the node type holds. `--layout` sub-object and `--static-obj` sources keep the old rule.
- `--merge-writes`: one WRITE/GWRITE record per write site, its value atoms joined. By default every distinct
  value set a site stores during the fixpoint is its own record and output line (stringified when recorded,
  for every global store too), so default WRITE counts are (site, value) pairs; with this option, sites.
  Memory, not soundness.
- `PTSTO_JCACHE=N` bounds the join cache (default 400000, as before). The cache keeps every cached pair of
  sets alive; a full run with all pt-types options held 23 GB in pass 2 with the default. Results do not
  depend on it.
- `PTSTO_DEBUG=escsites` prints `ESCSITE type why site` (stderr) for every site where a tracked type entered
  ESC, and `fnesc`/`esc`/`esctype` print `FN-ESC` and `G-ESC` (escaped function addresses and globals).
- `--zero-init`: a never-stored word reads 0 (NULL) instead of X when it belongs to a heap type born only at
  zeroing slots (`_wifi_zalloc`, `_zalloc_internal`, `_calloc_internal`, `_wifi_calloc`; node and vap are) or to a
  `.bss`/`.sbss` global. An object that a block write of unknown bytes may have reached (EXTW, CHARW, COPY,
  memset with a non-zero or unknown value) falls back to X. A load through an allocation's NULL (`('N',)`)
  reads nothing (A-NULL), like a load through `('C', 0)`; before, it read X. With `--fnptr`, an indirect call
  whose target holds only NULL calls nothing.
- Fix (shared path, not opt-in): a ROM body from `load_rom` had no `.jt`, so its first indirect `jr` crashed
  the run (`AttributeError`; every `--rom-elf` run of the merged tool did). `load_rom` now classifies each
  indirect `jr`: a switch dispatch (the target register's last definition is `lw rX,0(rY)` and rY's is an
  `add`) follows the switch tables found in the body (lui+addi addresses in the ROM's read-only data, read
  from the ELF while the words point into the function; rev3 and rev101 each have 4 such dispatches, in
  `ppTask`, `rssi_margin` and `TRC_AMPDU_PER_{UP,DOWN}_THRESHOLD`; with no table found, every instruction of
  the function); every other indirect `jr` (40 of 44, e.g. `ic_ebuf_alloc` through `pp_wdev_funcs`) is an
  indirect tail call, as for archive bodies. Bodies from node/romview.py (`--rom`), which carry neither
  attribute, take both. Archive bodies are unchanged.
- `--diag-no-cascade`: DIAGNOSTIC ONLY, unsound. Loads from untracked memory do not return ESC, so each
  ESCAPE line is a root escape. The output says so; it is never evidence.
- Merged claude/pt-arity (6c666238) into this lane: `--ext-table` applies on the resolved-external path
  too (`--fnptr` table slots naming an external); with `--fnptr`, an unresolved indirect call escapes through
  `indirect-unresolved` and pt-arity's `--indirect-ext` escape is not applied a second time there.

## pt-arity (claude/pt-arity): --ext-table, and four soundness fixes in shared paths

New options:
- `--ext-table FILE` (`ext/ext_table.json`; format in `ext/EXT-TABLE.md`). Every named external is
  modelled by its entry:
  - only `nargs` registers are passed;
  - each argument has the flags retain, cesc, xfer, write/wval, wdeep;
  - the return is void, scalar, untracked, unknown or derived.
  With a table, the built-in NOESC/COPY/ZERO/CHARW sets apply only through an entry's `kind`. A name
  the table lacks escapes all eight registers (`extern-untabled:NAME`). Without the option nothing
  changes, apart from the fixes below.
- `--indirect-ext escape|ignore` (default escape).

New escape reasons: `ext-retain:NAME`, `ext-retain-content:NAME`, `ext-content:NAME`,
`ext-xfer-to-untracked:NAME`, `extern-untabled:NAME`, `extern-content:NAME`, `indirect-ext` and
`indirect-ext-content`. New write kinds: `EXTW:`, `EXTWD:` and `EXTX:` (`ext NAME`, `ext-deep NAME`,
`ext-xfer NAME`).

Soundness fixes in shared code (they only add escapes, writes and returns):
- **Indirect calls.** An indirect `jalr`/`jr` whose target register may hold anything other than
  the address of an analysed function may reach code outside the set. Its arguments and their
  contents escape (`indirect-ext`), and it returns X | ESC. Before this, such a call bound only the
  analysed address-taken functions, so a call through an esp_netif/coex/ROM function-pointer table
  escaped nothing. `--indirect-ext ignore` restores the old behaviour, so the table's effect can be
  measured on its own.
- **Unknown externals.** One that receives a caller stack address escapes the frame's contents
  (`stack-escape`, which before applied only to calls into the set). Its arguments' contents escape
  too (`extern-content:NAME`): a global passed to it is readable by outside code.
- **External tail calls.** A tail jump (`j`) to an external now sets the function's return. Before,
  RET missed the external's X | ESC.
- **smear.** What is smeared into an escaped object escapes with it (as `setFM` already did).

Controls: `ext/run.sh`, which also runs `ext/check_controls.sh` (ext_check.py against the pinned
bodies). `controls/run.sh`, `node/controls/run.sh` and `eb/controls-eb.sh` pass unchanged.

## claude/n80-pt-eb (eb lane): additions, all opt-in except two soundness fixes

New options (nothing changes when they are absent):
- `--alloc TYPE=SLOT:*@FN`: an allocation site of any size, only at OS-adapter calls inside function
  FN (eb: `ebd=344:*@esf_buf_alloc_dynamic`, `ebd=360:*@esf_buf_alloc_dynamic`). It returns the new
  object or NULL (`('C', 0)`), not X.
- `--layout TYPE=SUB@OFF,...`: sub-objects of an allocation (eb: `ebd=eb@0,lld@48,txd@60,buf@96`).
  Arithmetic by an unknown amount gives `('T', 'TYPE.SUB', None)`, "somewhere inside SUB"
  (assumption A-SUB). Escapes cover every sub-object of the allocation.
- `--static-obj TYPE=MEMBER_SUFFIX:SYM:STRIDE`: a static array of objects; offsets are taken modulo the
  stride (eb: `eb5=esf_buf.o:.LANCHOR5:48`, `txd5=esf_buf.o:.LANCHOR6:36` and the named symbols).
- `--rom-elf ELF --rom-bound NAMES`: analyse the mask-ROM bodies of the names the retail link binds to
  ROM, closed under direct calls, instead of their archive copies (`load_rom`; relocations are
  synthesised from jal targets and lui+use pairs named by the ROM linker scripts).
- `--esc-keep-offsets` (assumption A-EXT in eb/README.md): an escaped atom of a --layout or
  --static-obj type keeps its offset instead of becoming "any offset".
- `--writes-out FILE`: every recorded write and ESC as JSON (`eb/ebq.py` queries it).

Changes in shared code paths (they affect every lane; review them):
- Soundness: ESC is closed under field contents (outside code holding an escaped object can load its
  fields), and a known-offset load from an escaped object's field also returns X | ESC.
- A-NULL: a constant address below 0x1000 is in PMP entry 0's no-access region, so a store there writes
  nothing (no escape) and a load reads nothing. NULL plus a small constant stays NULL; any other constant
  after arithmetic is X (before, `addi` left a stale constant).
- Widening: more than WIDEN distinct constants in one set collapse to X (NULL kept). This bounds the
  work in large functions such as mesh_nwk_task_main.
- Controls: `eb/controls-eb.sh` (positives, negatives, escape); `controls/run.sh` still passes.

## 18e17d2d (stage 0c): the base for the node and eb lanes

- Command line: `ptsto.py [--osi-arity FILE] [--alloc TYPE=SLOT:SIZE]... [--field TYPE:OFF:SIZE]...
  [--extern-entry FN]... [--rom-ld FILE]... [--dump FM.json] OBJ...`
  - `--osi-arity` takes the output of `osi_arity.py IDF_PATH`. With it, only a slot's declared
    arguments escape at an OS-adapter call.
  - `--alloc` takes a g_osi_funcs_p slot and a constant `a0` size. Known C3 sites:
    - node: `372:1008` (`_wifi_zalloc`);
    - vap: `372:580`.
- Output (stdout):
  - `## FIELD` header;
  - `WRITE\tmember\tfn+0xaddr\tinsn\toff=\twidth=\tvalue=`;
  - `## ESC ...`;
  - `ESCAPE\twhy\tatoms\tsites`;
  - `WILD\t(...)`.
- `PTSTO_DEBUG=esc` prints the first site of each escape reason to stderr. `PTSTO_DEBUG=slow`
  prints intraprocedural progress. `PTSTO_DEBUG=bumps` prints parameter growth.
- Controls: `controls/run.sh` (sets a and b, `expected.txt`).

## stage 0d (vap lane)

The command line and output format are unchanged. Model changes:
- The `zero` register and `li` immediates are `('C', n)` atoms (small constants). Stores and loads
  through a C base fault and write or read nothing. Fields keep C values, so NULL stores are visible.
- Allocation results are `{('T', type, 0), ('C', 0)}`: the new object, or NULL.
- OS-adapter calls (`--osi-arity`):
  - Arguments escape only for retaining slots (`OSI_RETAIN`: callbacks, tasks, timers' setfn,
    queues, events, NVS blobs). Their contents escape too.
  - Slots not in `OSI_NOWRITE` record `EXTW:` writes (width None) through their pointer arguments.
  - Without `--osi-arity`, every slot is unknown: it writes and retains all eight argument registers.
- Indirect calls bind the shared `PARAM_IND` / `RET_IND` summaries; every address-taken function
  reads `PARAM_IND`.
- An indirect `jr` follows the function's jump table (R_RISCV_32 to its labels). Without a jump
  table it is an indirect tail call.
- `PTSTO_DEBUG=progress` reports functions that take more than 2 s.

## stage 0e (vap lane): anchor-aware globals

- G atoms are `('G', 'member:section', offset)`. `canon()` resolves a global name, a local anchor
  (`.LANCHORn`) or a section symbol to its defining section, so all three spellings of one address
  agree (control set c).
- An `HI20`/`LO12` load or store uses symbol+addend as the address. The displayed immediate, which
  objdump fills with the addend, is not added again. Before this fix it was counted twice.
- New `--gfield SYMBOL:OFF:SIZE` prints `GWRITE` lines, in the same format as `WRITE`, for stores
  and block writes that can overlap that global field.
- `PTSTO_DEBUG=esctype` prints where each tracked type first enters ESC.

## after the node and eb merges (vap lane)

- `--max-passes N` stops after N global passes. It prints a `## NOT CONVERGED` line, and every
  count in that output is a lower bound.
- The merges into the vap lane kept every lane's options. ROM front ends: `--rom`/`--rom-live-ld`
  (node) and `--rom-elf`/`--rom-bound` (eb). Also `--layout`, `--static-obj`,
  `--esc-keep-offsets` (A-EXT: not evidence, by ruling), `--writes-out` and `--trace-args`.
  `gatom` composes the static-object mapping with the anchor-aware `gkey`. Only A-NULL constants
  (0 <= c < 0x1000) fault.

## n80-proofs2: convergence fix (join keeps X canonical)

- **Bug.** The constant and absolute-address widenings in `join` were not monotone. Past WIDEN constants a
  set collapses to {X, NULL}, but a later join with a few constants re-added them, because nothing dropped
  constants from a set that already held X. Then the next collapse removed them again. So a parameter
  or return set fed by the same call sites changed on every pass, its readers stayed dirty, and the
  global loop ran on with ESC stable and no new writes. That is what kept the net80211+pp run D (past
  44 passes) and the libmesh run (past 20 passes) from ever writing their slot and context tables.
- **Fix.** When X is in the joined set, non-NULL constants (`C`) and absolute addresses (`A`) are dropped,
  as the two collapses already do and as `R` atoms already were (pt-index). This only removes atoms
  that X covers, so results are unchanged or coarser, never finer: X already stood for any value at every
  use. A-NULL is kept.
- **Control.** `controls-conv/run.sh`. f returns its argument; one caller passes X and six pass distinct
  constants and read the result back. The fixed tool settles in 3 passes, with and without
  `--exact-ret`. A mutant without the new step needs 10 passes and drops and re-adds constants on every
  other pass (`LOST` in the per-pass cause trace).
- **Other controls.** Every other control (controls, controls-chan, eb, ext, index, node, ppbases, types)
  passes unchanged with the fix.
- **Memory after the fixpoint.** With the fix, the libnet80211+libpp run settles in 15 passes, and so
  does the run that adds libmesh. Both then ran out of memory rendering every merged write's value set as
  strings (`MERGED` → `WRITES`), before the slot and context tables were written. Rendering now happens
  only when something prints writes (`--field`, `--gfield`, `--writes-out`). Results are unchanged and
  every control passes.

## n80-proofs2: entries.py --target (C3 entry list, 2026-12-22 ruling)

- **Why.** The loose source-text test counted any mention anywhere in ESP-IDF. On libnet80211+libpp, 373
  of its 813 names were named only in other chips' files (mostly the esp32c2 and esp32s31 ROM linker
  scripts, e.g. `sta_rx_eapol`, `sta_input`), and 29 only in `esp32c3.rom.eco7.ld`, which the default C3
  image (REV_MIN 3) does not link. Every such name was an `ext` entry, and `ext` then spread along call
  edges, so nearly every function's context was `ext`.
- **Change.** `--target CHIP [--rev-min N]`: an entry is a name assigned in a ROM script of CHIP that
  the revision links, an identifier outside comments in a C/C++/assembly source or header not in
  another chip's directory, an alias assignment in another linker script, or (as before) a map cross
  reference or an `--outside` archive's undefined symbol. Linker fragments, section placement in `.ld`,
  CMake and Kconfig text no longer count. Every dropped name is printed with where the loose test
  found it. `--map-skip SUBSTR` ignores map cross references from the app's own objects (a diagnostic
  image's `esp-idf/main/` probes named `free_bss_info`, `clear_bss_queue` and
  `wifi_get_ap_record_process`, which no ESP-IDF code calls). Without `--target` and `--map-skip` the
  output is byte-identical to before (checked on the libnet80211+libpp list).
- **Result.** libnet80211+libpp with libmesh outside: 892 entries become 492 (402 dropped by the
  target test, 3 by `--map-skip`). No dropped name has a mention in C3-buildable source.
- **Controls.** `controls-entries/run.sh`: a fake ESP-IDF tree. A function called from C3 code stays an
  entry (positive); one assigned only in esp32c2's ROM script does not (negative); eco3 counts at the
  default revision and eco7 only with `--rev-min 101`; a linker-fragment-only and a comment-only name are
  dropped; a PROVIDE alias stays. The loose rule keeps all seven, so the test discriminates.

## n80-proofs2: context diagnostic (PTSTO_CTX_DIAG)

- `PTSTO_CTX_DIAG=fn,fn,...` with `--channels --contexts-out` prints, for each named function, a `CTXWHY`
  line per context (origin: root, entry or leaky; one call chain back to it) and a `CTXNOLEAK` line
  with its contexts recomputed as if no function were leaky (only the entry list is `ext`), plus a
  count line. Diagnostic only: it sizes what removing leaky escapes could settle. Results and
  contexts are unchanged; controls-chan passes.

## n80-proofs2: dispatcher census, ppTask guard, C3 ROM-overridden entries (rulings "n80-proofs2 contexts", "contexts 2")

- **`--dispatch FILE`** (dispatch/1 JSON, with `--channels`). For each listed call site `FN+0xADDR` (the
  `jalr`), the indirect call resolves to a census-complete handler set instead of becoming an unresolved
  call. When the target value also holds non-function atoms (X), the targets are the whole census;
  otherwise they are the observed function atoms. Two modes:
  - `"handlers"`: an explicit census (every name must be an analysed function);
  - `"table": SYM`: every function atom of the global table SYM (its own section; initial relocations
    and stores).
  Each handler then runs in the dispatcher's contexts (a resolved edge). In-run checks void the site
  for the rest of the run, after which it is an ordinary unresolved call:
  - any observed function outside the census;
  - in table mode, any non-function, non-NULL atom in the table, smeared stores included.
  A `DISPATCH` line reports each site as applied or void (with the reason) or not reached.
- **`--ctx-guard FN+0xADDR=CTX`.** A call site that runs only in context CTX (ruling (d): the inline
  `ieee80211_ioctl` → `ieee80211_ioctl_process` call at +0x1d4, taken only when
  `current_task_is_wifi_task()` is true). The edge passes only CTX, and only from callers that can
  run in CTX (CTX itself, or `ext`, which is any task). An edge that also has an unguarded site
  passes everything. `GUARD` lines name the callees seen at each site.
- **Relation to pt-stack's `--cb-tables`.** `--cb-tables` needs `--fnptr`, which `--channels` refuses
  (controls-chan). It models outside tables whose slots hold outside functions. `--dispatch` keeps
  the same contract (a census file with provenance, checked during the run, void on a
  contradiction) for analysed handlers under `--channels`. The two do not overlap; nothing in
  ptsto's `--cb-tables` path changed.
- **`entries.py --rom-overridden tools/rom-override/bodies.json`** (ruling (c)). A C3 ROM-script name
  makes the flash body an entry only when bodies.json lists it with a non-empty `table_init`, i.e.
  ROM reaches it through a table the flash code fills. Otherwise the name binds the ROM copy, and
  the name is dropped with that reason. Ruling (b): the 18 names that only `coexist_debug.c` /
  `esp_coexist_debug.h` mention (CONFIG_ESP_COEX_GPIO_DEBUG, default n) are reviewed `--exclude`s;
  `ppTask`'s exclusion now cites the same Kconfig.
- **Controls.**
  - `controls-dispatch/run.sh`:
    - without options, h1, t1, t2 and g_callee are `ext`;
    - with the census and table sites, both apply, ESC is empty, and the handlers run only on the
      receiving task;
    - an entry that stores X into the table voids that site;
    - a census missing an observed handler voids its site;
    - the guard keeps g_callee task-only while the unguarded ng_callee stays `ext`;
    - a mutant whose guard passes every context is caught.
  - `controls-entries` gains the ROM-overridden cases (one name with `table_init`, one without).
  - All earlier controls pass: chan, conv, entries, stack.
- **Registration tables (ruling (3)), `"registered"` sites in the same dispatch/1 file.** A site entry
  `{"site": DISPATCHER, "registered": NAME, "writers": [FN+0xADDR, ...]}` names a table by its census
  writer store sites. Function atoms stored at a writer site are registered in NAME, whether or not
  the table object has escaped (`reg_store`, called from `setFM`/`setGM`). In `note_escape`, a
  writer's store of a function does not make it leaky. The dispatcher sites resolve to the
  registered set when the loaded value holds X, else to the observed functions. In-run check: a
  function observed at a dispatcher but not registered voids the table. Its registered functions
  then become leaky (`registration-void`), and the site is unresolved from then on. Writer sites are
  reviewed store instructions into the table. That outside code does not write or call the table
  is the census assumption the ruling accepts.
  Controls (`controls-dispatch`, dreg.S/dregbad.S/reg.json):
  - r1, stored into an escaped table at its census writer, is `ext` without the census and
    task-only with it;
  - a store of r2 at a non-writer site voids the table, and both are `ext`;
  - a mutant that never registers writer stores is caught.
- **Outside registrations.** A writer site that stores something other than an analysed function
  (outside code's handler, X) marks the table. Its dispatchers then return `(INDIRECT, registered)`:
  an outside call (the arguments escape; `ind_ext_of` now accepts that form) plus a resolved edge to
  every registered function (`do_call` now adds `CHN.edge` for the known part). Control `dregx.S`: r1
  keeps `task:task_reg` and also gets `ext`, because the outside call receives a5, which holds the
  target.
- **Named tables in registration entries.** A `"registered"` entry may also name its table global
  (`"table": SYM`, its own section). Its exact-offset contents (initial relocations and stores) are
  registered as well. An exact-offset non-function store into it voids the table (constants, i.e. id
  and flag words, are allowed). At such a site the loaded value's other functions come from the
  model's untracked-pointer or smear fallback, since the load itself is from the table by review; they
  are replaced like X. Control: `reg-tab.json` registers g_tab by its initial relocations (t1/t2
  task-only), and dbad.S's exact-offset X voids it.
- Table census helper: `proofs2/regcensus.py` (writer, dispatcher and load-only rows from fieldflow
  JSON).
- **pt-stack's OS-adapter fix (195fa0f7), taken for step 3.** The `OSI_RETAIN` line is copied verbatim
  from 195fa0f7, so the later merge is identical text. The step-3 run uses `osi.json` regenerated by
  195fa0f7's osi_arity.py (`proofs2/pt/osi-fixed.json`: slots 456 `_coex_schm_register_cb` with 2
  arguments, and 460 `_coex_register_start_cb`). Steps 0-2 used the old table. pt-stack's impact
  check found no tracked conclusion that changes.

## ctx-fix (2026-12-22): registration inputs, several and closed tables, registered words

Follow-ups to step 3b (`../proofs2/CONTEXT-census.md` §5). All three are opt-in keys of a dispatch/1
`"registered"` entry; a file without them runs exactly as before (all controls pass unchanged).

- **`"table": [SYM, ...]`.** A registration entry may name several table globals (each its own section).
  Every table's exact-offset contents are registered and checked as for one table. Used for the
  `ieee80211_action.o` handler arrays: each direction's dispatcher indexes one of five arrays, all
  initialised to `recv_inval`/`send_inval`. In step 3b no table was named, so those initial entries were
  "observed outside the registered set" and voided both sites. Control `dct.S`: two tables behind one
  dispatcher (`tabs2.json`: t_a, t_b task-only); naming only one of them (`tabs1.json`) drops the other
  from the dispatcher, so every table a site can load from must be named (the provenance says how the
  list was found).
- **`"closed": true`** (named tables only). The entry's provenance carries an address census: no code but
  the dispatchers forms the table's address. Then an exact-offset non-function atom in the table is a
  model aliasing artefact. It no longer voids the table; it is reported as
  `REGALIAS <registered> <storing site> <atom>`. Used for `g_pp_timer_info`, whose step-3b void was a
  libmesh rodata atom at a known offset. Control: `dctalias.S` stores a string address into g_ta+0;
  `tabs2.json` voids, `tabs-closed.json` stays applied and reports `c_alias+0xc`.
- **`"closed_words": true`** (rule for review: `../proofs2/RULE-closed-words.md`). Words a census writer
  stores into at a known offset are registered words (`REGWORD` lines). The escape closure of their object,
  and a store into such a word of an escaped object, drop a function registered in the table unless a
  non-writer site ever stored that function into that word (`NONW`). The rest is unchanged. Used for the
  IPC messages. Implementation: `channels.py` `reg_store(v, loc)` (records REGLOC/NONW), `closed_filter`;
  `ptsto.py` `setFM` (passes the word, filters, and lets a newly recorded non-writer function escape even
  when the word already held it) and the closure loop in `esc_add`. Controls `dcw.S`, `dcwcopy.S`,
  `dcwnonw.S` with `cw.json`/`cw-closed.json`; mutants 3 and 4 are caught.
- **Input fixes in `../proofs2/pt/dispatch-c3-s3c.json`** (from `dispatch-c3-s3.json`):
  - beacon-offset table: writer census over the whole 68-byte table (`calloc(1, 68)` in `pm_funcs_init`);
    the two slot-64 stores (`pm_beacon_offset_get_params` and its empty-init counterpart) are added
    (`../proofs2/pt/regcensus-pbo68.txt`; same dispatchers and load-only rows as before);
  - action arrays: one registration per direction (`action_recv`, `action_send`), each with its own three
    writers and its five tables;
  - `g_pp_timer_info`: `"closed"`; the `pp_timer_do_process+0x90` entry is dropped (that call is the
    OS-adapter free, not a table call; step 3b reported it "not reached");
  - IPC: `"closed_words"`.

### ctx-fix, review 99 changes (2026-12-22)

- **Named tables fail closed.** When a named-table site replaces observed functions that are not in its
  table set, it now looks for each dropped function at a known offset of any other global. If one is there,
  it is the content of a table the entry did not name: the site voids (`registration-void`) instead of
  silently losing that table's targets. Other dropped functions are listed in `DROPPED site fns` lines.
  This is the reviewer's patch, verbatim. Control `tabs1.json` now voids (t_a `ext,task:task_t`, t_b
  `task:task_t`). Not yet measured on the full model: step 3c and the running step 3d used the tool before this change.
- **`dctaliasx.S`**: an entry stores an outside value (X) into g_ta+4. `tabs2.json` voids; `tabs-closed.json`
  stays applied and reports `REGALIAS tt c_aliasx+0x4 X`. Mutant 5 (a closed table does not report X) is caught.
- `controls-dispatch/run.sh`: 43 checks, mutants 1-5 caught.
- The step-3c `g_pp_timer_info` aliases differ from step 3b's libmesh rodata atom: five store sites in
  `pm_beacon_offset_get_average`/`_get_expect` store heap atoms and X. The entry's provenance now pins those
  sites and places an application extern out of domain (closed-world ruling).

## pt-rompp: --rom-lui-flow (ROM lui bases across labels and calls)

- **Finding.** `load_rom` synthesises a relocation for a ROM load or store only while the base register's `lui` is
  tracked, and it drops every tracked `lui` at each branch target of the body and at each call. ROM code keeps
  such bases in callee-saved registers across calls and branches (e.g. one `lui` for the libpp interface cells
  feeding several loads of `pp_wdev_funcs` and `g_osi_funcs_p`). Those loads had no relocation; the main loop
  then read them through an X base (X | ESC). The `('A', v)` absolute-address path that covers this exists
  only under `--fnptr`, which `--channels` refuses, so every `--channels --rom-elf` run (proofs2 context step 2)
  lost them. In the rev3 ROM closure of the 143 bound names: 109 instructions in 28 bodies (26 in `ppTask`, 20 in
  `ppResortTxAMPDU`, the reload of `pp_wdev_funcs` in `ppRecycleRxPkt`). Sound but lossy: see `rompp/README.md`
  for how it made `ppTask` and 192 other functions leaky.
- **`--rom-lui-flow`** (needs `--rom-elf`; opt-in). Per ROM body, a forward must-constant dataflow over the `lui`
  values (`rom_lui_flow`): a register holds a value at an instruction only when every path into it sets it the
  same way. Same transfer as before (`lui rd` sets, any other write of the first operand kills); a call keeps only
  the callee-saved registers (s0-s11, sp, gp, tp: the psABI rule the main loop already uses for every call).
  Edges: fall-through, branch and `j` targets inside the body, a switch `jr`'s table targets (every instruction
  when no table was found); no successor after `ret` or any other `jr`. An instruction that something outside
  the body may enter (a branch/`j`/`jal` of any other ROM code, or a ROM data word other than the body's own
  switch-table words) starts with nothing known. The body is then rescanned with these values (`scan(IN)`); the
  switch classification is unchanged. A `# rom-lui-flow:` stderr line gives the relocation counts.
- **Real ROM check** (`rompp/controls-rompp.sh` with `ROM_ELF`/`ROM_BOUND`): rev3, 156 bodies, relocations
  212 → 321; 109 instructions gain one, none loses or changes one; no outside entry into the middle of any
  analysed body was found.
- **Controls** (`rompp/`, synthetic ROM ELF): positives `rom_lf_call` (s1 across a call) and `rom_lf_join` (same
  base on both paths) are named only with the option; negatives `rom_lf_disagree` (different bases),
  `rom_lf_clob` (a5 across a call), `rom_lf_mid` (entered by another body's `j`) and `rom_lf_dw` (a ROM data
  word points at it) are never named with it. Mutants caught: a call keeps every register; the join keeps either
  path's value; outside entries ignored. Without the option the output is unchanged (the old code path runs).
- Side note: without the option, `rom_lf_mid` and `rom_lf_dw` *are* named (the per-label tracking does not see
  entries from outside the body). No such entry exists in the analysed rev3 closure (check above), so no earlier
  conclusion is affected; the option closes it.
- **Scoped measurement** (`rompp/README.md`; libnet80211 + libpp, step-2 options): with the option ROM `ppTask`
  is a root and not leaky, 49 functions run only on ppTask (flash-only run: 50; the difference is
  `pm_on_tsf_timer`, which no rev3 ROM body reaches), and every FESC atom is one the flash-only run also has
  (it lacks the 8 `net80211_softap_funcs_init` atoms step 2 targeted). The same scope without the option was
  stopped at pass 5 after 2 h and 27 GB; with it, 56 min and 15.6 GB.
