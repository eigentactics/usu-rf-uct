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

## Step 4: the callback table behind `hostap_input+0x682`

**The site.** At `hostap_input+0x682` the target is `*(*(g_ic+436) + 48)`. `g_ic` is reloaded from the frame
slot spilled at `+0x64`. Before it, a check selects ethertype 0x888e. The arguments are a0-a3. `&g_ic` is
still in a5, and an unresolved call escapes all eight argument registers, so `g_ic` escaped there.

- **The holder.** `g_ic+436` holds the `struct wpa_funcs *` that ESP-IDF registers.
  `esp_wifi_register_wpa_cb_internal` (libnet80211 `ieee80211_supplicant.o`) stores its argument there.
  `esp_wifi_unregister_wpa_cb_internal` frees it and stores 0.
- **The caller.** The only caller of register is `esp_supplicant_init`
  (`components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c:582`, ESP-IDF v6.1.1), which passes `wpa_cb`,
  os_zalloc'd at `:532`. Register and unregister are declared only in
  `esp_supplicant/src/esp_wifi_driver.h`, which is not public API.
- **The table type.** `struct wpa_funcs` (`esp_wifi_driver.h:138`) is 28 function pointers. Offset 48 is
  field 12, `wpa_ap_rx_eapol`.
- **The slot.** Its only assignment in `components/` is `esp_wpa_main.c:549`
  (`wpa_cb->wpa_ap_rx_eapol = wpa_ap_rx_eapol`, under `CONFIG_ESP_WIFI_SOFTAP_SUPPORT`, default y). It runs
  before registration. Nothing else writes `wpa_cb` as a whole, apart from the zeroing allocation.
- **So the call is** to ESP-IDF's `bool wpa_ap_rx_eapol(void *hapd_data, void *sm_data, u8 *data, size_t
  data_len)`, which takes four arguments.

**Writers of `g_ic+436..439`.**

- ROM: `romflow.py` (review 68, claude/pt-apply 446c1313) on the rev0, rev3 and rev101 listings finds no store
  to `g_ic+436..439` and no store through `g_ic` at an unknown offset (18, 18 and 17 functions derive
  `g_ic`).
- Flash and ROM-bound bodies: the run's own anchor-aware census (`--gfield g_ic:436:4`, GWRITE) and the
  in-run writer check below. The check found two more writers, which led to two fixes:
  - `ieee80211_set_appie+0x64`: an indexed store whose index went through `zext.b`. `--index` did not model
    `zext.b`, so the index was "any" and covered the whole of `g_ic`. Now `zext.b` is `andi 255`, giving
    `g_ic+636..`, which never reaches the holder.
  - `esp_wifi_set_ap_key_internal+0x66`: stores NULL into a key-table word indexed by a node byte (+308, via
    `ieee80211_get_ptk`). That index is unbounded without the node+308 lemma, but a NULL store keeps the
    claim "the holder holds NULL or the table". The check therefore permits stores whose only value is 0.

**The model** (`--cb-tables stack/cb_tables.json`, with `--fnptr` and `--ext-table`):

- A load of the holder word gives `NULL | &@cb:wpa_funcs`. `@cb:wpa_funcs` is a pseudo-global whose word 48
  holds the address of the undefined symbol `wpa_ap_rx_eapol`. Its other words read X.
- The call then resolves to that external. Its table entry (in the same file) passes four arguments and
  retains the three pointers (conservative), so a4-a7 are not passed.
- Stores at unknown offsets still arrive through SMEAR. If the holder's global has escaped, its loads add
  X | ESC, as before.
- Every store into a holder word is checked during the run. One that is neither from a listed writer nor
  NULL-only voids the table for the rest of the run (`CBTABLE ... void:written by SITE`). Otherwise the line
  says `applied`.

**One more enabling fix, `--osi-tail`.** With the table in place, the next first escape of `g_ic` was
`ieee80211_ampdu_stop_age_timer.isra.0+0x26`. That is an OS-adapter call made as a tail jump
(`_timer_disarm(&g_ic+588)` through `jr`), which the main loop handled as an unresolved indirect tail call. With
`--osi-tail`, a `jr` whose target holds only adapter-slot atoms is that adapter call followed by the return,
exactly as the `jalr` form is handled.

**Results** (pass 1; pt-ppbases options `--rom-init --data-zero --count-loops --ctz-range`; stack runs seeded,
resolutions stable). "osi" is `--osi-tail`, "cb" is `--cb-tables`, and "stack" is `--stack-summaries`. The
`zext.b` change applies to every `--index` run.

| | ppbases (step 3) | ppbases + zext.b | + osi | + osi + cb | + stack + osi + cb |
|---|---|---|---|---|---|
| vap+312 | 680 | 675 | 681 | 681 | 653 |
| vap+324 | 678 | 673 | 679 | 679 | 651 |
| node+0 | 616 | 612 | 616 | 616 | 588 |
| g_ic+16 | 496 | 456 | 464 | 464 | 463 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | 24 / 23 / 20 | 24 / 23 / 20 | 24 / 23 / 20 | 24 / 23 / 20 |
| `G-ESC g_ic` | `hostap_input+0x64` | `hostap_input+0x64` | `hostap_input+0x64` | `hostap_input+0x64` | `ieee80211_ht_attach+0x120` osi-slot:_timer_setfn |
| vap / node | `wifi_create_softap+0x4c` / `+0x6c` | the same | the same | the same | the same |

The step-3 "ppbases + stack" run had `g_ic` at `hostap_input+0x682`. With `zext.b` but without the table, it
moved to `ieee80211_ampdu_stop_age_timer.isra.0+0x26`; with `--osi-tail` and the table, to
`ieee80211_ht_attach+0x120`.

**The next root:** `_timer_setfn(&g_ic+588, ieee80211_ampdu_timeout, NULL)`. The OS adapter keeps a pointer to
the 20-byte `ETSTimer` embedded in `g_ic`. Because escapes are per global, all of `g_ic` escapes there, and the
holder's loads then add X | ESC. So `hostap_input+0x682` is still unresolved at this snapshot, although the table
is applied. A per-slot extent for the timer slots would fix that root: the adapter reads and writes only the
timer struct's words and calls `func(arg)`. Under `--channels`, pt-channels' timer model binds `arg` to the
callback, but `--cb-tables` needs `--fnptr`, and the two function-pointer models are exclusive.

vap and node still first escape at `wifi_create_softap` (through `g_ic`). No lemma closes and no PROOF file is
written.

## Step 5: OS-adapter timer slots, and copies from globals

**Timer slots.** After step 4, `g_ic` first escaped at `ieee80211_ht_attach+0x120`, where the call is
`_timer_setfn(&g_ic+588, ieee80211_ampdu_timeout, NULL)`. Any OS-adapter slot that retains (`OSI_RETAIN`)
escaped all of its arguments and their contents. So a timer struct embedded in `g_ic` escaped `g_ic`.

The C3 adapter's timer slots are `esp_coex_common_timer_*_wrapper` (`esp_coex/esp32c3/esp_coex_adapter.c`) and
`timer_arm_wrapper` (`esp_wifi/esp32c3/esp_adapter.c`). They call ESP-IDF's `ets_timer_*`
(`esp_timer/src/ets_timer_legacy.c`, built for every non-linux target). The C3 ROM linker scripts do not bind
`ets_timer_*`. What those functions do with the `ETSTimer` (`esp_rom/esp32c3/include/esp32c3/rom/ets_sys.h:179`,
20 bytes):

- `ets_timer_setfn` zeroes the struct the first time and writes the magic value at +4. It then
  `esp_timer_create`s with `.callback = pfunction, .arg = parg` and stores the handle at +16.
- `arm`, `arm_us`, `disarm` and `done` read +4 and +16. `done` also writes them.
- None of them keeps a pointer to the `ETSTimer`.

`--osi-timer-extent` (with any function-pointer model, so with `--fnptr` and `--cb-tables`). For `_timer_setfn`,
`_timer_arm`, `_timer_disarm`, `_timer_done` and `_timer_arm_us`:

- a0 does not escape. Its 20 bytes take X; this is recorded as a write `off 0 width 20`, and zero-init falls
  back to X for that object;
- for `_timer_setfn`, the callback and its argument still escape (`osi-timer-cb:_timer_setfn`). The escaped
  callback becomes an external entry (`FN-ESC`), so it is analysed as called from another context, with
  a0 = X | ESC, which includes the bound argument;
- the other arguments are scalars.

**Copies from globals** (found by the next root, `wifi_connect_process+0x1b0`):

- `memcpy(sp+24, g_ic + 720 + 6*i, 6)` with `i` a byte gives an element-set source under `--index`. The copy
  read every word of `g_ic` (its `ioff` is None), including a word holding `&g_ic`. Now an element-set source
  copies only the words its elements cover (`--index` only).
- Soundness fix (shared, with `--fnptr`): a copy from an escaped global (GESC) now carries X | ESC. `loadfield`
  already did this; the copy path did not, so outside stores into an escaped global were lost through memcpy.
  Control: `c_ecopy.S` CASE 2; the step-4 tool misses that writer.

**`--stack-subword-scalar`** (opt-in; needs a ruling to count). With it, a callee's byte or halfword loads from
the caller's frame read no pointer. That matches the main loop's existing rule, which makes a sub-word load X.
Block reads (memcpy) still count. It changed nothing on C3: the step-4 frame read was a memcpy.

**Results** (pass 1; pt-ppbases options; the stack runs seeded, resolutions stable). Every run here includes
`--cb-tables`, `--osi-tail` and `--osi-timer-extent`.

| | step 4 (stack) | + timer extent | + element/GESC copies | + `--stack-subword-scalar` | no stack summaries |
|---|---|---|---|---|---|
| vap+312 / +324 | 653 / 651 | 593 / 591 | 565 / 563 | 565 / 563 | 621 / 619 |
| node+0 | 588 | 586 | 559 | 559 | 614 |
| g_ic+16 | 463 | 435 | 435 | 435 | 436 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | the same | the same | the same | the same |
| `G-ESC g_ic` | `ieee80211_ht_attach+0x120` | `wifi_connect_process+0x1b0` stack-read | `ieee80211_assoc_req_construct+0x232` store-through-untracked | the same | `hostap_input+0x64` |
| vap | `wifi_create_softap+0x4c` | the same | `ieee80211_assoc_req_construct+0x232` global-content-escaped | the same | `wifi_create_softap+0x4c` |
| node | `wifi_create_softap+0x6c` | the same | `ieee80211_assoc_req_construct+0x232` field-of-escaped | the same | `wifi_create_softap+0x6c` |

vap and node now first escape somewhere other than `wifi_create_softap`, but still only through `g_ic`'s escape.
The `wpa_funcs` table stays `applied`. `hostap_input+0x682` is still `TOP` in this snapshot only because `g_ic`
escapes first elsewhere.

**The next root:** `ieee80211_assoc_req_construct+0x232`, `sb s6,1(a5)`. It is a byte store, through an untracked
frame-buffer pointer, of a word loaded from a structure. The store path escapes a tracked value whatever the
store's width. A byte store cannot carry a pointer that the model could load back as one, because sub-word loads
are X. So an opt-in "sub-word stores carry X" (the store-side dual of `--stack-subword-scalar`) is the candidate.
It needs the same ruling.

## Step 6: sub-word stores and loads as scalars, with the byte-assembly guard

Ruling 2026-12-22 (COORDINATOR-NOTES): sub-word loads and stores may be treated as scalars, but only behind a
mechanical guard for byte-assembled pointers. Where the guard fires, the pointer is kept and escapes.

**`--subword-store-scalar`** (main loop). An `sb`/`sh` store writes X (a scalar), except in a guarded function.

- A function is guarded (`SHIFTPTR`) once one of its right shifts (`srli`/`srai`/`srl`/`sra`) has a source that
  may hold a pointer. Such a function can store the shifted parts of a pointer to adjacent bytes (a packed
  struct). There its sub-word stores keep their values, and the function reruns at once.
- One exception: a `srli`/`srai r, k` whose source was set, in the same straight-line run, by `slli r, _, k`.
  That pair is the zero or sign extension of the low bits (GCC's zext.h, also with another instruction scheduled
  between). It extracts no upper part.
- Output: `## SUBWORD N scalarised sub-word stores of possible pointers; M functions guarded`, plus one
  `SUBWGUARD fn+0xaddr` line per guarded function.

