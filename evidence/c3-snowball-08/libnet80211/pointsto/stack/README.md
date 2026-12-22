<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Stack-address escapes from callee summaries (pt-stack)

Lane: claude/pt-stack. It branches from claude/pt-index (8cc7400c), which also holds pt-channels. Everything is
opt-in behind `--stack-summaries`, except one fix in a shared path. See `../CHANGES.md`, "claude/pt-stack". This is
for independent review. Nothing here goes into `tools/infeasible_sites.json`, and there is no PROOF file (see
"Verdict").

## What it changes

Before, any caller stack address in a0-a7 that reached an analysed callee escaped the whole frame (`stack-escape`).
It also marked the frame escaped for the rest of the path, so each later spill escaped as well
(`spill-to-escaped-stack`). In `hostap_input` that made `g_ic`'s first escape:

- at `+0x56` the caller passes the address of a 6-byte frame buffer to `wifi_get_macaddr`;
- at `+0x64` it spills `&g_ic`.

`stackuse.py` summarises, for every analysed function and every argument register, what the function and its
callees do with the pointer that register holds at entry:

- the byte ranges they may load and store through it;
- whether they may retain it:
  - stored anywhere but their own frame;
  - passed to an indirect call or tail jump;
  - passed to an external that the ext table does not list, or lists as retain/wdeep/xfer;
  - spilled into a frame whose address leaves the function;
- which of a0/a1 it may come back in.

pt-arity's table (`ext/ext_table.json`) models the externals: arity, write ranges, `kind` copy/zero with the
length argument, and derived returns.

At a call to analysed callees whose summaries do not retain and know every range, the caller:

- escapes only the frame slots the callee may read (`stack-read:CALLEE`);
- joins X | ESC into the words it may write. The callee's own analysis sees the foreign pointer as X, so what it
  stores there has already escaped or is X;
- adds an unknown-offset stack address to each returned register that is live after the call (see "Step 2");
- does not mark the frame escaped.

Any other case keeps the old rule. That covers indirect or unresolved targets, retain, unknown ranges, an unknown
offset that is dereferenced, a range at or above the entry sp, and a read slot that holds a stack address. Each
such call site prints a `STACK` line saying which way it went and why.

The C3 summary for `wifi_get_macaddr`'s second register: it writes 6 bytes at +0 and reads nothing. It may also
return the pointer in a1, on the early return for an out-of-range interface, where a1 is left untouched.

## Step 2: a1 liveness and resolved indirect calls

Ruling 2026-12-21: A-RET32 is not an assumption. It may be a fact checked per call site. Two changes:

**Liveness per call site.** A register that may hold a returned stack address (a0 or a1) counts as dead after the
call only where liveness shows it is written before any read. Otherwise the address is kept, and the existing
stack rules apply to whatever reads it. The liveness pass is backward over a0-a7. Before step 2, every call
counted as reading a0-a7. Now a call reads only what the callee may read:

- `USE`: what it reads for its own use;
- plus `PASS & live-out`: what may reach one of its returns unwritten and is read after the call.

Both sets are computed for every analysed function, transitively, in the same fixpoint as the summaries. For
externals they come from the ext table's `nargs`, with every register passing through; untabled externals and
bodiless functions read all eight. A return reads a0 and a1 (a tail call reads what the function's own return
does); an unmodelled instruction reads every register it names; only plain register writes and calls kill.

**Indirect calls inside summaries.** With `--fnptr` (or `--channels`), ptsto reports every indirect call site it
reaches with what it resolved to (`Summaries.note_indirect`), and a change reruns every function that read a
summary (`SU` dependency):

| Site resolves to | The summary and liveness then use |
|---|---|
| function atoms | those functions' summaries, `USE` and `PASS` |
| one undefined symbol | that external's table entry |
| an OS-adapter slot | its declared arity; the arguments count as kept unless every slot is in `OSI_QUIET` (no keep, write or free) |
| anything else (`TOP`) | the old rule: everything kept, a0-a7 read |

A site not reached yet calls nothing. That is exact at the fixpoint, because reaching it reruns the readers.
Without `--fnptr`/`--channels`, every indirect call stays `TOP`.

