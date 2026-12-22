<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Tracked eb, descriptor and container types (pt-types, step 2 of the points-to plan)

Lane: claude/pt-types, branched from claude/n80-pointsto (2ef052f2), 2026-12-21. Siblings working in
parallel: claude/pt-arity (arity and retain table for named externals, step 1) and claude/pt-channels
(OS-adapter channels, step 3). For independent review. Nothing here is in `tools/infeasible_sites.json`,
and no PROOF file is claimed: see "Verdict".

Embargo handling: the BA/ADDBA/BAR state (F-08) and the TX pending list (private lead #287) are typed
like every other heap or static structure, by allocation site or by symbol. This document and the
controls say nothing about their contents, their writers or their bugs.

## Verdict

Step 2's types are in place: eb, its lldesc and TX descriptor, the static containers and every heap
container are tracked, and the two recorded first escapes are no longer escapes. The lemmas still do not
close: vap, node and every eb sub-object stay in ESC from the first pass, now through other root escapes
(listed below by the lane that owns each kind). So every debt site that needs these lemmas stays analysis
debt, no PROOF file is written, and no per-site A-SUB proof is written (none is needed while eb is in ESC).

## What step 2 asked for, and what blocked it

DEBT-pointsto.md recorded the first escapes as vap at `ieee80211_recycle_cache_eb`+0x14 and node at
`ieee80211_empty_txq`+0x42: stores into an eb, its lldesc and the net80211 TX cache queue through bases
the model did not track. Making eb (`ebd`, `eb5`), its lldesc and TX descriptor (`--layout` sub-objects
`lld`, `txd`) and the libpp/net80211 containers tracked turned out to need more than naming types, because
the bases were untracked for five separate reasons, each fixed here behind an opt-in option
(`../CHANGES.md`, "claude/pt-types"):

| Why the base was X | Option | Effect |
|---|---|---|
| every direct call's result had X added; a1 was joined into a0 (`esf_buf_alloc_dynamic`'s own eb was X after `esf_buf_alloc_dynamic_default_handler`, which returns 0) | `--exact-ret` | a call returns exactly what the callee's `ret`/tail exits hold, a0 and a1 apart |
| heap containers other than node/vap/eb were untracked | `--auto-alloc` | every OS-adapter allocation call is its own type `@FN+0xADDR` (allocation-site abstraction) |
| every global or address-taken function had X \| ESC parameters, and every indirect call bound every address-taken function (`ieee80211_recycle_cache_eb` is both: global, and stored in the `net80211_funcs` table) | `--fnptr --entry-refs` | closed world over ESP-IDF v6.1.1 (`entry_refs.py`); indirect calls resolved through function atoms; escaped function addresses and globals tracked |
| a never-stored field read X, so a zalloc'd table's empty slot was an unknown call target | `--zero-init` | zeroed heap types and `.bss` read NULL where nothing was stored |
| a copy out of a tracked object carried all of the type's pointers (a 6-byte MAC copy out of a node) | `--copy-exact` | a constant-length copy carries only the overlapping words |

The static containers were already tracked as globals (G atoms): libpp's `TxRxCxt` (TX queues),
`g_eb_list_desc`, `eb_space`/`eb_txdesc_space` (`eb5`/`txd5`), net80211's `s_tx_cacheq` (the queue
`ieee80211_empty_txq` drains) and `g_ic` (the vap slots). The per-node and BA/reorder state and the other
heap containers are allocation-site types under `--auto-alloc` (e.g. `@ampdu_rx_start.constprop.0+0x8e`,
`@ieee80211_ampdu_request+0x62`, `@trc_init+0x1c`).

`--fnptr` also closes three soundness gaps of the merged tool, each recorded in CHANGES.md: an unresolved
indirect call did not escape its arguments (an application or ESP-IDF callback receives them), an
external entry point's return value did not escape, and a global whose address escaped kept its contents
private. Turning these on adds escapes that the old model never reported.

