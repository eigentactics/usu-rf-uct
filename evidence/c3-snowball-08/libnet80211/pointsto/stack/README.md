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
- adds an unknown-offset stack address to each returned register that is live after the call;
- does not mark the frame escaped.

Any other case keeps the old rule. That covers indirect or unresolved targets, retain, unknown ranges, an unknown
offset that is dereferenced, a range at or above the entry sp, and a read slot that holds a stack address. Each
such call site prints a `STACK` line saying which way it went and why.

The C3 summary for `wifi_get_macaddr`'s second register: it writes 6 bytes at +0 and reads nothing. It may also
return the pointer in a1, on the early return for an out-of-range interface, where a1 is left untouched.

## Results

Same inputs and options as `../index/README.md` (the pt-types set, rev3 ROM bodies, `--ext-table`,
`--merge-writes`, `--index --gtable g_ic:320:4:25`, A-TIDX none). "stack" adds `--stack-summaries`.
The summaries take 3.5 s; 15,614 of 24,080 (function, register) summaries are plain (no retain, every range known).

**Candidate writers after one global pass** (lower bounds, as in `../index/README.md`). "index" is this tool
without the option. It reproduces the index column of `../index/README.md` exactly, so the shared-path copy fix
changes none of these counts. "stack, diag" adds `--diag-stack-a1-noret`, which is not evidence.

| Field | index | stack | stack, diag |
|---|---|---|---|
| vap+312 | 711 | 690 | 690 |
| vap+324 | 709 | 688 | 688 |
| node+0 | 647 | 626 | 626 |
| g_ic+16 | 523 | 511 | 511 |
| ebd+4 (eb+4) | 898 | 863 | 862 |
| ebd+64 | 897 | 862 | 861 |
| ebd+76 | 895 | 860 | 859 |

**First escapes** (`PTSTO_DEBUG=esctype`):

| | index (`../index/README.md`, two passes; this tool, one pass) | stack, one pass | stack, diag, one pass |
|---|---|---|---|
| `G-ESC g_ic` | `hostap_input+0x64` spill-to-escaped-stack | `hostap_input+0x532` stack-escape | `hostap_input+0x682` indirect-unresolved |
| vap | `wifi_create_softap+0x4c` global-content-escaped | the same | the same |
| node | `wifi_create_softap+0x6c` field-of-escaped | the same | the same |
| ebd.eb | `pp_attach+0xe6` store-through-untracked | the same | the same |

A first escape is printed when it happens. All four of these happen in pass 1, so later passes cannot move them.
A two-pass run with the option, stopped in pass 2 to free the build host, printed the same four lines in pass 1.

`STACK` lines after one pass (one per site and verdict): 990. Of those, 325 are refined at analysed callees, 173 are
constant-length copies into the frame (`refined-copy`) and 492 fall back. The most common fallbacks are callees that retain the pointer
through OS-adapter or queue/event calls: `esp_mesh_push_to_nwk_queue`, `esp_wifi_ipc_internal`,
`wifi_mesh_event_post` and `wifi_event_post`. Unresolved indirect calls are next.

In `hostap_input`:

- refined: `wifi_get_macaddr` (`+0x56`), the two `cnx_node_search` calls and `ieee80211_gettid`;
- falls back first: `ic_ebuf_recycle_rx` (`+0x532`), on a1.

That a1 is stale. `wifi_get_macaddr` leaves its buffer pointer in a1 on its early return, and `cnx_node_search`
and `ieee80211_gettid` hand a1 back untouched.

## Verdict

The negative control and the `hostap_input` call at `+0x56` are now refined. The first escape of `g_ic` moves
off the `+0x64` spill. It still escapes from a stack root, though, later in the same function: at `+0x532`, a stale
stack address left in a1 reaches `ic_ebuf_recycle_rx`. The summary of that ROM body retains a1, because it passes
every argument register to an indirect tail call through `pp_wdev_funcs`. The stale a1 comes from
`wifi_get_macaddr`'s early return. Two possible next steps:

- resolve indirect calls inside the summaries through `--fnptr`'s function atoms (the table slot names the
  callee, whose arity and summary then apply); or
- a ruling on A-RET32 ("C-compiled callers never read a1 after a call to a function returning 32 bits or
  less"). Under it, `--diag-stack-a1-noret` moves `g_ic`'s first escape to `hostap_input+0x682`
  (indirect-unresolved), which is not a stack root. That run is diagnostic only.

vap, node and eb still enter ESC at the same sites as before: `wifi_create_softap+0x4c` and `+0x6c` (through
`g_ic`), and `pp_attach+0xe6`. So no heap lemma closes, and no PROOF file is written.

## Controls

`controls-stack.sh` (`c_stack.S`, one scenario per `--defsym CASE=n`): 20 checks and 6 mutants. Each check runs
without and with the option where both matter.

- Negative, the `hostap_input` pattern:
  - a node is spilled;
  - a 6-byte memcpy goes into a frame buffer through a callee;
  - `&g_obj` is spilled after the call.
  The frame escapes without the option. With it, ESC is empty, the `STACK` line shows the write range, and under
  `--fnptr` `g_obj` no longer escapes.
- Positives, where the frame must still escape:
  - the callee stores the pointer into a global (retain);
  - the callee passes it to an indirect call;
  - the callee returns it and the caller keeps the result.
- Read: a callee that loads the node's slot makes the node escape (`stack-read`). Reading another slot does not.
- Write join: a callee stores X | ESC into the frame, and the caller's reload through it is a writer.
- Unused register: an unknown-offset stack address in a register the callee never uses does not escape.
- Per-register return: the address comes back only in a1, which is dead, and the caller keeps a0: no escape.
- Copy (the shared-path fix, with or without the option): a memcpy of a node pointer into a never-stored slot
  makes the reload a writer. The base tool (8cc7400c) misses this writer.
- Mutants, each failing at least one check:
  - stores of the pointer not counted as retain;
  - read slots not escaped;
  - written slots not joined;
  - copied words not placed;
  - every returned register treated as dead;
  - returns ignored.

`../controls/run.sh`, `../node/controls/run.sh`, `../eb/controls-eb.sh`, `../types/controls-types.sh`,
`../ext/run.sh`, `../index/controls-index.sh` and `../controls-chan/run.sh` pass unchanged.

## Reproduction

As in `../index/README.md`, plus `--stack-summaries` (and `PTSTO_DEBUG=esctype` for the first escapes). Run on the
largest build host. Pass 1 takes under a minute (CPython). Every figure here is from pass 1.