**The `--stack-subword-scalar` guard** (stackuse; that option came in step 5).

- A dropped sub-word load through a parameter tags its result. If a tagged value is combined, stored, passed to a
  call or returned, the dropped reads count after all. "Combined" means any ALU operation except `andi`/`zext`
  and compares, so this is "words reassembled from byte loads".
- A tagged value that is only compared stays dropped.

Not covered by either guard: a byte-copy loop that moves a pointer through memory one byte at a time (`lbu` then
`sb`). The main loop's existing rule (a sub-word load is X) already misses that pattern; it is not new here.

**Results** (pass 1; pt-ppbases options plus `--cb-tables --osi-tail --osi-timer-extent`; stack runs seeded,
resolutions stable):

| | step 5 (stack) | + `--subword-store-scalar` + both guards (stack) | the same, no stack summaries |
|---|---|---|---|
| vap+312 / +324 | 565 / 563 | 566 / 564 | 622 / 620 |
| node+0 | 559 | 560 | 615 |
| g_ic+16 | 435 | 436 | 437 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | the same | the same |
| `G-ESC g_ic`, vap, node | `ieee80211_assoc_req_construct+0x232` | `ieee80211_assoc_req_construct+0x24a` | g_ic `hostap_input+0x64`; vap/node `wifi_create_softap` |
| sub-word stores scalarised / functions guarded | - | 123 / 48 | 132 / 52 |

Without the `zext.h` exception, `ieee80211_assoc_req_construct` itself was guarded (its `slli 16; srli 16` length
arithmetic), and `+0x232` stayed the root. With it, `+0x232` is scalarised. The writer counts are pass-1 lower
bounds; they moved by one, as such counts do when the first escape moves within a function.

**The next root:** `ieee80211_assoc_req_construct+0x24a`, `memcpy(frame + 2, s4 + 4, len)`, where `len` is the
byte at `s4+0`. The length is not a constant, so the block-copy model copies every word of `s4`'s object into
untracked memory (`copy-to-untracked`). That carries `&g_ic`, vap and node. `s4` is a length-prefixed byte string
(an SSID-style element). A per-type "byte string" layout, or a census that its object holds no pointers past +4,
would resolve it.

## Step 7: byte-copy loops, and a census-backed pointer-free `s_wifi_nvs`

**The byte-copy guard** (ruling 2026-12-22: byte-copy loops must be modelled as block copies). It is a shared
fix in the main loop, not behind an option, and it only adds values.

- A sub-word load now also yields a tag `('BL', load site)`. `LOADC[site]` records the pointers the loaded
  object may hold at that byte:
  - at a known offset: the words overlapping the byte, plus the object's smear, plus ESC if the object escaped;
  - otherwise: the whole object.
- A sub-word store of a tagged value copies that content into the destination: smeared into a tracked or
  global object, joined into the frame words, or escaped (`bytecopy-to-untracked`).
- The tag survives moves, `andi`/`zext`, and the `--index` branch narrowing.

Before, a byte loop copying a pointer between objects lost it. The guard costs precision: on its own it moved
`g_ic`'s first escape earlier.

**The `+0x24a` source.** `s4` is either `*g_wifi_nvs + 4` or the return of `sta_get_owe_data`, which is
`*g_wifi_nvs + 1052`. `g_wifi_nvs` is written only by `net80211_data_ptr_init`, which stores `&s_wifi_nvs`
(census row). So the copy reads the static 1484-byte NVS configuration object `s_wifi_nvs`.

**The census** ([census-s_wifi_nvs.txt](census-s_wifi_nvs.txt)). `globflow.py` (anchor- and addend-aware)
was run over libnet80211.a for `s_wifi_nvs:0-1483`. It found 117 STORE, 4 INDEXED and 48 BULK rows and 14
escape groups (68 sites). Rows in three held (private) functions are withheld (24 rows; see coordinator).

- **Word stores.** Every word store (`sw`, 16 STORE rows plus the INDEXED one) stores a constant, a length
  clamped to 32, an enum value from the API, 0, or a copy of another `s_wifi_nvs` word.
- **Sub-word stores.** These are scalars under the sub-word ruling. None of the 26 functions that make them is
  guarded (none shifts a possible pointer: compared with the run's SUBWGUARD list).
- **BULK rows.** They copy configuration strings, BSSIDs, frame bytes or country data, sprintf text, or memset.
- **Escape groups:**
  - the NVS adapter calls (`nvs_open`'s handle and `nvs_get_*`/`set_*` data, through the item table that
    `wifi_nvs_cfg_item_init` builds);
  - console text (`wifi_log`);
  - `hexstr2bin` (bytes);
  - three callees that receive `s_wifi_nvs+0` in a4 or a5. None reads either register (step 8).
- **Other archives.** libpp, libespnow and libsmartconfig also reference `g_wifi_nvs`. Each use there is a
  load (`lbu`/`lw` at +1185, +1341, +1480 and +0). The ROM linker scripts do not name it.
- **Incomplete.** A globflow run over all eight Wi-Fi archives plus the ROM bodies was started. It did not
  finish within the slot and was stopped, so those two scopes rest on the read-only check above.

**`--scalar-objects FILE`** (scalar-objects/1; C3 file [scalar_objects.json](scalar_objects.json): `s_wifi_nvs`
[0, 1484)):

- Loads inside a declared range read X.
- A block copy whose extent lies inside a range copies X. The extent is the constant length; or, under
  `--index`, the length register's range; or the rest of the section when the length is unknown, as the copy
  model already keeps copies inside their object.
- A byte load inside a range records no content.
- In-run check:
  - an exact-offset write into a range, by a function the census does not list, through a base that can only be
    the object, voids the claim (`SCALAROBJ ... void:written by SITE`);
  - unknown-offset writes and writes through bases that may also be other objects are counted for review
    (`unknown-offset or aliased writes outside the census list: N`). The anchor-aware census is their
    authority.
- Writers may be listed by sha256 (`writers_sha256`), so held function names stay out of tracked text.

On C3 the claim stays applied. 348 aliased or unknown-offset writes are listed. One of them is
`ieee80211_assoc_resp_construct+0x22e`, a node-field store whose base also holds `s_wifi_nvs` in the points-to
result.

**Results** (pass 1, seeded; pt-ppbases options plus `--cb-tables --osi-tail --osi-timer-extent
--subword-store-scalar --stack-subword-scalar`). The byte-copy guard is in every column.

| | step 6 (no byte-copy guard) | + byte-copy guard | + `--scalar-objects` | + `--scalar-objects`, no stack summaries |
|---|---|---|---|---|
| vap+312 / +324 | 566 / 564 | 595 / 593 | 502 / 500 | 623 / 621 |
| node+0 | 560 | 589 | 497 | 617 |
| g_ic+16 | 436 | 464 | 422 | 423 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | the same | the same | the same |
| `G-ESC g_ic` | `ieee80211_assoc_req_construct+0x24a` | `wifi_create_sta+0x56` | `ieee80211_encap_esfbuf+0x2de` | `hostap_input+0x64` |
| vap / node | the same site as `g_ic` | `wifi_create_softap+0xb2` | `ieee80211_encap_esfbuf+0x2de` | `wifi_create_softap` |

**The next root:** `ieee80211_encap_esfbuf+0x2de`, `global-content-escaped`.

## Step 8: the a4/a5 callees, and aliased stores into pointer-free objects

**The three callees that receive `s_wifi_nvs+0` in a4/a5** (census escape rows; checked before any proof cites
the census). Results of stackuse's entry liveness over the libpp members:

- `ic_get_next_bcnoffset` tail-calls `wDev_Get_Next_BcnOffset`; `wDev_enable_low_rate` tail-calls
  `hal_mac_enable_low_rate`, which calls `phy_enable_low_rate` (ext table: 0 arguments).
- For all four bodies, USE is empty (no argument register is read before it is written). PASS does not
  contain a4 or a5, so neither may reach a return unwritten.
- `pm_wake_done` writes a4 and a5 before it reads them.

So none of the three reads the `s_wifi_nvs` address. None of them is ROM-bound (the C3 ROM linker scripts do not
name them).

**`ieee80211_encap_esfbuf+0x2de`** (`sw a4,0(a2)`). `a4` is a word loaded from the TX descriptor with one flag
bit OR-ed in. `a2` is the descriptor pointer, which the points-to result also lets be several escaped globals:

- `s_wifi_nvs`;
- three `.rodata...str1.4` string sections;
- `bars` (pp.o `.dram1.3`).

`a4` carries pointer atoms from that load. Its store into an escaped global escapes them
(`global-content-escaped`), `&g_ic` among them.

- `--scalar-objects`: a store into a claimed range now keeps a scalar in that word. With an escaped object,
  nothing escapes through it, and smears into a wholly claimed object are scalar. By the census no pointer is
  stored there, so a pointer can only come through an aliased base, and those are counted.
- `--scalar-rodata-strings`: every mergeable string section (`SHF_MERGE|SHF_STRINGS`) with no relocation
  section is a claimed object with no listed writers. It holds characters only. The same in-run check applies:
  an exact-offset write through a string-only base voids that section.
  - On C3, 10 of 445 sections are void. Each void comes from an OS-adapter call (task names, NVS keys); the
    adapter model records a possible write through every pointer argument of a slot outside `OSI_NOWRITE`.
  - Output: one `SCALAROBJ @rodata-str` line.

**Results** (pass 1, seeded and stable; as step 7 plus `--scalar-rodata-strings`):

| | step 7 | + aliased-store rule + `--scalar-rodata-strings` |
|---|---|---|
| vap+312 / +324 | 502 / 500 | 410 / 408 |
| node+0 | 497 | 412 |
| g_ic+16 | 422 | 127 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | the same |
| `G-ESC g_ic` | `ieee80211_encap_esfbuf+0x2de` | `esp_wifi_get_appie_internal+0x16` return-to-external |
| vap / node | `ieee80211_encap_esfbuf+0x2de` | `scan_profile_check+0x1f8` indirect-unresolved / field-of-escaped |

**The next roots:**

- `g_ic`: `esp_wifi_get_appie_internal` returns a pointer into `g_ic` (its app-IE storage) to ESP-IDF. That
  return is real. The candidate is a per-entry return extent: what the ESP-IDF callers do with the returned
  struct, a source census as for `--cb-tables`.
- vap/node: an indirect call at `scan_profile_check+0x1f8` that `--fnptr` does not resolve.

## Step 9: s_wifi_nvs census re-run; next roots (app-IE return, wpa_funcs slot 60)

**s_wifi_nvs re-checked with the order-independent globflow** (claude/pp-refresh 397ec7fd, merged).

- The STORE, INDEXED and BULK rows are unchanged (117 / 4 / 48), so no new store writes into the object.
- The escape groups rose from 14 to 24 (90 sites). The new ones are frame-slot escapes (`ESC_STK`): a frame slot
  holds an `s_wifi_nvs`-derived address, and the frame is handed to a callee.
- [census-s_wifi_nvs.txt](census-s_wifi_nvs.txt) is re-run. It withholds 30 rows, plus 5 group headers, in
  three held functions.

The new rows:

| Function | Frame slot | Holds | Callees | Argument |
|---|---|---|---|---|
| `scan_prefer_chan` | 12 | `s_wifi_nvs+164+...` | memset/memcpy | Their ranges are sp+24..56, sp+64..93 and sp+60..92 (ext table: they touch only those). Slot 12 is outside all of them, and the memcpy at 0x1c6 only reads `s_wifi_nvs`. |
| `wifi_log` | 64, 68, 76 | va_list slots | log output | Console text (ruling 2026-12-21, no `%n`). |
| held function | 32 | `s_wifi_nvs+1052` | 6 calls | Not argued here (held). |

(Step 10: these rows were since verified privately, and the full range is restored.) The held function's rows
were why the declaration shrank: `scalar_objects.json` now covers [0, 1052) and
[1140, 1484). It excludes [1052, 1140), the 88-byte block `owe_trans_data_del` clears. With the shrink, the
`+0x24a` copy's OWE path (from `s_wifi_nvs+1056`) is no longer covered, and `+0x24a` is the first escape of
`g_ic`, vap and node again. Everything below that is measured with the full [0, 1484) range is diagnostic until
the held rows are settled.

**g_ic: `esp_wifi_get_appie_internal` (`--ret-uses FILE`, ret-uses/1).**

- The function returns the word `g_ic+40+4*type` (a `struct wifi_appie *`) to ESP-IDF.
- Its only callers in v6.1.1 are `esp_wps.c:1305` and `:1309`. Both are `== NULL` tests. Its declaration is
  only in `esp_supplicant/src/esp_wifi_driver.h` (not public), and no other prebuilt C3 archive references it.
- `ret_uses.json` lists it as `null-test`: its return does not escape to outside callers while its address has
  not escaped. `FNADDR` tracks escaped function addresses, entry points included.
- Diagnostic run (full range): `g_ic`'s first escape moves from `esp_wifi_get_appie_internal+0x16` to
  `cnx_sta_leave+0x156` (indirect-unresolved).

**vap/node: `scan_profile_check+0x1f8`.**

- The call is `jalr` through `*(*(g_ic+436)+60)`: `wpa_funcs` field 15, `wpa_parse_wpa_ie`. Its only assignment
  is `esp_wpa_main.c:556`, to `wpa_parse_wpa_ie_wrapper`, unconditionally.
- `cb_tables.json` gains slot 60 and its ext entry. The entry, from the interface only: 3 arguments; `wpa_ie`
  retained (conservatively, since `data->pmkid` may point into it); `data` written [0, 36) with possible
  pointers.
- The site still resolved to `TOP`: the holder load also reads `g_ic`'s smear (unknown-offset stores into
  `g_ic`).