`--fnptr` also gives ROM bodies two things they lacked: switch tables read from the ROM ELF, and
absolute-address atoms for callee-saved DRAM bases (`lui s6,0x3fce0` ... `lw a5,-1704(s6)` = `pp_wdev_funcs`),
which load_rom's per-label relocation synthesis dropped. An unknown call target reaches only external
entry points, escaped functions and the one closure ROM body whose address is in ROM data
(`rom_read_hw_noisefloor`), instead of every address-taken function.

The pt-arity merge (6c666238) is in this branch; its `--ext-table` is used in every run below.

One shared-path fix, not opt-in: every `--rom-elf` run of the merged tool crashed at the first indirect
`jr` in a ROM body (no `.jt`); ROM switch dispatches now follow the switch tables read from the ROM ELF,
and other indirect `jr` are tail calls.

## Results

All runs: the eight archives with ROM rev3 (`--rom-elf`, the eb lane's `rom_bound_wifi.txt`), the eb types
(`ebd` with its `--layout`, `eb5`, `txd5`), `--osi-arity`, pt-arity's `--ext-table` and `--merge-writes` (so
counts are write sites, not (site, value) pairs). "Baseline" is that without the pt-types options;
"pt-types" adds `--exact-ret --fnptr --entry-refs --auto-alloc --zero-init --copy-exact`. Candidate writers
of each field (all at an unknown offset except the few named in DEBT-pointsto.md):

**Snapshot after one global pass** (`--max-passes 1`; every count is a lower bound):

| Field | Baseline | pt-types | Root escapes only, baseline (diag) | Root escapes only, pt-types (diag) |
|---|---|---|---|---|
| vap+312 | 2,056 | 786 | 692 | 398 |
| vap+324 | 2,054 | 784 | 690 | 396 |
| node+0 | 1,976 | 723 | 626 | 340 |
| g_ic+16 | 1,211 | 767 | 955 | 586 |
| ebd+4 (eb+4) | 3,826 | 1,152 | 1,368 | 497 |
| ebd+64 (desc word 1) | 3,825 | 1,150 | 1,311 | 497 |
| ebd+76 (desc word 4) | 3,824 | 1,149 | 1,307 | 493 |

(The pt-types diag column was measured before `--copy-exact` was added; with it, ebd+4 is also 497.)

"diag" is `--diag-no-cascade` (unsound, never evidence): loads from untracked memory do not return ESC, so
what remains is the writers the root escapes alone cause. In every configuration ESC still holds vap, node
and all four eb sub-objects after the first pass, so none of the lemmas can be stated; the types cut the
candidate lists by roughly 60 to 70 % but do not close them.

**Fixpoint: not reached in this lane's time.** Full runs (pt-types options, with and without
`--diag-no-cascade`, and the baseline) were still in global pass 2 after 20 to 35 minutes each, at 16 to
23 GB resident even with `PTSTO_JCACHE=30000` and `--merge-writes`; three were stopped to keep the shared
build host's memory free for the sibling lanes. The one-pass counts above are therefore lower bounds, as
in DEBT-pointsto.md. Since all tracked types are already in ESC after pass 1, further passes can only add
writers; they cannot make a lemma provable.

Root escape sites of vap after one pass (diag, pt-types; `PTSTO_DEBUG=escsites`), by reason, and the lane
that owns each kind:

