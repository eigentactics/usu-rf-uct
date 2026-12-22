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

## What step 2 asked for, and what blocked it

DEBT-pointsto.md recorded the first escapes as vap at `ieee80211_recycle_cache_eb`+0x14 and node at
`ieee80211_empty_txq`+0x42: stores into an eb, its lldesc and the net80211 TX cache queue through bases
the model did not track. Making eb (`ebd`, `eb5`), its lldesc and TX descriptor (`--layout` sub-objects
`lld`, `txd`) and the libpp/net80211 containers tracked turned out to need more than naming types, because
the bases were untracked for four separate reasons, each fixed here behind an opt-in option
(`../CHANGES.md`, "claude/pt-types"):

| Why the base was X | Option | Effect |
|---|---|---|
| every direct call's result had X added; a1 was joined into a0 (`esf_buf_alloc_dynamic`'s own eb was X after `esf_buf_alloc_dynamic_default_handler`, which returns 0) | `--exact-ret` | a call returns exactly what the callee's `ret`/tail exits hold, a0 and a1 apart |
| heap containers other than node/vap/eb were untracked | `--auto-alloc` | every OS-adapter allocation call is its own type `@FN+0xADDR` (allocation-site abstraction) |
| every global or address-taken function had X \| ESC parameters, and every indirect call bound every address-taken function (`ieee80211_recycle_cache_eb` is both: global, and stored in the `net80211_funcs` table) | `--fnptr --entry-refs` | closed world over ESP-IDF v6.1.1 (`entry_refs.py`); indirect calls resolved through function atoms; escaped function addresses and globals tracked |
| a never-stored field read X, so a zalloc'd table's empty slot was an unknown call target | `--zero-init` | zeroed heap types and `.bss` read NULL where nothing was stored |

The static containers were already tracked as globals (G atoms): libpp's `TxRxCxt` (TX queues),
`g_eb_list_desc`, `eb_space`/`eb_txdesc_space` (`eb5`/`txd5`), net80211's `s_tx_cacheq` (the queue
`ieee80211_empty_txq` drains) and `g_ic` (the vap slots). The per-node and BA/reorder state and the other
heap containers are allocation-site types under `--auto-alloc` (e.g. `@ampdu_rx_start.constprop.0+0x8e`,
`@ieee80211_ampdu_request+0x62`, `@trc_init+0x1c`).

`--fnptr` also closes three soundness gaps of the merged tool, each recorded in CHANGES.md: an unresolved
indirect call did not escape its arguments (an application or ESP-IDF callback receives them), an
external entry point's return value did not escape, and a global whose address escaped kept its contents
private. Turning these on adds escapes that the old model never reported.

Two shared-path fixes, not opt-in: every `--rom-elf` run of the merged tool crashed at the first indirect
`jr` in a ROM body (no `.jt`); ROM switch dispatches now follow the switch tables read from the ROM ELF,
and other indirect `jr` are tail calls.

## Results

RESULTS-PLACEHOLDER

## The two first escapes

FIRST-PLACEHOLDER

## A-SUB per site

The 2026-12-21 ruling forbids bare A-SUB. `--asub-sites FILE` applies it only at the arithmetic sites FILE
lists and prints an `ASUB site sub applied|refused` line for every site where an unknown-offset or
offset pointer into a `--layout` sub-object needed it; elsewhere the pointer becomes "anywhere in the
object". `--asub-sites /dev/null` is the configuration with no A-SUB at all.

ASUB-PLACEHOLDER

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

`types/controls-types.sh` (`types/c_fp.S`, plus `../eb/c_eb.S` for A-SUB): 30 checks. Each option removes
exactly the escape it targets (`f_exact`, `f_heap`, `f_cb`, `f_zcall`), and the escapes it must keep stay:
an unresolved indirect call (`f_unresolved`), a function pointer handed to an external (`f_cb2`), a return
to an outside caller (`f_ret`, removed only by a `void`/`scalar` declaration), a global named outside
(`g_keep`), a block copy into a zeroed container (`f_zblock`), and an external reached through a table
(`ext_sink2`). For A-SUB, the store through buffer + unknown is a candidate writer of eb+4 when the site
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
      --exact-ret --fnptr --entry-refs entry_refs.tsv --auto-alloc --zero-init \
      --field vap:312:4 --field vap:324:4 --field node:0:4 --gfield g_ic:16:4 \
      --field ebd:4:4 --field ebd:64:4 --field ebd:76:4 \
      pp/*.o n80/*.o mesh/*.o espnow/*.o core/*.o smartconfig/*.o wapi/*.o coex/*.o
    # baseline: the same without the five pt-types options; root escapes: add --diag-no-cascade and
    # PTSTO_DEBUG=escsites (ESCSITE lines on stderr); A-SUB census: add --asub-sites all
    types/controls-types.sh