- New cb-tables flag `smear_census`: a table whose census covers the holder object's unknown-offset writes
  reads the holder without the smear. An escaped holder object still adds X | ESC.
- `wpa_funcs` gets the flag only once a globflow census for `g_ic:436-439` shows no INDEXED or BULK row reaching
  the holder. That census (order-independent globflow over libnet80211, libpp and libespnow) had not finished
  at handover, so the committed `cb_tables.json` does not set the flag.

**Results** (pass 1, seeded). The evidence configuration is the one above: the shrunk `s_wifi_nvs` claim, and
`--ret-uses`. The diagnostic columns add the full [0, 1484) claim and, in the last column, `smear_census` on
`wpa_funcs`.

| | evidence | diagnostic: full range | diagnostic: full range + smear_census |
|---|---|---|---|
| vap+312 / +324 | 567 / 565 | 410 / 408 | 404 / 402 |
| node+0 | 562 | 412 | 406 |
| g_ic+16 | 435 | 127 | 127 |
| eb+4 / +64 / +76 | 24 / 23 / 20 | the same | the same |
| `G-ESC g_ic` | `ieee80211_assoc_req_construct+0x24a` | `cnx_sta_leave+0x156` indirect-unresolved | `cnx_sta_leave+0x156` |
| vap / node | `ieee80211_assoc_req_construct+0x24a` | `scan_profile_check+0x1f8` | held (private); see coordinator |

**The next roots:**

- the held `[1052, 1140)` rows (they gate `+0x24a` on the evidence configuration);
- the `g_ic:436-439` census, to settle `smear_census`;
- `cnx_sta_leave+0x156`, an indirect call.


## Step 10: the WAPI callback table (`cnx_sta_leave+0x156`)

**The site.** `cnx_sta_leave+0x156` is `jalr` through `*(*(g_ic+628)+16)`, guarded by NULL tests of both the
holder and the slot.

- `g_ic+628` holds the WAPI callback table. `ieee80211_register_wapi_cb` stores its argument there;
  `ieee80211_unregister_wapi_cb` stores 0.
- An objdump scan of the C3 archives finds no other flash store to `g_ic+628..631`. `romflow.py` finds no ROM
  store to them (rev0, rev3, rev101).
- The register function's only caller is `wapi_sm_init` in libwapi.a. That is reached only through
  `esp_wifi_internal_wapi_init`, which ESP-IDF v6.1.1 calls only under `#if CONFIG_ESP_WIFI_WAPI_PSK`
  (`esp_wpa_main.c:584-586`, default n).
- Ruling 2026-12-21 (claims audit): libwapi is archive-level disabled-by-esp-idf.
- So in the default configuration the holder stays NULL, and the call is never made.

**Model.** New cb-tables/1 fields:

- `null_in_default_config` (a table with no slots) and `disabled_writers` (the writers reachable only under the
  non-default option);
- the holder then loads NULL only, and the disabled writers do not void it;
- `cb_tables.json` adds `wapi_funcs`.

Control: the existing CASE 1 binary with `cb_ctl_nd.json`, plus a mutant that gives the table a pseudo-object.

**The held `[1052, 1140)` rows are settled.** 6 frame-slot rows in one held function were verified by a private
review (coordinator, 2026-12-22): no callee can reach the slot or retain the address. `scalar_objects.json` is
back to the full `[0, 1484)`, and the step-9 shrink is undone.

**Results** (pass 1, seeded and stable; evidence configuration: full claim, `--ret-uses`, both tables, no
`smear_census`):

- The `+0x24a` root is gone.
- vap+312 410, vap+324 408, node+0 412, g_ic+16 127, eb+4/+64/+76 24/23/20.
- `g_ic` first escapes at `cnx_sta_leave+0x156`, and vap/node at `scan_profile_check+0x1f8`. Both
  `wapi_funcs` and `wpa_funcs` apply. Both sites still resolve to `TOP`, because the holder loads also read
  `g_ic`'s smear (unknown-offset stores into `g_ic`).
- Diagnostic, not evidence: adding `smear_census` to both tables moves `g_ic` to `coex_core_lock+0x3e`
  (spill-to-escaped-stack), and vap/node to a site in a held function (held, private; see coordinator).
  - vap+312 404, node+0 406, g_ic+16 67.
  - In that run `wpa_funcs` is void, from an exact store at `coex_rom_osi_funcs_init+0xaa` through a base that
    the points-to result also lets be `g_ic`.

**Open:**

- The `g_ic:436-439` census (order-independent globflow, libnet80211, libpp and libespnow) was still running at
  handover, on the largest build host. It has run for over an hour.
- The a1222-n80 lane reports open INDEXED rows and a held BULK row reaching `+436`, so `smear_census` does not
  qualify yet for `wpa_funcs`, and very likely not for `wapi_funcs` (its holder load also reads `g_ic`'s smear).
- Both tables therefore stay without `smear_census` in the committed file.

## Step 11: g_ic's indexed-store smear, and range-limited copies

**What feeds `g_ic`'s smear in ptsto.** Both callback holders read it. `PTSTO_DEBUG=smear:.bss.g_ic` prints each
site that adds to it, and `PTSTO_DEBUG=gunk:.bss.g_ic` prints each site where a `g_ic` address loses its
offset. Both are diagnostics, not evidence.

In the evidence configuration, the smear sites are not the census INDEXED rows. The writers that use bounded
`--index` element sets (the `+320` key table from `cnx_node_alloc`/`cnx_node_remove`/`esp_wifi_set_ap_key_internal`,
and `ieee80211_set_tim`) already write element by element, not into the smear. Into the holder word they store
only NULL, or bytes that `--subword-store-scalar` makes scalar. The smear comes from four kinds of site:

1. **Block copies into `g_ic` at a known offset or element set.**
   - `wifi_connect_process+0x2ba` (`g_ic+720+6*i`, 6 bytes);
   - `wifi_sta_change_mac_internal+0x86` (`g_ic+526`, 6 bytes);
   - `scan_profile_check+0x644` (`g_ic+492`, 5 or 13 bytes).

   The copy model smeared every block copy into a global over the whole object.
2. **Queue-head addresses used as element pointers.** `g_ic+420` (the pending-eb STAILQ head, whose `stqh_last`
   points back at it when the queue is empty) and `g_ic+304` reach registers that also hold eb or element
   pointers. That happens in libmesh (`esp_mesh_push_to_tx_queue`, `esp_mesh_txupQ_pending`, `mesh_tx_task_main`,
   `mesh_xon_task_main`), libespnow (`mt_*_peer`) and the pp ROM bodies (`ppAMPDU2Normal`, `ppSubFromAMPDU`). Field
   stores through them land at unknown or wrong offsets of `g_ic`.

   This is the census's "stores through `g_ic+420` at offset 16" (`ieee80211_encap_esfbuf`,
   `ieee80211_output_raw_process`, `ieee80211_set_tx_desc`). The pointer is `STAILQ_LAST`/container_of of an
   empty-queue tail. It is ruled out only by the emptiness test on the path, which the path-insensitive
   analyses do not see.
3. **Coexistence ROM bodies** (`coex_rom_osi_funcs_init`, `coex_hw_timer_*`, `coex_wifi_channel_get`). Their
   bases carry `g_ic` through the same polluted cells.
4. **ROM eb helpers** (`ieee80211_align_eb`, `ieee80211_recycle_cache_eb`, `ppEnqueueRxq`).

**`--range-copies`** (opt-in). A block copy into a global at a known offset or element set, whose length is a
constant or (under `--index`) a bounded range, writes only the words that overlap each `[o, o + n)`. It no longer
smears the object.

- Control: `c_rcopy.S`.
  - A constant-length copy no longer reaches a far word.
  - A byte length bounded under `--index` likewise.
  - Without `--index` the length is unbounded and the copy still reaches it.
  - A copy onto the word itself still reaches it.
  - A mutant that drops the writes is caught.
- On C3 this removes kind 1. The `wpa_funcs` slot-60 site at `scan_profile_check+0x1f8` then resolves.
- vap and node now first escape at a site in a held function (held, private; see coordinator), and `g_ic` still at
  `cnx_sta_leave+0x156`: the `wapi_funcs` holder load still reads the kind 2–4 smear.

**The census rows the coordinator listed** (`CENSUS-a1222-gic436.md` rows 7–13 and this lane's
`census-gic436.txt`). For each row, the bound and what it rests on:

| Rows | Index source | Bound from the code | What still blocks a closed census |
|---|---|---|---|
| 7–9: `cnx_node_alloc +0xee`, `cnx_node_remove +0x98`, `hostap_recv_mgmt +0xafc` | node byte +308 | The only exact-offset writer of node+308 in ptsto's view is `cnx_node_alloc+0xb8`, plus two MAC memcpys into node+4 (6 bytes, ending before +308). At +0xb8 the value is `zext(s0+7)`, where `s0` is the free slot found by the loop at +0x32, which runs 1..nvs[+1014]. If nvs[+1014] ≤ 15 (lemma N below), the slot is 8..22 (+352..+408). | node is in ESC: 401 unknown-offset writes to node come from escaped-node aliasing. It needs node not to escape; its first escape is now at the held-function site (vap's field). Plus lemma N. |
| 10–11: `ieee80211_set_tim +0x4a/+0x66` | node halfword +38 (AID) | The byte written is `g_ic + 431 + ((AID >> 3) & 2047)`. The globflow census gives the AID writers: `cnx_node_join+0x2fa` stores `0xc000 \| i`, with `i` from the same 1..nvs[+1014] slot loop (+0x96), and `cnx_node_leave+0x1f4` stores 0. So the byte offset is 431 + (i >> 3). Under lemma N that is at most +432. Reaching +436 needs i ≥ 40. ptsto sees both writers only as unknown-offset node writes, because node escapes. | The node lemma (as rows 7–9), so that no other offset-38 store reaches node. Plus lemma N. |
| 12–13: `ieee80211_ccmp_decrypt +0x194/+0x196` | key pointer from a +320 cell | Cell contents: ptsto's element-set writes into the +320 table store key or node heap objects, or NULL. | The cell-content lemma needs the same element-set bound (rows 7–9) and no other writer into the table. |
| census STOREs: `16(a4)` with `a4 = g_ic+420` | STAILQ empty-queue head | Real stores go through eb pointers. | Path sensitivity at the emptiness test, or a per-site proof (kind 2). |
| held BULK row | (held) | | Counted open row; held (private). |