| Reason | Sites | Owner |
|---|---|---|
| `indirect-unresolved` (an indirect call whose target may be outside code) | 209 | pt-types (precision of function-pointer contents: tables indexed by an unknown amount, slots in escaped objects) |
| `stack-escape`, `spill-to-escaped-stack` | 170 | pt-channels (queue sends of stack messages, e.g. `pp_post`) and pt-arity's stack fix |
| `store-through-untracked` | 117 | pt-types (bases still X: context-insensitive parameters of xcallable functions) |
| `return-to-external` | 104 | pt-types (ROM bodies and escaped functions return to unknown callers) |
| `global-content-escaped` | 89 | follows `G-ESC` of `g_ic` (an unresolved call in `ieee80211_crypto_decap` receives `&g_ic`-derived arguments) |
| `copy-to-untracked` | 58 | pt-types |
| `field-of-escaped` | 52 | closure of the above |
| `osi-slot`, `osi-content` | 28 | pt-channels (`_timer_setfn`, `_task_create`, `_queue_send*`, `_nvs_set_blob`, `_coex_wifi_request`) |
| `ext-content` | 17 | pt-arity table entries that let contents escape |

The node and eb distributions are the same shape (node 831 sites, ebd 982).

## The two first escapes

Both are gone as root escapes with the pt-types options (diag, one pass, rev3 ROM bodies):

- `ieee80211_empty_txq`+0x42 (`sw a4,0(a3)`, the cache queue's tail link) no longer escapes vap, node or
  eb: the queue head is the global `s_tx_cacheq` and the links are `ebd` fields.
- `ieee80211_recycle_cache_eb`+0x14 (`sw a5,4(a4)`, eb+4's lldesc word 1 = eb+16 + 36; retail runs the ROM
  body, the same store at 0x40043cd6) no longer escapes: eb+4 is `ebd.lld`. Before, its base was X because
  the function was an external entry point (global) and every indirect call's arguments flowed into it
  (address-taken, stored in the `net80211_funcs` table). Its remaining root escape is the indirect tail call
  at 0x40043cf0, where the target may be outside code.
- vap's first escape is now `wifi_create_softap`+0x4c: the store of the new vap into `g_ic`+20, because
  `g_ic` itself escaped (`G-ESC g_ic` at `ieee80211_crypto_decap`+0x9e: the cipher's decap is called through
  `g_ic`'s key table indexed by an unknown amount, which resolves to every field of `g_ic` plus X, so the call
  is unresolved and its arguments escape). Fixing that needs array-element precision for global tables,
  not another type.

## A-SUB per site

The 2026-12-21 ruling forbids bare A-SUB. `--asub-sites FILE` applies it only at the arithmetic sites FILE
lists and prints an `ASUB site sub applied|refused` line for every site where an unknown-offset or
offset pointer into a `--layout` sub-object needed it; elsewhere the pointer becomes "anywhere in the
object". `--asub-sites /dev/null` is the configuration with no A-SUB at all.

Census (diag, one pass, pt-types options): with `--asub-sites all`, 1,114 distinct arithmetic sites apply A-SUB
to an eb pointer. With `--asub-sites /dev/null` (no A-SUB anywhere) 712 sites are refused, and the candidate
writers of eb+4 rise from 497 to 904 (desc word 1: 497 to 948; desc word 4: 493 to 880). So A-SUB carries a
real part of the eb lemmas, but per site it is hundreds of proofs.

**No per-site A-SUB proof is written.** A per-site proof is only useful for a lemma that can otherwise close,
and none can: every eb sub-object is in ESC in every run, whatever A-SUB does (with eb escaped, any store
through a pointer loaded from untracked memory is a candidate writer of every eb field). When a later run
keeps `ebd` out of ESC, the sites to prove are exactly the `ASUB ... refused` lines of that run under
`--asub-sites FILE` whose removal changes the field's writer list; FILE then lists the proven ones. The BAR
and pending-list paths are among those sites and stay held (F-08, #287).

## New assumptions that need a ruling

- **Closed world (`--entry-refs`).** Only functions that ESP-IDF v6.1.1 names somewhere (any identifier in
  a source, header, linker script or CMake file under `components/`, or an undefined symbol of another
  prebuilt archive) are entered from outside at the start; data symbols need an `extern` declaration.
  Everything else becomes an entry only if its address escapes. The ROM linker scripts are skipped (ROM
  code was linked before the application). This is the domain's "an app using public ESP-IDF APIs" made
  explicit; it is over-approximate (textual mentions count).
- **A-PROTO.** An outside caller of an entry point follows its C declaration: when every declaration found
  returns `void` or a non-pointer scalar (`entry_refs.py`, third column), what the body leaves in a0/a1 is
  not a pointer handed to that caller.
- **ROM closure, extended.** The eb lane's ROM-closure assumption (ROM code outside the analysed closure
  does not run) is also used to keep ROM-script data names (`net80211_funcs`, `g_ic_ptr`, ...) private
  under `--rom-elf`; a flash-only run escapes them.

`--zero-init` uses only facts: the four zeroing allocator slots, `.bss` zeroing at startup, and A-NULL for
loads through an allocation's NULL. Block writes of unknown bytes (OS-adapter writes, string copies, copies,
non-zero memsets) turn the zero default off for that object.