A pass-1 snapshot can be optimistic for sites in functions analysed later in the same pass (the ROM bodies are
analysed last). `--stack-ires FILE` therefore writes the resolutions a run found and seeds them into the next
run. Seeding is sound: a seed is a value the site already reached, so it is below the fixpoint value. The
evidence-grade pass-1 numbers below are from a seeded run, and the resolutions were stable: a second seeded run
wrote back the same 4,078 sites (3,464 OS-adapter, 227 function atoms, 387 `TOP`).

## Results

Same inputs and options as `../index/README.md`: the pt-types set, rev3 ROM bodies, `--ext-table`,
`--merge-writes`, `--index --gtable g_ic:320:4:25`, A-TIDX none. The columns are:

- "index": this tool without the option. It reproduces the index column of `../index/README.md` exactly, so the
  shared-path copy fix changes none of these counts;
- "stack 1": `--stack-summaries` at cf628f89 (step 1);
- "stack 2": step 2, seeded with the resolutions of an earlier pass-1 run;
- "stack 2, unseeded": step 2 without seeds, optimistic for sites not reached yet. Not evidence.

The summaries take about 5 s. After the seeded run, 17,425 of 24,080 (function, register) summaries are plain (no
retain, every range known).

**Candidate writers after one global pass** (lower bounds, as in `../index/README.md`):

| Field | index | stack 1 | stack 2 | stack 2, unseeded |
|---|---|---|---|---|
| vap+312 | 711 | 690 | 683 | 679 |
| vap+324 | 709 | 688 | 681 | 677 |
| node+0 | 647 | 626 | 619 | 615 |
| g_ic+16 | 523 | 511 | 511 | 511 |
| ebd+4 (eb+4) | 898 | 863 | 855 | 851 |
| ebd+64 | 897 | 862 | 854 | 850 |
| ebd+76 | 895 | 860 | 852 | 848 |

**First escapes** (`PTSTO_DEBUG=esctype`; every one of them happens in pass 1):

| | index | stack 1 | stack 2 | stack 2, unseeded |
|---|---|---|---|---|
| `G-ESC g_ic` | `hostap_input+0x64` spill-to-escaped-stack | `hostap_input+0x532` stack-escape | `hostap_input+0x532` stack-escape | `hostap_input+0x682` indirect-unresolved |
| vap | `wifi_create_softap+0x4c` global-content-escaped | the same | the same | the same |
| node | `wifi_create_softap+0x6c` field-of-escaped | the same | the same | the same |
| ebd.eb | `pp_attach+0xe6` store-through-untracked | the same | the same | the same |

`STACK` lines in the seeded run (one per site and verdict): 997. Of those, 430 are refined at analysed callees, 173
are constant-length copies into the frame and 394 fall back. At step 1 the figures were 325 refined and 492
fallbacks.

In `hostap_input` the calls at `+0x56` (`wifi_get_macaddr`), `cnx_node_search` (twice) and `ieee80211_gettid` are
refined. The first fallback is at `+0x532`, `ic_ebuf_recycle_rx`, on a1. A1 holds the buffer address that
`wifi_get_macaddr` leaves there on its early return. `cnx_node_search` and `ieee80211_gettid` hand it back
untouched. The liveness check keeps it, correctly: `ic_ebuf_recycle_rx` (ROM) tail-calls through `pp_wdev_funcs`
slot +436, and that site is still `TOP` under `--fnptr`, so it may read a1.

The slot does not resolve because of how the table is built. `pp_wdev_funcs` points to a heap table allocated in
`wdev_funcs_init` (auto-alloc type `@wdev_funcs_init+0x3c`), and that type escapes at `lmacDiscardAgedMSDU`
(indirect-unresolved, in ROM). Once it has escaped, every slot load returns X | ESC. This is a points-to limit
of the `--fnptr` model, not of the summaries. The unseeded run shows what resolving it would buy: `g_ic` then
first escapes at `hostap_input+0x682` (indirect-unresolved), which is not a stack root.

## Verdict

- The negative control and the `hostap_input` call at `+0x56` are refined. The a1 liveness check and the
  resolved indirect calls work in the controls. On C3 they add 105 refined sites and lower every writer count
  except `g_ic+16`.