**Lemma N: s_wifi_nvs+1014 (max connections) ≤ 15.**

- The exact writers in `census-s_wifi_nvs.txt` are `wifi_softap_set_config +0x6ba` and `+0xabe`. On the
  +0x6b2 branch they store min(`config.ap.max_connection`, `wifi_softap_max_support_num()`).
- `wifi_softap_max_support_num` returns 0 when its word is > 16, else min(17 − word, 15). So it returns 0..15
  for every input.
- `wifi_nvs_cfg_init` memsets the object to 0.
- `wifi_nvs_load` (+0x1a2) writes +1012, not +1014.

Not yet closed: 5 BULK rows with unknown destinations and 3 INDEXED rows with unknown ranges, all in the
station set/connect path. Each needs a destination bound like row 4 of CENSUS-a1222-gic436.md. The census's
held rows are bounded only by private review; see coordinator. The public ESP-IDF limit is
`ESP_WIFI_MAX_CONN_NUM` = 15.

So `smear_census` stays off for both tables. The census rows reduce to three lemmas: node not escaping, lemma N, and the
empty-queue head never used as an element. In ptsto, the smear's kinds 2–4 are the same queue-head pollution.

**Results** (pass 1, seeded; evidence configuration plus `--range-copies`):

- vap+312 404, vap+324 402, node+0 406, g_ic+16 127, eb+4/+64/+76 24/23/20.
- First escapes: vap/node held (private), `g_ic` `cnx_sta_leave+0x156`.
- Without `--range-copies`: 410 / 408 / 412 / 127, with vap/node at `scan_profile_check+0x1f8`.

## Step 12: the wps_funcs table; lemma N's open rows

### The node/vap first escape (a site in a held function)

The step 11 first escape of vap and node is an indirect call through `*(*(g_ic+444) + 0)`, guarded by NULL tests of
the holder and the slot. It passes a frame address in a0, so with the callee unresolved the frame escaped (`stack-escape`). Details are in the coordinator's private
notes; the model change below needs no judgement about the held function itself, only about the ESP-IDF callee.

- `g_ic+444` holds the WPS callback table. `wifi_set_wps_cb_process` (the ioctl handler that
  `esp_wifi_set_wps_cb_internal` queues) frees the old table and stores its argument there. ESP-IDF calls
  `esp_wifi_set_wps_cb_internal` only from `esp_wps.c`: with `wps_cb` (os_zalloc'd at :1316, all four fields
  assigned at :1320-1323) at :1330, and with NULL at :749 and :1401.
- Writers of `g_ic+444..447`:
  - flash: globflow.py target `g_ic:444-447` over libnet80211, libpp and libespnow: 13 STORE rows, of which one
    is the writer (`wifi_set_wps_cb_process+0x30`). The other 12 are byte or word stores at offset 24 through
    bases that globflow takes to be `g_ic+420` (`ieee80211_encap_esfbuf`, `ieee80211_alloc_action_vendor_spec`,
    `ieee80211_add_action_vendor_spec_esp`, `ieee80211_output_raw_process`, `ieee80211_set_tx_desc`,
    `ieee80211_hostap_send_beacon_process`): the same eb-field abstraction as the `+436` census (review 71).
    The census also has 1336 INDEXED and 145 BULK rows, so, as for `wpa_funcs`, the table has no `smear_census`:
    the holder load still reads `g_ic`'s smear;
  - ROM: `romflow.py` on the rev0, rev3 and rev101 listings finds no store to `g_ic+444..447` (and no store
    through `g_ic` at an unknown offset);
  - the in-run writer check (`CBTABLE wps_funcs`).
- Slot 0 is `static bool wps_parse_scan_result(struct wps_scan_ie *scan)` (`esp_wps.c:240`). It reads `scan` and
  the IEs its fields point to, copies their contents (`:289`, `:309`, `:316`), never stores `scan` or a pointer
  loaded from it, and never writes through it. Its libnet80211 callees are already entry roots. The ext entry
  declares a0 as a pointer that is read only (no `retain`, no `write`).
- Slots 4 (NULL), 8 (`wps_sm_rx_eapol`, pointers retained, conservative) and 12 (`wps_start_pending`, no
  arguments) are declared too.

Control (`c_cb.S` CASE=7): a frame holding `&g_obj` passed to a slot function that only reads its argument keeps
`g_obj` from escaping (`cb_ctl_nr.json`); with a retaining slot (`cb_ctl.json`) it escapes through the frame
(`stack-escape`). Mutant `ext-retain-no-frame` (a retained frame argument no longer escapes the frame) is caught.

**Result** (pass 1, seeded; evidence options plus `--range-copies`):

- `CBTABLE wps_funcs ... applied` (the writer check passes).
- The first escape of vap and node is unchanged: the holder load also reads `g_ic`'s smear (no `smear_census`),
  and the smear brings in values that are not the table. This is the same block as `cnx_sta_leave+0x156`.
- Diagnostic only (not evidence): with `smear_census` forced on `wpa_funcs` and `wps_funcs`, the site resolves,
  and the first escape moves to a later site in the same held function, which reaches the adapter's
  `_event_post` with a frame address through an in-model wrapper.

**`--osi-event-copy`** (opt-in). For the adapter slot `_event_post` (ESP-IDF `esp_event_post_wrapper`, which
calls `esp_event_post(base, id, const void *data, size_t size, ticks)`; the data are copied), only the frame
words that overlap `[data, data + size)` have their contents escape, when `size` is a constant or bounded under
`--index`. The frame itself no longer escapes. The base, id, size and ticks arguments escape as before, and
nothing is written through `data`.

- Control: `c_evt.S`.
  - Posting a frame scalar keeps `&g_obj`, held in another frame word, from escaping; the base case without the
    option escapes the frame.
  - Posting the word that holds `&g_obj` makes it escape (`osi-event-copy`).
  - An unbounded size escapes the frame.
  - An 8-byte post of words without pointers keeps `&g_obj`.
  - Mutant `evt-no-range` is caught.
- It covers direct adapter calls only. The later held-function site reaches `_event_post` through an in-model
  wrapper, whose stack summary marks its data parameter as retained (stackuse.py treats every
  `OSI_RETAIN` slot so). Handling that needs a summary attribute for "contents escape over a size-bounded range"
  (next step). With the option on, the pass-1 counts are unchanged (vap+312 404, node+0 406, `g_ic+16` 127).

### Lemma N's open rows (s_wifi_nvs+1014 ≤ 15)

**The 8 rows.** They all write one 5-entry array of 140-byte records at `s_wifi_nvs + 160 + 140*k`:

- `wifi_station_set_config_local_2` (+0x476, +0x496, +0x49a, +0x4ae, +0x4ba, +0x4da, +0x560): `k` is its
  second argument. Its only two calls are in `wifi_set_config_process`, and the function's address is not taken:
  - +0x4f0 passes `s8` (via +0x4ec) or `s5` (via +0x522). `s8 = zext.b(s9)` at +0x3f4, inside the loop
    +0x3f0..+0x502 that runs `s9` from 0 while `s9 != 5`, and +0x4a0 is reached only after +0x3f4. `s5` is 0 at
    the loop at +0x518 (set at +0x1c, tested zero at +0x22, unchanged on the paths to +0x506), which runs it
    while `s5 != 5`. So `k` ∈ 0..4.
  - +0x54e passes the byte `overwrite_save_ap_id` (a one-byte local static of this function; its three
    relocations are all here). It is reset to 0 when it equals 5 (+0x540, +0x544) and incremented after the
    call (+0x556..+0x55c), and starts at 0 (`.bss`). So `k` ∈ 0..4.
- `wifi_connect_process+0x29e` (memcpy, 36 bytes): `k = s0`, which both loops that reach +0x138 run from 0
  while `s0 != 5`.

So the records end below +860, and none of the 8 rows reaches +1014.

**Other rows the census leaves wide.**

- `wifi_station_save_ap_channel+0x4e` (`sb` at `299 + 140*k`): `299 + 140k = 1014` has no integer solution.
- `ieee80211_nvs_set_default_ssid+0x50`, `wifi_set_default_ssid+0x44` (sprintf at +876, length 0..255 in the
  census): the format is `ESP_%02X%02X%02X` with three byte arguments, so 11 bytes (+876..+886).
- `wifi_softap_set_config+0x628` (memcpy at +876, length unknown in the census): both paths to it set the
  length to 32.
- Held functions: classed privately (counts only here): of 24 rows, 20 have constant ranges that miss +1014,
  2 are forward copies that start past +1014, and 2 are memsets that write 0 at +1014 or miss it for every
  index. None stores a value above 15 at +1014.

**The NVS load.** `wifi_nvs_cfg_init` registers item 29 at `s_wifi_nvs+1014`: u8, size 1, min 1, max 15,
default 10. `wifi_nvs_load` reads a u8 item with a nonzero minimum, stores it, then checks `min ≤ v ≤ max` and
stores the default if it fails (+0xda..+0x118, +0x23a). No other item covers +1014 (item 25 is +979..+1010;
item 30 starts at +1016). `wifi_nvs_set` stores through the item pointer; of its 80 calls (all direct; its
address is not taken), only `wifi_softap_set_config+0x6e2` passes item 29, with the byte it just loaded from
+1014.

**What remains** (indirect calls that receive an `s_wifi_nvs` address below +1014; census escape groups):

| Site | Target | Address | Status |
|---|---|---|---|
| `wifi_disable_pmf_config_process+0x126` | `net80211_funcs` slot 204 (the ROM interface table) | +0 in a0 | open: the only flash store to slot 204 found is NULL; needs a census of the slot |
| `ieee80211_beacon_construct+0x248` | slot 68 of a table the caller passes in a3 | +876 in a2 | open: needs the caller's table |
| `current_task_is_wifi_task+0x10` | OS adapter slot 164 | +0 left in a0 | open: needs the slot's arity (osi_arity) |
| 14 sites, a4 | OS adapter calls | +0 in a4 | step 8: no callee reads a4 |
| `scan_profile_check+0x58c` | `wpa_funcs` slot 56, `wpa_config_parse_string(const char *, size_t *)` | +47 in a0 | read only (`const`); writes only `*len` in the frame |
| `ieee80211_sta_new_state+0xea0` | `wapi_funcs` slot 24 | +47 | the holder is NULL in the default configuration (step 10) |
| `ieee80211_update_phy_country+0x26`, `wifi_nvs_init+0x40` | OS adapter slots 216, 292 | +1028, +1040 | addresses past +1014 |
| frame-slot and console groups | `scan_prefer_chan`, `wifi_log`, the item table | | as step 9 |

## Step 13: event posts through a wrapper (stack summaries)

`--osi-event-copy` now also reaches the stack summaries (stackuse.py). At the adapter's `_event_post`, the data
argument is no longer retained. It is read over `[data, data + size)`, and a caller's stack frame already escapes
the contents of exactly the words a callee reads (step 1).

- A constant size gives an ordinary read range.
- A size that is one of the function's own parameters, unshifted (the `wifi_event_post(id, data, size)` wrapper
  shape), gives a new summary entry `vreads` = {(offset, j)}: a read whose length is the caller's argument j.
  `apply_callee` passes it up through further wrappers. At a call with a frame argument, ptsto takes the length
  from its own value of argument j (a constant, or a range under `--index`). An unbounded length falls back to
  the frame escaping.
- Anything else (an unknown offset, or a size neither constant nor a parameter) makes the read range unknown,
  so the frame escapes as before.

Control (`c_evt.S` CASE=5..7, through the wrapper `wpost`):

- Posting a frame scalar keeps `&g_obj` from escaping; without the option the frame escapes.
- Posting the word that holds `&g_obj` makes it escape (`stack-read:wpost`).
- An unbounded size from the caller escapes the frame.
- Mutant `evt-vreads-dropped` (variable-length reads ignored at the call site) is caught.

**Result** (pass 1, seeded; evidence options plus `--range-copies --osi-event-copy`):

- vap+312 403, vap+324 401, node+0 405 (each one fewer); `g_ic+16` 127; eb +4/+64/+76 24/23/20.
- First escapes unchanged: vap/node at the held site (the `g_ic` smear, step 12), `g_ic` at
  `cnx_sta_leave+0x156`.