## Controls

`types/controls-types.sh` (`types/c_fp.S`, `types/c_copy.S`, plus `../eb/c_eb.S` for A-SUB): 34 checks. Each option removes
exactly the escape it targets (`f_exact`, `f_heap`, `f_cb`, `f_zcall`), and the escapes it must keep stay:
an unresolved indirect call (`f_unresolved`), a function pointer handed to an external (`f_cb2`), a return
to an outside caller (`f_ret`, removed only by a `void`/`scalar` declaration), a global named outside
(`g_keep`), a block copy into a zeroed container (`f_zblock`), and an external reached through a table
(`ext_sink2`), a function whose address only tracked memory holds (`f_cb3`, not reached by an unknown call), and a 4-byte copy out of a node (`c_copy.S`). For A-SUB, the store through buffer + unknown is a candidate writer of eb+4 when the site
is refused and is not when it is listed. `../controls/run.sh` and `../eb/controls-eb.sh` pass unchanged.

## Reproduction

Inputs under ignored `local/` (members of the eight archives, `osi.json` from `../osi_arity.py`, the ROM
linker scripts, esp-rom-elfs 20260528 `esp32c3_rev3_rom.elf`, the eb lane's `rom_bound_wifi.txt`):

    types/entry_refs.py $IDF_PATH pp/*.o n80/*.o mesh/*.o espnow/*.o core/*.o smartconfig/*.o wapi/*.o coex/*.o > entry_refs.tsv
    pypy3.11 ptsto.py --osi-arity osi.json --alloc node=372:1008 --alloc vap=372:580 \
      --alloc 'ebd=344:*@esf_buf_alloc_dynamic' --alloc 'ebd=360:*@esf_buf_alloc_dynamic' \
      --layout 'ebd=eb@0,lld@48,txd@60,buf@96' \
      --static-obj 'eb5=esf_buf.o:.LANCHOR5:48' --static-obj 'eb5=esf_buf.o:eb_space:48' \
      --static-obj 'txd5=esf_buf.o:.LANCHOR6:36' --static-obj 'txd5=esf_buf.o:eb_txdesc_space:36' \
      --rom-ld esp32c3.rom.ld --rom-ld esp32c3.rom.eco3.ld \
      --rom-elf esp32c3_rev3_rom.elf --rom-bound rom_bound_wifi.txt \
      --ext-table ext/ext_table.json --merge-writes \
      --exact-ret --fnptr --entry-refs entry_refs.tsv --auto-alloc --zero-init --copy-exact \
      --field vap:312:4 --field vap:324:4 --field node:0:4 --gfield g_ic:16:4 \
      --field ebd:4:4 --field ebd:64:4 --field ebd:76:4 \
      pp/*.o n80/*.o mesh/*.o espnow/*.o core/*.o smartconfig/*.o wapi/*.o coex/*.o
    # baseline: the same without the five pt-types options; root escapes: add --diag-no-cascade and
    # PTSTO_DEBUG=escsites (ESCSITE lines on stderr); A-SUB census: add --asub-sites all
    types/controls-types.sh