- `g_ic` still first escapes from a stack root at `hostap_input+0x532`, so no lemma closes.
  - The remaining cause is the unresolved `pp_wdev_funcs` slot.
  - The next step belongs to the points-to model, not this lane: keep the wdev function table
    (`@wdev_funcs_init+0x3c`) from escaping at `lmacDiscardAgedMSDU`, or resolve that ROM call.
- vap, node and eb still enter ESC at the same sites as before:
  - `wifi_create_softap+0x4c` and `+0x6c`, through `g_ic`;
  - `pp_attach+0xe6`.
- No PROOF file is written.

## Step 3: the `pp_wdev_funcs` table (merged with pt-ppbases/pt-recheck)

After step 2 the first stack fallback in `hostap_input` was at `+0x532`: `ic_ebuf_recycle_rx` (ROM) tail-calls
through `pp_wdev_funcs` slot +436. The wdev function table (`@wdev_funcs_init+0x3c`, zalloc'd and filled by
`wdev_funcs_init`) escaped at `lmacDiscardAgedMSDU`, a ROM body that tail-calls through slot +260.

**Cause: the load_rom addend bug, not pass-1 ordering.**

- Both ROM bodies load `pp_wdev_funcs` with lui + a negative immediate. Before pt-ppbases' fix (1643343c),
  load_rom named that load `pp_wdev_funcs + 1704` instead of `pp_wdev_funcs + 0`. That word is never stored, so
  the slot load gave X, the call was unresolved, and its argument registers escaped. a5, which still held the
  table pointer, is one of them.
- With the fix, this lane merges claude/pt-recheck (52b97b7d, which contains pt-ppbases 208184e5). The table
  no longer enters ESC, and both slots resolve:
  - `ic_ebuf_recycle_rx` reaches `ppRecycleRxPkt`;
  - `ppRecycleRxPkt` reaches `wDev_AppendRxBlocks` and `esf_buf_recycle`.
- Ordering is not the cause. A new control builds the same shape with the init function analysed after the call
  site: a table pointer in a `.bss` global, the table zalloc'd and filled later (CASE 16/17). With
  `--fnptr --auto-alloc --zero-init` it resolves at the fixpoint. The first read gives NULL (calls nothing) and
  the init's stores then grow it.

**One more stack fallback, fixed here.** With the table resolved, `ic_ebuf_recycle_rx` still retained a1. The chain
runs `ppRecycleRxPkt` -> `esf_buf_recycle` -> `_free` through the OS adapter, and the summaries treated every
OS-adapter slot outside `OSI_QUIET` as retaining all eight argument registers. That slot has arity 1, so the stale
a1 never reaches it. Now:

- a slot retains only its declared arguments (osi_arity; 8 for a variadic or unknown slot);
- liveness already used that arity.

The new control is CASE 18/19: a stale a1 at an arity-1 slot does not escape; the address in a0 does.

**Pass-1 results** (the step-2 configuration, `--stack-summaries --stack-ires`, seeded; resolutions stable).
"ppbases" adds `--rom-init --data-zero --count-loops --ctz-range`, the pt-ppbases options (A-ROMBSS accepted
with its mechanical check). "unseeded" is optimistic and not evidence.

| Field | addend fix only | + stack (seeded) | + stack, unseeded | ppbases only | ppbases + stack (seeded) |
|---|---|---|---|---|---|
| vap+312 | 684 | 656 | 652 | 680 | 652 |
| vap+324 | 682 | 654 | 650 | 678 | 650 |
| node+0 | 620 | 592 | 588 | 616 | 588 |
| g_ic+16 | 500 | 488 | 488 | 496 | 484 |
| ebd+4 (eb+4) | 873 | 830 | 826 | 24 | 24 |
| ebd+64 | 872 | 829 | 825 | 23 | 23 |
| ebd+76 | 870 | 827 | 823 | 20 | 20 |

First escapes:

| | addend fix only | + stack (seeded) | ppbases only | ppbases + stack (seeded) |
|---|---|---|---|---|
| `G-ESC g_ic` | `hostap_input+0x64` spill-to-escaped-stack | `hostap_input+0x682` indirect-unresolved | `hostap_input+0x64` spill-to-escaped-stack | `hostap_input+0x682` indirect-unresolved |
| vap | `wifi_create_softap+0x4c` | the same | the same | the same |
| node | `wifi_create_softap+0x6c` | the same | the same | the same |
| ebd.eb | `pp_attach+0xe6` | the same | `ppEnqueueRxq+0x400414a0` (ROM) global-content-escaped | the same as ppbases only |