- Diagnostic only (not evidence; `smear_census` forced on `wpa_funcs` and `wps_funcs`): no first escape is left
  in the held function. vap and node first escape at `esp_wifi_sta_get_ie+0x70` (`return-to-external`), and the
  counts fall to 307 / 305 / 309.

So once `g_ic`'s smear is bounded, the held function no longer blocks vap and node.

## Step 14: the g_ic smear: byte copies at known offsets, the coexistence adapter

**`--bytecopy-offsets`** (opt-in). The byte-copy guard (step 7) treats a sub-word store of a loaded byte as a
block copy, and it smeared the whole destination object even when the store's offset was known. A byte stored at
offset A can only become part of a word that overlaps it. A pointer reassembled from bytes ends up in one of the
keys A-3..A+width-1, so the option writes the copied content there instead (`setGM`/`setFM`, so the holder
checks of `--cb-tables` and `--scalar-objects` see it). Unknown offsets and sub-object layouts still smear.

- Control (`c_bcopy.S` CASE=5, 6; CASE=2 kept):
  - a node byte stored at `g_d+4` no longer makes the reload of `g_d` word 0 a node writer;
  - stored at `g_d+1`, which overlaps word 0, it still does;
  - the counted copy loop (CASE=2) still does;
  - mutant `bcoff-no-write` is caught.
- On C3 this removes `sta_rx_csa+0x14a` from the smear sites. That site is a frame byte (an IE field) stored at
  `g_ic+488`; the IE pointer's abstraction includes escaped objects, so the guard carried node/vap.
- It also turned two aliased stores in `coex_rom_osi_funcs_init` into exact-offset stores into the `wpa_funcs`
  and `wps_funcs` holders. The writer check reported them, and the tables were voided (`CBTABLE ... void`)
  until the next fix.

**`--coa-arity FILE`** (opt-in; `osi_arity.py IDF_PATH --coex`). The coexistence adapter table `g_coa_funcs_p`
(ESP-IDF `coex_adapter_funcs_t`, `components/esp_coex/include/private/esp_coexist_adapter.h`, C3 conditionals
evaluated; cross-check: offset 36 `_malloc_internal`, 40 `_free`) is treated like `g_osi_funcs_p`. A call
through one of its slots is an adapter call by slot name, so `--auto-alloc`, `--osi-timer-extent` and the
retain sets apply. Its slots keep their own key space (offset + 0x10000).

- `coex_rom_osi_funcs_init` allocates `coexist_funcs` through slot 36 (`_malloc_internal`). Before, that was an
  unresolved indirect call whose result included every escaped address, including `g_ic+420`. Its field stores
  (+16 from +420 is +436, the census pattern) then reached the callback holders. Now the result is a fresh
  object.
- Control (`c_coa.S`):
  - an allocation through slot 36 is a fresh object, so `&g_obj` stored into it does not escape (without the
    option it escapes, `store-through-untracked`);
  - `&g_obj` given to slot 60 (`_timer_setfn`) still escapes (`osi-slot:_timer_setfn`);
  - mutant `coa-off-by-base` (coex slots looked up in the Wi-Fi table) is caught.

**Result** (pass 1, seeded; evidence options plus `--range-copies --osi-event-copy --bytecopy-offsets
--coa-arity coa_arity.json`):

| | vap+312 | vap+324 | node+0 | `g_ic+16` | `g_ic+436` | eb +4/+64/+76 |
|---|---|---|---|---|---|---|
| step 13 | 403 | 401 | 405 | 127 | 132 | 24/23/20 |
| `--bytecopy-offsets` | 310 | 308 | 308 | 113 | 119 | 24/23/20 |
| `--bytecopy-offsets --coa-arity` | 299 | 297 | 297 | 105 | 110 | 24/23/20 |

- All three tables apply.
- First escapes are unchanged (vap/node at the held site, `g_ic` at `cnx_sta_leave+0x156`): `g_ic`'s smear
  still holds pointers.
- The smear sites left (`PTSTO_DEBUG=smear:.bss.g_ic`) are:
  - `scan_profile_check+0x644`: a memcpy whose source is the result of `wpa_funcs` slot 56
    (`wpa_config_parse_string`, not declared) and whose length is a frame word that call writes;
  - libmesh: `mesh_get_subnet_nodes_list+0xe4`, `mesh_tx_task_main+0x608`, `mesh_xon_task_main+0x56a/+0x69a`;
  - libespnow: `mt_add_peer`, `mt_mod_peer`, `mt_del_peer`, `mt_set_peer_rate_config`;
  - pp/net80211 ROM eb bodies: `ppAMPDU2Normal`, `ppSubFromAMPDU`, `ppResortTxAMPDU`, `ppEnqueueRxq`,
    `ieee80211_recycle_cache_eb`, `ieee80211_align_eb`.

## Step 15: a reviewed copy-length bound (scan_profile_check+0x644)

The first site in pass order that put pointers into `g_ic`'s smear was `scan_profile_check+0x644`: a memcpy into
`g_ic+492` whose length is reloaded from a frame word. ptsto is path-insensitive on frame memory, so the
length was unbounded and the copy smeared `g_ic` with whatever the source (the unresolved `wpa_funcs` slot 56
result) could hold. That fed the `cnx_sta_leave+0x156` escape, which fed the rest.

**`--copy-bounds FILE`** (opt-in, with `--range-copies`; C3 file [copy_bounds.json](copy_bounds.json)). It holds
a reviewed bound on the length at one call site, each with its argument as provenance. `--range-copies` then
writes only the overlapping words. Each run reports `COPYBOUND SITE MAX used|unused`, so a stale address shows
up.

- The C3 entry: at `scan_profile_check+0x644` the length is at most 13. The only path to the reload at +0x60e
  passes `beq ((*(sp+56)) & ~8), 5` at +0x5d6 (else the function returns), so the word is 5 or 13. Nothing
  between +0x5ca and +0x60e writes the frame: the one call, `scan_reset_cipher_and_akm`, takes no arguments and
  writes only `g_ic`. The full argument is in the file.
- Control (`c_rcopy.S` CASE=4, an unbounded caller length):
  - without a bound the copy smears and the far word's reload is a writer;
  - with `cb_len_ctl.json` (naming the call) it is not;
  - with `cb_len_ctl_wrong.json` (naming the auipc) the bound is reported unused and the writer stays;
  - mutant `cbound-max-ignored` is caught.

**Result** (pass 1, seeded; evidence options plus `--range-copies --osi-event-copy --bytecopy-offsets
--coa-arity coa_arity.json --copy-bounds copy_bounds.json`):

| | vap+312 | vap+324 | node+0 | `g_ic+16` | `g_ic+436` | eb +4/+64/+76 |
|---|---|---|---|---|---|---|
| step 14 | 299 | 297 | 297 | 105 | 110 | 24/23/20 |
| step 15 | 258 | 256 | 256 | 18 | 22 | 24/23/20 |

- All three tables apply, and `COPYBOUND scan_profile_check+0x644 13 used`.
- **vap and node no longer first escape in the held function.** They now first escape at
  `esp_wifi_sta_get_ie+0x70` (`return-to-external`): it returns a pointer into the node (`node+830`, or IE
  buffers loaded from `node+824/952/956`) to ESP-IDF's `rsn_supp/wpa.c`. Modelling those callers is left to
  the coordinator.
- **`g_ic` no longer first escapes at `cnx_sta_leave+0x156`.** It now first escapes at
  `coex_schm_change_phase+0x126` (libcoexist): a coex-scheme phase callback loaded from `*(s0+52)` is called with
  `a0 = 0`, and as an unresolved call it escapes all eight argument registers, of which stale ones hold `g_ic`.
  Next: the callback's registration (the arity of the coex scheme callbacks) or per-site argument liveness.

## Fix: osi_arity.py and callback registrations (shared tool)

`osi_arity.py`'s slot pattern was greedy. For a prototype with a callback parameter it took the callback's
parentheses as the slot: `int (* _coex_schm_register_cb)(int, int (* cb)(int))` came out as slot `cb` with one
argument. In the C3 table this hit two slots:

- 456: `_coex_schm_register_cb`, 2 arguments (was `cb`, 1);
- 460: `_coex_register_start_cb`, 1 argument (was `cb`).

Neither registration slot was in `OSI_RETAIN`, so a callback registered through the adapter never escaped. The
fix:

- `osi_arity.py` takes the first `(* name)` and counts the top-level commas of the balanced parameter list
  after it. Every other slot of the C3 table is unchanged.
- `_coex_schm_register_cb` and `_coex_register_start_cb` are in `OSI_RETAIN`.

Control (`controls-osiarity.sh`, `c_osireg.S`):

- a generated header with three callback-parameter slots parses to the right names and counts (the old parser
  gives `cb`, `cb`, `f`);
- `&g_obj` passed as the registered callback escapes (`osi-slot:_coex_schm_register_cb`), and with the old
  table entry it did not.

The impact check is in the handover report (see coordinator).

## Step 16: coex scheme callbacks (g_ic's first escape)

After step 15, `g_ic` first escaped at `coex_schm_change_phase+0x126`: an unresolved call through the Wi-Fi
scheme callback `coex_schm_env+52`, made with `a0 = 0` while stale argument registers held `g_ic`. Next to it,
+0x12c calls the BT scheme callback `coex_schm_env+20`.

**`--ind-arity FILE`** (opt-in; ind-arity/1; C3 file [ind_arity.json](ind_arity.json)). It holds a reviewed
callee type at one indirect call site: only the first n argument registers are passed. The others are
caller-saved, so the call clobbers them and the callee does not read them; ptsto sets them to X just before the
call, and stackuse.py drops them at that site. Each run reports `INDARITY SITE N used|unused`.

- The C3 entry is `coex_schm_change_phase+0x126`, with one argument. ESP-IDF registers this callback as
  `int (*cb)(int)` (`components/esp_wifi/esp32c3/esp_adapter.c:528`). The only flash store to
  `coex_schm_env+52` is `coex_schm_register_callback+0x24`, and the ROM bodies that load `coex_schm_env_ptr`
  store only to +12.
- Control (`c_ind.S`):
  - a stale `&g_obj` in a1 at a declared one-argument call does not escape; without the declaration, or with
    the declaration at another address, it does;
  - `&g_obj` in a0 escapes either way;
  - the stack-summary path: a caller's frame address left in a1 does not escape the frame;
  - mutants `iar-no-mask` (ptsto) and `iar-su-no-mask` (stackuse) are caught.

**Both scheme callbacks are NULL in the default configuration** (`cb_tables.json`: `coex_schm_wifi_cb`
`coex_schm_env:52`, `coex_schm_bt_cb` `coex_schm_env:20`; `null_in_default_config`, `disabled_writers`
`coex_schm_register_callback`):

- No code in the pinned archives calls `coex_schm_register_callback`. ESP-IDF calls it only from the Wi-Fi
  adapter wrapper and from bt.c, both under `#if CONFIG_SW_COEXIST_ENABLE`; otherwise they return 0.
- `ESP_COEX_SW_COEXIST_ENABLE` needs Wi-Fi together with BT or 802.15.4. `BT_ENABLED` defaults to n and the
  C3 has no 802.15.4. `ESP_COEX_EXTERNAL_COEXIST_ENABLE` defaults to n.
- This is the basis of the existing libnet80211 dispositions of `esp_wifi_internal_on_coex_*`
  (`disabled-by-esp-idf`).
- The `--ind-arity` entry still holds in configurations where the callbacks are registered.

**Result** (pass 1, seeded; evidence options plus `--range-copies --osi-event-copy --bytecopy-offsets
--coa-arity coa_arity.json --copy-bounds copy_bounds.json --ind-arity ind_arity.json`, with the fixed
`osi.json`):

- All five tables apply; `COPYBOUND ... used`; `INDARITY ... used`.
- vap+312 257, vap+324 255, node+0 255, `g_ic+16` 18, `g_ic+436` 22, eb +4/+64/+76 24/23/20.
- **`g_ic` does not escape in pass 1.** Pass 1 is a lower bound. In pass 2 of a converged run (same options, still
  running at the commit), `g_ic` first escapes at `rcUpdateTxDoneAmpdu2+0x104` (libpp): an unresolved call
  through a function pointer at +116 of the rate-control state, made with `a0 = 16` while stale argument
  registers hold `g_ic`. That is the next site.
- vap and node first escape at `esp_wifi_sta_get_ie+0x70` (unchanged; left to the coordinator, step 15).

## Step 17: converged runs; rate-control calls and wpa_ap_init

Step 16's pass-1 result (`g_ic` does not escape) is a lower bound. Converged runs with the step 16 options show
`g_ic` escaping in pass 2, at sites the pass-1 snapshot does not reach yet. Each site below was found that way,
then declared from its source.

- **`rcUpdateTxDoneAmpdu2+0x104`** (and the other calls through `+116` of the libpp rate-control state:
  `rcGetAmpduSched` +0x5e/+0x70/+0x7a, `rcUpdateTxDoneAmpdu2` +0xdc, `rcUpdateRate` +0x8e, and their ROM rev3
  bodies). `ind_arity.json` gives them one argument.
  - The field is written only by `rcUpdatePhyMode` (+0xac, +0xe6, +0x126, +0x27c, +0x2ec), with one of
    `rc11BRate2SchedIdx`, `rc11NRate2SchedIdx`, `rc11GRate2SchedIdx` or `rcLoRaRate2SchedIdx`. These are leaf
    functions that read only a0.
  - No ROM body stores a word at +116 apart from unrelated code (deflate, PHY, JPEG, SPI, BT).
  - In each caller the state is the function's a0, kept in `s0`, which is only reloaded in epilogues.
  - The run uses the ROM body of `rcGetAmpduSched` and the flash bodies of the other two; `INDARITY` reports
    the unused alternates.
- **`ieee80211_hostap_attach+0xcc`**: the result of `wpa_funcs` slot 28 is stored at `vap+316`. Slot 28 is
  field 7, `void *(*wpa_ap_init)(void)`, assigned only `hostap_init` (`esp_wpa_main.c:551`). `hostap_init`
  (`esp_hostap.c:61`) takes no arguments and returns a block it allocates itself, so `cb_tables.json` declares
  the slot with `ret: untracked`.

**Result.**

- Pass 1 is unchanged (vap+312 257, node+0 255, `g_ic+16` 18); `INDARITY` reports each rate-control entry
  used for the body the run binds (ROM `rcGetAmpduSched`, flash `rcUpdateRate` and `rcUpdateTxDoneAmpdu2`).
- In pass 2 of a converged run, `g_ic` still escapes at `ieee80211_hostap_attach+0xcc`, now as
  `global-content-escaped`. `PTSTO_DEBUG=smear:.bss.g_ic` shows that `g_ic`'s smear grows again in pass 2,
  first at `hostap_del_mac_info_from_list+0x104` and `hostap_recv_ctl` +0x100/+0x162. These are stores of
  values read back from the MAC-info lists, reached through the list-head table `CSWTCH.232`. The values
  are a mix of constants, `@cb:wpa_funcs` and function atoms at small offsets, so the pass-2 smear feeds
  itself. Its seed is the next thing to find.


## Step 18 (pt-maclist): the MAC-info list elements

Lane: claude/pt-maclist, from pt-stack's step-17 tip (dbf2be94). It continues step 17's open item: in pass 2 of a
converged run, `g_ic`'s smear grew at `hostap_del_mac_info_from_list+0x104`. This section is written for
independent review.

**The lists (from relocations and ESP-IDF; no retail text).**

- Four list heads, `g_deauth_mac_list`, `g_sa_query_mac_list`, `g_auth_mac_list` and `g_assoc_mac_list`
  (`ieee80211_hostap.o`, 12-byte `.bss` objects each in its own section). Layout: a STAILQ head, `+0` first
  element, `+4` pointer to the last link word, `+8` count.
- They are reached through a 16-byte `.rodata` table of the four head addresses. `CSWTCH.228`, `.230` and `.232`
  (in `hostap_query_mac_in_list`, `hostap_add_in_mac_list` and `hostap_del_mac_info_from_list`) and `.LANCHOR7`
  (`clear_mac_queue`) all name that one section, indexed by the list type after a `<= 3` check.
  `wifi_softap_start` initialises the heads through their own section anchors (`.LANCHOR27`, `.LANCHOR39`-`41`).
  A census by symbol name alone finds no initialiser; the anchor-aware one does.
- The elements are 12 bytes, allocated in `hostap_add_in_mac_list` through the adapter's `_wifi_zalloc` slot. With
  `--auto-alloc` they form one type, `@hostap_add_in_mac_list+0x98`. Layout: `+0` link word, `+4..+9` the MAC,
  copied from the caller's argument by a 6-byte `memcpy`. The element is appended with the usual STAILQ tail
  insert and unlinked with STAILQ_REMOVE (the store at `+0x104` writes the successor into the predecessor's link
  word). The retail definitions of these three functions are weak symbols. ESP-IDF has strong stubs for them
  (`esp_wifi/src/wifi_init.c:680-696`), but they sit inside the `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` at `:606`,
  so they are compiled only without SoftAP support (default y). In the default build the retail bodies are the
  ones linked (wording fixed after review 88).

**The seed: two imprecisions, found with `PTSTO_DEBUG=fm:`, `val:` and `smear:`.**

1. *The MAC copy smeared the whole element.* A block copy into a tracked heap type wrote the copied content to
   every known field of the type and to its smear, whatever the destination offset and length. The 6-byte MAC
   copy at `hostap_add_in_mac_list+0xc4` copies from a frame buffer whose type holds pointers: the receive
   buffers' types (`@wDev_Rxbuf_Init+0x34`, `+0x106`), `pp.o:.dram1.3`, X, and others. Through the smear, the link
   word at `+0` then held them. The list walk in `hostap_del_mac_info_from_list` loads predecessors from link
   words, and `+0x104` stores through them, so every object those pointers may name took a smear store. When the
   loaded soup included `g_ic` (pass 2), `g_ic` was smeared.
   `--range-copies` already limits such copies for globals (step 11); it never applied to heap types.
2. *The element's MAC pointer escaped through stale `a1`.* After an external `kind: copy` call, ptsto puts the
   external's return value (memcpy returns `dst`, here element `+4`) in `a0` and in `a1`. `hostap_add_in_mac_list`
   returns with that `a1` on one path, so under `--exact-ret` its `RET1` holds `('T', elem, 4)`. From there it
   reaches callers' `a1`, other callees' `PARAM a1` and their returns (more than 100 functions in pass 1,
   `PTSTO_DEBUG=val:@hostap_add_in_mac_list`). At two unresolved indirect calls it escaped the element type:
   - `wifi_set_config_process+0x592`, `wpa_funcs` slot 88;
   - then (with that slot declared) `sta_rx_eapol+0x156`, slot 16 of the `wpa2_funcs` table held at
     `g_ic+440`.

   An escaped element reads X | ESC at every field, and that is the soup step 17 saw.

**The rule: `--range-copies-heap`** (opt-in; needs `--range-copies`). A block copy (`kind: copy`) of a known
length `n` (a constant, its `--index` bound, or a `--copy-bounds` entry, exactly as `--range-copies` computes it)
into a tracked heap type `t` at a known offset `o` writes the copied content to `t`'s words at byte keys
`o-3 .. o+n-1` only, with no smear. These are the words a load of any width at any byte offset that overlaps
`[o, o+n)` reads, the same key range `--range-copies` uses for globals.

- It applies only where the destination atom is `('T', t, o)` with `o` an integer, `t` a base type with no
  `--layout`, `--stride` or sub-range. Every other destination keeps the old whole-type rule.
- The update is weak (a join), as for every heap store: the type stands for all objects of its allocation site.
- What the rule assumes: the copy stays inside the destination object, as `--range-copies` already assumes for
  globals and as the old rule assumed for the object's own fields. A copy that overran its object would reach
  the next heap block, which no rule here models.
- Unchanged: the copy's source side (`--copy-exact`, the escaped-source X | ESC), the record of the write
  (`COPY:` writes, `ZBLOCK`, so never-stored words of a zero-allocated type read X after any copy), and the
  `field-of-escaped` escape of what is copied into an escaped type (through `setFM`).
- Each run prints `## RCHEAP N` and one `RCHEAP site len N off O size S` line per call site the rule applied at
  (the size field was added after review 88).

**Data: two `cb_tables.json` additions** (the `--cb-tables` mechanism of step 4, with its in-run writer check).

- `wpa_funcs` slot 88: field 22, `void (*wpa_config_done)(void)`, assigned only at `esp_wpa_main.c:560`
  (unconditional), before registration. `wpa_config_done` (`:275`) takes no arguments and only calls
  `esp_set_scan_ie()`.
- `wpa2_funcs`, a new table at `g_ic+440`, `struct wpa2_funcs` (`esp_wifi_driver.h:169`, five pointers).
  - Holder writers: `esp_wifi_register_wpa2_cb_internal` (stores its argument) and
    `esp_wifi_unregister_wpa2_cb_internal` (stores 0).
  - The register function's only caller is `esp_client_enable_fn` (`esp_eap_client.c:844`). It is queued by the
    public `esp_wifi_sta_enterprise_enable`, with the table os_zalloc'd at `:850` and filled at `:856-859`
    before registration: slot 0 `wpa2_ent_rx_eapol` (four arguments, the three pointers retained), slot 4
    `eap_start_eapol_timer`, slot 12 `eap_peer_sm_init` and slot 16 `eap_peer_sm_deinit` (none of them takes
    arguments). Slot 8 (`wpa2_get_state`) is never assigned in `components/`, so it is NULL.
  - ROM census: `romflow.py` on the rev0, rev3 and rev101 listings finds no ROM store to `g_ic+440..443` and no
    store through `g_ic` at an unknown offset ([romflow440.txt](romflow440.txt)). The same tool and listings find the known
    writers of `g_ic+582`/`+583` (positive control).
  - Flash census: the run's anchor-aware GWRITE census (`--gfield g_ic:440:4`) and the in-run writer check
    (`CBTABLE wpa2_funcs`).

**Controls** (`c_hcopy.S` in `controls-stack.sh`). A 12-byte element is allocated, its link word cleared, 6
bytes of a global that holds a node pointer are copied to `elem+4`, and the element is linked into a global. A
reader loads one word of the element and writes `node+40` through it.

| Case | Word loaded | Without the option | With it |
|---|---|---|---|
| 1 | the link word, `+0` | writer (smear) | no writer, also without `--index` |
| 2 | `+4` (copied) | writer | writer |
| 3 | `+8` (bytes 8..9 copied) | writer | writer |
| 4 | the link word, length unbounded | writer | writer (old rule) |

Mutants: `hcopy-first-word` (only the first overlapping key written: case 3 fails) and `hcopy-unbounded` (an
unknown length taken as 4: case 4 fails). The other control scripts are unaffected: the option is off by default
and the diagnostics only print.

**Review 88 changes** (review 88 approved the tables and the element; for `--range-copies-heap` it asked for the
changes below, which come from its diff, `~/scratch/review-88/r88-fix.diff`):

- **The copy length comes from the external's `len_args`.** Before, the length register was always `a2`, for
  every `kind: copy` external. `strcpy` (`kind: copy`, two arguments, no `len_args`) copies strlen(src)+1 bytes,
  and its `a2` is a stale register, so a small stale `a2` let the rule drop words the copy reaches. The same code
  serves step 11's `--range-copies` for globals and the frame-copy branch, so the defect was in the approved
  step-11 option too. Now:
  - the length is the register named by the entry's `len_args`;
  - without an ext table, only `memcpy` and `memmove` take `a2`;
  - with no length register, the copy has no length and keeps the old whole-object rule;
  - a `--copy-bounds` entry applies only where there is a length register.