With the stack summaries, every stack call site in `hostap_input` is now refined:

- `wifi_get_macaddr` at `+0x56`;
- `cnx_node_search` (twice);
- `ieee80211_gettid`;
- `ic_ebuf_recycle_rx` at `+0x532`.

`g_ic` no longer first escapes from a stack root. Its first escape is `hostap_input+0x682`: an indirect call
through a function pointer loaded from offset 48 of a structure. That site resolves to `TOP` (unresolved), and its
arguments carry `&g_ic`. That is the next root, and it is a function-pointer question, not a stack question.

The `STACK` lines in the seeded ppbases + stack run: 511 refined, 173 refined copies and 322 fallbacks. At step 2
the figures were 430 refined and 394 fallbacks.

vap and node still first escape at `wifi_create_softap` through `g_ic`, so no lemma closes and no PROOF file is
written.

## Controls

`controls-stack.sh` (`c_stack.S`, one scenario per `--defsym CASE=n`) has 33 checks and 10 mutants. Each check runs
without and with the option where both matter.

- Negative, the `hostap_input` pattern: a node is spilled, a callee memcpy's 6 bytes into a frame buffer, and
  `&g_obj` is spilled after the call. The frame escapes without the option. With it:
  - ESC is empty;
  - the `STACK` line shows the write range;
  - under `--fnptr`, `g_obj` no longer escapes.
- Positives, where the frame must still escape. The callee:
  - stores the pointer into a global (retain);
  - passes it to an indirect call;
  - returns it, and the caller keeps the result.
- Read: a callee that loads the node's slot makes the node escape (`stack-read`). Reading another slot does not.
- Write join: a callee stores X | ESC into the frame, and the caller's reload through it is a writer.
- Unused register: an unknown-offset stack address in a register the callee never uses does not escape.
- Per-register return: the address comes back only in a1, a1 is dead, and the caller keeps a0: no escape.
- a1 liveness (step 2). The address comes back in a1, and then:
  - the caller reads a1 and keeps it: escape;
  - a1 reaches a callee that never reads it: no escape;
  - a1 reaches a callee that stores it: escape;
  - a callee passes a1 through untouched and the caller then keeps it: escape.
- Indirect calls (step 2): a tail call through an initialised function table.
  - Without `--fnptr` the frame escapes.
  - With `--fnptr`, a table entry that only writes 4 bytes is refined; an entry that keeps the pointer escapes.
- Heap function table (step 3): a table pointer in a global, the table zalloc'd and filled by an init function
  that the analysis reaches after the call site. Without `--fnptr` the frame escapes. With `--fnptr
  --auto-alloc --zero-init`, an entry that only writes is refined; an entry that keeps the pointer escapes.
- OS-adapter arity (step 3): a stale address in a1 at an arity-1 slot does not escape under `--fnptr`. The
  address in a0 at a slot outside `OSI_QUIET` does escape.
- Copy (the shared-path fix, with or without the option): a memcpy of a node pointer into a never-stored slot
  makes the reload a writer. The base tool (8cc7400c) misses this writer.
- Mutants, each failing at least one check:
  - stores of the pointer not counted as retain;
  - read slots not escaped;
  - written slots not joined;
  - copied words not placed;
  - every returned register treated as dead;
  - resolved indirect calls calling nothing;
  - ptsto not reporting resolutions (every site unreached);
  - callees reading no registers;
  - OS-adapter slots never retaining;
  - returns ignored.

`../controls/run.sh`, `../node/controls/run.sh`, `../eb/controls-eb.sh`, `../types/controls-types.sh`,
`../ext/run.sh`, `../index/controls-index.sh`, `../controls-chan/run.sh`, `../ppbases/controls-ppbases.sh` and
`../recheck/controls-othertools.sh` pass unchanged.

## Reproduction

As in `../index/README.md`, plus `--stack-summaries --stack-ires ires.json` (and `PTSTO_DEBUG=esctype` for the
first escapes), run twice: the first run writes the seeds and the second uses them. Run on the largest build host
under an address-space limit. Pass 1 takes under a minute seeded and about 4 minutes unseeded (CPython). Every
figure here is from pass 1.