- **The object-size check.** `HSIZE[t]` (named apart from pt-getie's `--const-add` table `TSIZE`) holds the constant sizes of every allocation site born as type `t`.
  - It is monotone: any birth whose size is not a constant makes it unknown for good, with a `bump` on every change.
  - The rule applies only where the size is known and `0 <= o` and `o + n <= min(size)`; otherwise the old rule
    applies.
  - The MAC-list element passes (12 bytes; the copy covers 4..10).
- Controls: `c_r88.S` cases 1-5 and `c_r88g.S` (the reviewer's, in `controls-stack.sh`).

  | Control | What it does | Expected |
  |---|---|---|
  | r88-1 | 6 bytes to `elem+6`, the aligned word at `+4` loaded (the `o-3` pad) | writer |
  | r88-2 | `strcpy` with a stale `a2 = 2` | writer |
  | r88-3 | `memcpy`, n = 2 | no writer |
  | r88-4 | a copy past the end of an 8-byte element | writer |
  | r88-5 | the same copy inside a 12-byte element | no writer |
  | `c_r88g.S` 1 / 2 | the globals path: `strcpy` with a stale `a2` / `memcpy` | writer / no writer |

  New mutants `hcopy-no-lowpad`, `hcopy-any-len` and `hcopy-no-size` each fail at least one check.
- `romflow440.txt` was regenerated with main's jr-fixed `romflow.py`. Its rows are unchanged.

**Impact on the approved step-11 `--range-copies` (globals).** C3 pass 1 with step 17's option set, which includes
`--range-copies` but not `--range-copies-heap`, plus this branch's `cb_tables.json`, was run with the tool before
the fix (61c331b7) and after it, from the same seeds. The figures do not change:

- the `.txt` output (every FIELD and GFIELD writer list, ESC, CBTABLE, COPYBOUND and INDARITY line) is
  byte-identical;
- the written stack resolutions are identical;
- the stderr escape lines are the same set; only the order of two lines and the reason printed for one first
  escape differ;
- counts: vap+312 257, vap+324 255, node+0 255, `g_ic+16` 18, `g_ic+436` 22, eb 24/23/20, ESC 24.

C3's only `strcpy`, in `ieee80211_phy_mode_show`, copies into a frame buffer whose figures the fix does not move.

**Diagnostics** (print only): `PTSTO_DEBUG=fm:SUBSTR`, exact-offset growth of a heap type's words, and
`PTSTO_DEBUG=val:SUBSTR`, the first memory word, smear, parameter, indirect parameter or return that receives a
tracked atom of a type containing SUBSTR.

**The flash census of `g_ic+440..443`** (`--gfield g_ic:440:4`, pass 1) has 22 rows. They are the same sites as the
`g_ic+436..439` census with the register and unregister functions swapped for the `wpa2` pair: the block writes,
sub-word stores and aliased NULL stores that step 4 classes for `+436`. The in-run writer check reports
`CBTABLE wpa2_funcs ... applied`.

**Results, pass 1** (step 17's options, seeded with pt-stack's last resolutions; "+ maclist" adds `--range-copies-heap`
and the two table entries):

| | step 17 | + maclist |
|---|---|---|
| vap+312 / +324 | 257 / 255 | 257 / 255 |
| node+0 | 255 | 255 |
| `g_ic+16` / `+436` | 18 / 22 | 18 / 22 |
| eb +4 / +64 / +76 | 24 / 23 / 20 | the same |
| ESC types | 26 | 25: `@hostap_add_in_mac_list+0x98` no longer escapes |
| `RCHEAP` sites | - | 74 |

Pass 1 does not reach the step-17 symptom; the converged runs below do.

**Pass 2** (the same options, `--max-passes 2`, or a converged run read at its pass-2 marker):

| | step 17 | + maclist |
|---|---|---|
| ESC types after pass 2 | 190 | 190 |
| `G-ESC g_ic` | `ieee80211_hostap_attach+0xcc` | the same site |
| first pass-2 `g_ic` smear (`smear:.bss.g_ic`) | `hostap_del_mac_info_from_list+0x104` | `hostap_input+0x14c` |
| `hostap_del_mac_info_from_list+0x104` rows in the `g_ic` smear trace | present | none in all of pass 2 |
| element type `@hostap_add_in_mac_list+0x98` | escapes in pass 1 | escapes only in pass 2, after `g_ic` (field-of-escaped) |

So the MAC-list seed is gone, but `g_ic` still escapes in pass 2 at the same store: its smear now grows first at
`hostap_input` (`+0x14c`, `+0x176`, `+0x4f6`, `+0x60c`, `+0x692`), and the `wpa_funcs` holder load reads that
smear (the table has no `smear_census`). The vap/node/`g_ic` writer counts after pass 2 and at convergence are not
available:

- a two-pass run (`--max-passes 2`) under the 14 GB address-space limit on a 30 GB build host fails with MemoryError while
  stringifying the writes after `# pass 2`;
- the step-17 converged run reached 14.7 GB and failed in pass 3 after 55 minutes;
- on the largest build host (40 GB limit), the maclist converged run was still in pass 3 after 100 minutes (25 GB). The
  baseline run beside it was stopped by the memory guard when the host's available memory fell below 15 GB.

Only the pass-1 counts above are measured.

**The next root (not changed here).** In pass 2 every callback registered through `ppRegisterRxCallback` and
`ppRegisterTxCallback` becomes an external entry (`FN-ESC ap_rx_cb ... global-content-escaped`). It is stored into
`TxRxCxt`, which escapes in pass 1 at the ROM `ppProcTxCallback` call through the TX-callback words, and that call
is unresolved because the loaded words include `TxRxCxt`'s smear. `PTSTO_DEBUG=smear:TxRxCxt` (pass 1) shows that
smear coming from indexed stores of buffer pointers in the ROM `ppResortTxAMPDU`, whose index (read from its frame)
has no bound under `--index`. A bound on that index, or a stride/sub-range layout that keeps the queue array apart
from the callback words, would let `ppProcTxCallback` resolve. Then `ap_rx_cb`, and through it `hostap_input`, would
no longer run with X | ESC arguments.

**Also open: stale `a1` after a call.** The element pointer reached two unresolved calls only because ptsto joins an
external's return value into `a1` as well as `a0`, and `--exact-ret` returns whatever `a1` holds. The two table
entries close the two calls, not the spread. pt-getie's stackuse `--a1-live` (claude/pt-getie) cuts the pass-1
`RET1` spread of the element pointer from 508 to 297 functions. A declared 32-bit return type (a return that does
not read `a1`), checked at each call site per the 2026-12-21 A-RET32 ruling, would remove it at the source.

**`cb_tables.json` slots 12 and 0.** `wpa_funcs` slot 12 (`wpa_sta_connected_cb`, one argument, read only, for
`cnx_auth_done+0x4fc`) and slot 0 (`wpa_attach`, no arguments, for `wifi_station_start+0x4c`) are pt-getie's entries,
committed on this branch to avoid a JSON conflict. Their provenance is in the file. pt-getie counts 23 distinct
`wpa_funcs` slot offsets loaded in libnet80211; any undeclared slot that a run reaches escapes the table the same way.


## Controls

`controls-stack.sh` (`c_stack.S`, `c_cb.S`, `c_osi.S`, `c_tmr.S`, `c_ecopy.S`; one scenario per `--defsym CASE=n`)
has 131 checks and 43 mutants (`c_subw.S`, `c_bcopy.S`, `c_sobj.S`, `c_sobj2.S`, `c_ret.S`, `c_hcopy.S`, `c_r88.S`, `c_r88g.S` added). Each check runs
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
- Callback tables (step 4, `c_cb.S`, `cb_ctl.json`). The holder is filled by a listed writer and `&g_obj` sits
  in a5 at the slot call:
  - unresolved without the table, so `g_obj` escapes;
  - with it: applied, no escape;
  - the slot function's entry retains a0, and `&g_obj` is passed in a0: escape;
  - an unlisted writer voids the table: escape again;
  - an unlisted NULL-only store keeps the table;
  - with `--index`, an indexed store whose index goes through `zext.b` never reaches the holder.
- OS-adapter tail calls (step 4, `c_osi.S`): a `_timer_disarm` tail jump with `&g_obj+40`.
  - Without `--osi-tail` it is unresolved and `g_obj` escapes; with it, `g_obj` does not escape.
  - A retaining slot (`_queue_send`) still escapes it.
- Timer slots (step 5, `c_tmr.S`): `_timer_setfn`/`_timer_arm` on a timer embedded in `g_obj`, and
  `_timer_disarm` as a tail jump.
  - `g_obj` escapes without the option (`osi-slot:_timer_setfn`) and not with it.
  - The bound argument escapes (`osi-timer-cb`).
  - The callback is entered from outside (FN-ESC) and writes the node through its argument.
  - The write covers `g_obj+40..59`, not `+60`.
- Sub-word frame reads (step 5): with `--stack-subword-scalar`, a callee's byte load of the node's slot does not
  escape it. A callee's memcpy of the slot does, and so does a word load.
- Copies from globals (step 5, `c_ecopy.S`):
  - an element-set copy under `--index` does not carry a word outside its elements;
  - a copy from an escaped global carries ESC (soundness fix).
- Sub-word stores (step 6, `c_subw.S`, `--fnptr`). Through an untracked pointer:
  - a byte store of a word loaded from a global holding `&g_obj` escapes without the option and not with it;
  - a packed-struct store of `&g_obj` (shifted parts to adjacent bytes) still escapes; this is the guard;
  - a zero-extended low half (`slli 16; li; srli 16`) does not trip the guard.
- Sub-word frame reads (step 6): a callee that reassembles the node's slot from four byte loads and keeps the
  word still escapes it under `--stack-subword-scalar`. So does one that loads the word and only compares it.
- Byte copies (step 7, `c_bcopy.S`). Each of these carries the node:
  - a counted `lbu`/`sb` loop from a global holding a node pointer to an untracked destination;
  - the same loop under `--index --subword-store-scalar`;
  - a strcpy-style loop that compares the byte before storing it;
  - the same loop into a tracked global, whose reload is then a writer.
  A single byte from a scalar word does not.
- Scalar objects (step 7, `c_sobj.S`, `sobj_ctl.json`). The `+0x24a` shape is a byte-length copy from a
  declared range:
  - the node escapes without the claim, and not with it (with `--index` for the length's range);
  - without `--index` it is unproven and escapes;
  - an unlisted exact-offset pointer store voids the claim, and the node escapes;
  - an unlisted write through an aliased base is listed and the claim stays applied.
- Aliased stores (step 8, `c_sobj2.S`). A node pointer is stored through a base that may be a claimed `g_cfg`
  word, an escaped string literal, or a second node.
  - Without the claims the node escapes as global content. With them it does not, and nothing escapes through
    `ext_sink`.
  - An exact store into the string through a string-only base voids that section.
- Return uses (step 9, `c_ret.S`, `ret_ctl.json`). An entry named outside returns `&g_obj`:
  - it escapes as `return-to-external` without the claim and not with it;
  - when the entry's address also escapes, it escapes again.
- Holder smear (step 9, `c_cb.S` CASE 6). An unknown-index store smears the holder object:
  - without `smear_census` the call is unresolved;
  - with it (`cb_ctl_sc.json`) the table applies.
- A holder that is NULL in the default configuration (step 10, `cb_ctl_nd.json`): the call through it calls
  nothing.
- Range-limited copies (step 11, `c_rcopy.S`): see step 11.
- A frame argument to a slot function that only reads it (step 12, `c_cb.S` CASE=7), and `_event_post` (steps 12 and 13, `c_evt.S`): see steps 12 and 13.
- Byte copies at known offsets (step 14, `c_bcopy.S` CASE=5, 6) and the coexistence adapter (step 14, `c_coa.S`): see step 14.
- Reviewed copy-length bounds (step 15, `c_rcopy.S` CASE=4): see step 15.
- Reviewed indirect-call arity (step 16, `c_ind.S`): see step 16.
- Heap range copies (step 18, `c_hcopy.S`): see step 18. The osi_arity.py fix: `controls-osiarity.sh`.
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
  - no writer check, an unseeded table slot, no `zext.b` range, `--osi-tail` off;
  - the timer slot's argument not escaping, the callback not escaping, no timer write;
  - sub-word reads widened to every load; element copies reading every word; no GESC on copies;
  - no sub-word store guard; the reassembly guard ignored;
  - no byte-copy guard; byte tags dropped at branch narrowing; no scalar-object write check;
  - pointer values kept in claimed words;
  - the `--ret-uses` claim kept after the address escapes; the smear ignored without a census;
  - returns ignored.

`../controls/run.sh`, `../node/controls/run.sh`, `../eb/controls-eb.sh`, `../types/controls-types.sh`,
`../ext/run.sh`, `../index/controls-index.sh`, `../controls-chan/run.sh`, `../ppbases/controls-ppbases.sh` and
`../recheck/controls-othertools.sh` pass unchanged.

## Reproduction

As in `../index/README.md`, plus `--stack-summaries --stack-ires ires.json` (and `PTSTO_DEBUG=esctype` for the
first escapes), run twice: the first run writes the seeds and the second uses them. Run on the largest build host
under an address-space limit. Pass 1 takes under a minute seeded and about 4 minutes unseeded (CPython). Every
figure here is from pass 1.

## Step 19 (pt-wpafuncs): the whole `wpa_funcs` table

`cb_tables.json` now declares all 28 slots of `struct wpa_funcs` (`g_ic+436`), with 21 new `ext` entries. Slot 64
(`wpa_config_bss`) is NULL. All the others are set in the default sdkconfig, some of them under SoftAP, WPA3-SAE
or OWE-STA options, each of which defaults to y.

Two censuses cross-check the table:

- an anchor-aware flash census, in which 27 of the 28 slots are loaded (not slot 24), only in libnet80211;
- a ROM census, which finds no reader of the holder or of any slot.

The pass-1 counts are unchanged. Two first escapes caused by unresolved slot calls are gone: slot 108 at
`scan_add_ssid_do`, and slot 56 at `scan_profile_check`, which had been `s_wifi_nvs`'s first escape. Source
table, census, controls and measurement: [wpafuncs/README.md](wpafuncs/README.md).

## Step 20 (pt-wpafuncs): several declared externals at one site; pointer-compare loop bounds

This section is written for independent review. After step 19, pass 1 left two unresolved indirect calls in
libnet80211 proper: `cnx_sta_associated+0xf0` and `wifi_internal_ioctl_process+0x64`. Each now has an opt-in rule.
Both rules are marked `pt-wpafuncs` in `ptsto.py` and listed in `../CHANGES.md`.

### `--ind-multi-ext`: `cnx_sta_associated+0xf0`

**The site.** `cnx_sta_associated+0xf0` is an indirect tail jump. On one path its target is loaded from
`wpa2_funcs` slot 4 (`eap_start_eapol_timer`), and on the other from `wps_funcs` slot 12 (`wps_start_pending`).
Both slots are declared in `cb_tables.json`. `resolve_ind` treated a target holding two different externals as
unknown, so every argument register escaped (`indirect-unresolved`).

**The rule.** The rule applies when the target holds only addresses of undefined symbols, at least two of them,
plus NULL if present. Each of those symbols must have an ext-table entry of kind `call`. Then:

1. Each entry is applied (`do_call([], name)`) to a copy of the caller state at the call: registers, frame slots and
   the stack-escape flag.
2. The states after the calls are joined: registers and frame slots by union, where a slot absent from one state
   reads X there (as an absent slot or register reads); the stack-escape flag by or.
3. Global effects (escapes, writes, smears, PARAM joins) only grow, so they simply accumulate.

**Why this is sound.** At run time exactly one of the named functions is called, and each entry over-approximates
its own callee. The union of the states after each possible callee therefore covers the state after the call.

**Cases that keep the old rule.**

- a function atom among the targets (an analysed body plus an external);
- any other atom (X, a constant, an untracked pointer);
- an undefined symbol without an entry;
- an entry of kind `copy`, `zero` or `charw`.

**Not changed.** The stackuse resolution recorded for such a site is TOP, which is conservative.

**Controls.** `c_mext.S` is in `controls-stack.sh`, with three mutants:

| case | shape | without | with |
|---|---|---|---|
| 1 | ext_a or ext_b, both read a0 = &g_obj | indirect-unresolved | no escape |
| 2 | as 1, ext_b retains a0 | indirect-unresolved | ext-retain:ext_b |
| 3 | ext_a or a target loaded from untracked memory | indirect-unresolved | indirect-unresolved |
| 4 | ext_a or an untabled undefined symbol | indirect-unresolved | indirect-unresolved |
| 5 | as 1, ext_a returns its argument; the result is stored through an untracked pointer | indirect-unresolved | store-through-untracked |
| 6 | tail-call form of 1 | indirect-unresolved | no escape |
| 7 | tail-call form of 5 (the joined return leaves the function) | indirect-unresolved | return-to-external |

Mutants:

- `mext-first-only` applies only the first name, so case 2 fails.
- `mext-last-state` keeps the last state instead of the join, so cases 5 and 7 fail.
- `mext-untabled` drops the entry requirement, so case 4 fails.

### `--ptr-ne-refine`: `wifi_internal_ioctl_process+0x64`

**The site.** `wifi_internal_ioctl_process` looks a request type up in `s_ioctl_table`. This is a 24-byte `.data`
object in `ieee80211_ioctl.o` with three `{type, handler}` pairs: `{1, wifi_ioctl_ht2040_set}`,
`{2, wifi_ioctl_ht2040_get}` and `{3, NULL}`. It is reached through a section anchor, and the relocations give the
two handler words.

- The function steps a pointer by 8 from the table's start until the pointer equals the end address, table+24, held
  in another register. The loop's back edge is `bne p, end`.
- On a type match with a non-NULL handler, the function tail-calls that handler.
- Without the end compare, ptsto saw the pointer's offsets 0, 8, 16, 24, 32, … and widened them to an unknown
  offset after WIDEN (4).
- The handler load then read every word of the table, including the type constants 1, 2 and 3. So the target was
  partly unknown, and the call escaped `s_ioctl_table` and both handlers.

**The rule.** On the edge where the two compared values differ (bne taken, beq not taken), suppose q holds exactly
one atom `('G', sym, k)` with an integer k. Then that atom is removed from p, provided p holds other atoms too.
Pseudo-globals (`@cb:…`, `@abs`) are excluded. A `--index` refinement of the same edge, if any, is applied first.

**Why this is sound.**

- A `G` atom with a known offset is one concrete address, because a global is one object.
- On that edge p ≠ q, so p is not that address.
- `T` atoms (allocation sites), `S` atoms, unknown offsets, element sets and the `@cb` pseudo-globals are not
  refined. Each of them may stand for several addresses: a `@cb` table may be re-registered as a new allocation.
- If p holds only that atom, the edge is infeasible, and the state is kept as is (conservative).

**Effect here.** With the rule the pointer stays at offsets {0, 8, 16}. The handler load at +4 reads
{`wifi_ioctl_ht2040_set`, `wifi_ioctl_ht2040_get`, NULL}, and the call resolves to the two analysed handlers. The
NULL word needs `--zero-init --data-zero`, which are already in the evidence options.

**Controls.** `c_pne.S` is in `controls-stack.sh`, with two mutants. Case 1 is the shape above. Case 2 has an end
register holding two atoms, so the rule does not apply and the call stays unresolved. Case 3 uses the beq form.

Mutants:

- `pne-wrong-edge` refines the equal edge, so cases 1 and 3 fail.
- `pne-any-q` refines with a multi-atom q, so case 2 fails.

### Results (pass 1, C3)

These figures are measured on the merged tree: this branch plus pt-maclist f2103da5, which carries review 88 and
origin/main. The options are step 19's (the full step-18 set plus the whole `wpa_funcs` table), seeded, second run
of each.

| | step 19 | + `--ind-multi-ext` | + both |
|---|---|---|---|
| vap+312 / +324, node+0 | 257 / 255, 255 | the same | the same |
| `g_ic` +16 / +436 / +440 | 18 / 22 / 22 | the same | the same |
| eb +4 / +64 / +76 | 24 / 23 / 20 | the same | the same |
| ESC types | 24 | 24 | 24 |
| `RCHEAP` sites | 48 | 48 | 48 |
| functions still dirty | 2655 | 2655 | 2653 |
| `MULTIEXT` / `PTRNE` sites | - | 1 / - | 1 / 10 |
| indirect-unresolved sites | 18 | 17 | 16 |

The `RCHEAP` count is 48 on the merged tree, against 64 before the merge (review 88's size check). The step-19
figures in `wpafuncs/README.md` were taken before the merge.

**Unresolved calls in libnet80211 proper.** None are left in pass 1. The 16 that remain are:

- in libmesh (11 sites in 10 functions);
- in libsmartconfig: `ht40_scanning_sync_frame`, and `sc_get_ssid_passwd` (2 sites);
- in libespnow: `mt_set_lmk`;
- in the ROM `ppProcTxCallback`, which is TxRxCxt, step 18's next root.

**What the two rules removed.**

- `--ind-multi-ext` removes the escapes of `eap_start_eapol_timer` and `wps_start_pending` at
  `cnx_sta_associated+0xf0`.
- `--ptr-ne-refine` removes those of `s_ioctl_table` and both ht2040 handlers at
  `wifi_internal_ioctl_process+0x64` (the handlers' later ROM-side escape at `coex_hw_timer_set` goes too).
- The 9 other `PTRNE` sites are in FTM, mesh and wdev table walks of the same shape. They are listed in the run
  output for review.

**First escapes.**

- `g_ic`: none in pass 1.
- vap and node: `esp_wifi_sta_get_ie+0x70` (node with reason `ret-read-content` on the merged tree).
- `s_wifi_nvs`: `esp_wifi_ap_get_prof_pmk_internal+0xc` (return-to-external).

So in pass 1 the next roots are three:

- the returns to outside code at `esp_wifi_sta_get_ie+0x70` (vap and node);
- the return at `esp_wifi_ap_get_prof_pmk_internal+0xc` (`s_wifi_nvs`);
- TxRxCxt in the ROM.

### Review 96 applied

Review 96 approved `--ind-multi-ext` on condition that its control and mutant were added. It asked for changes to
`--ptr-ne-refine`. All of the following are in this commit.

- **Deterministic mutant.** The refinement now loops over q's atoms in sorted order (`for y_ in sorted(qv_,
  key=repr)`) after the one-atom check. The `pne-any-q` mutant deletes that check, so it refines with every atom of
  a multi-atom q. CASE 2 of `c_pne.S` then catches it on every hash seed: before, it caught the mutant only on
  some. `controls-stack.sh` passes under PYTHONHASHSEED 0-7.
- **The reviewer's controls and mutants.**
  - `c_mx96.S` with `mx96.json`: the stack-escape flag must join by or. Mutant `mext-escst-all` is caught.
  - `c_pn96.S`: two allocations of one type share an atom, so a heap atom must never be q. Mutant `pne-heap-q` is
    caught.
- **A fail-closed identity guard**, for the premise "one key, one address".
  - At load, `--ptr-ne-refine` refuses to run unless:
    - (a) the member basenames are unique;
    - (b) no member has two sections of one name;
    - (c) no global is defined by two members.
  - The removed atom must be a `member:section` key of an analysed member.
  - It must not be a section that defines a name listed by any given ROM linker script (`--rom-ld`,
    `--rom-data-ld`, `--rom-live-ld`) or by `--rom-bound`. That excludes ROM-bound and ROM-derived atoms.
  - Undefined names, `@abs` and `@cb:` are never q.
  - Control `pne-refuse`: a duplicate basename is refused. Mutant `pne-no-premise` is caught.
- **Auditable output.** Each `PTRNE` line now names p, q and the removed atom.

**C3 pass 1 with the guard** (merged tree, both options, seeded): the output is identical to the run above apart
from the `PTRNE` lines. The 10 sites and their removed atoms are those of review 96's table, each exactly one past
the end of its input section:

- `ieee80211_ioctl.o:.data.s_ioctl_table+24`;
- `ieee80211_ftm.o:.bss.ftm_resp_ctx+12` (5 sites);
- `mesh_schedule.o:.bss.mesh_tx_task+48` (2 sites);
- `mesh_schedule.o:.bss.mesh_tx_mbox+168`;
- `wdev.o:.dram1.37+132`.

The `PTRNE` line for the ioctl walk names the branch, `wifi_internal_ioctl_process+0x68`. The call it resolves is
at +0x64.
