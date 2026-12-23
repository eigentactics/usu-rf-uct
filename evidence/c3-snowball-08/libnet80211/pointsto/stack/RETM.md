<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# The returned IE pointer at esp_wifi_sta_get_ie (pt-getie)

Lane: claude/pt-getie, based on pt-stack step 16 (d66e299e). This adds four opt-in options to `ptsto.py`:

- `--null-edges`;
- a second `--ret-uses` use kind, `read-bytes`;
- `--null-index` and `--const-add`, two `--index` add transfers added later for the next sites; see "Follow-up:
  cnx_node_alloc and cnx_sta_leave" at the end.

It also adds one entry to [ret_uses.json](ret_uses.json). It is written for independent review. Nothing here goes
into `tools/infeasible_sites.json`, and there is no PROOF file.

## The site

After step 15, vap and node first escaped at `esp_wifi_sta_get_ie+0x70`, its only return (`return-to-external`). The
function takes a BSSID and an element id. It returns NULL when `g_ic+16` (the STA vap) is NULL. Otherwise it looks
up the scan record for the BSSID (`cnx_rc_search`) and returns one of four things, chosen by the element id:

- a pointer into the record at +830;
- one of the pointers stored in the record at +824, +952 or +956.

It returns NULL for an unknown id, or when no record is found.

So two different things reached the escape:

1. **A path-insensitivity artefact (the escape that was measured).** In pass 1 the returned set is
   `{vap+0, 0}`, which the run prints with the debug patch described under "Results". On the NULL-vap path the
   function returns the register it just tested against zero. That register is exactly 0 there. ptsto is
   path-insensitive, so it kept the loaded `g_ic+16` value (vap) on that edge too, and vap "returned to external
   code". No execution returns vap. In pass 1 the record search has not returned anything yet (`--exact-ret` lower
   bound), so the real returns don't appear at all.
2. **The real returns:** a pointer into the record, or an element buffer pointer loaded from it. They do reach
   code outside the model.

## The public contract (who gets the pointer, what they may do with it)

`esp_wifi_sta_get_ie` is declared only in `components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h:343`,
a private header. Under the 2026-12-22 private-header ruling (pt-stack), only ESP-IDF calls it; an app call is
out of domain. The census below is over ESP-IDF v6.1.1 `components/` (grep for the name) and the pinned C3
archives (`nm`; the only definition is libnet80211's, and no other archive references it).

| Caller | Default build | Use of the result p |
|---|---|---|
| `wpa_supplicant/src/rsn_supp/wpa.c:2779, 2781, 2785, 2787` (`wpa_set_bss`) | yes (`ESP_WIFI_WPA3_COMPATIBLE_SUPPORT` default y for the last two) | Passed with length `p[1] + 2` to `wpa_sm_set_ap_rsn_ie`, `_rsnxe`, `_rsne_override` or `_rsnxe_override`. Each of these runs `os_memdup(p, len)` (and a debug hexdump of the same range) and keeps only the copy. |
| `wpa.c:2808` | yes (same option) | Tests p against NULL. Reads `p[0]` and `p[1]`, and `p[2..5]` (at 2816) only after a `p[1] >= 4` check (at 2813). |
| `esp_supplicant/src/esp_wpa3.c:57, 64` | yes (`ESP_WIFI_ENABLE_WPA3_SAE`, `_SAE_H2E`, `_WPA3_COMPATIBLE_SUPPORT` default y) | Tests p against NULL and reads one byte, `p[2]` or `p[6]`. |
| `esp_wifi/wifi_apps/roaming_app/src/roaming_app.c:392, 396, 1655` | no (`ESP_WIFI_ENABLE_ROAMING_APP` default n; out of the default domain) | Not counted. |

In every in-domain use, p lives in a local of the calling block. No caller:

- stores through p;
- keeps p (or a pointer derived from it) after that block;
- passes p anywhere but the four setters, which copy the bytes.

`p[1]` is a byte, so every read lies in `[p, p + 257)`.

The pointer reaches ESP-IDF, not the app. ESP-IDF code takes a byte copy of at most 257 bytes, so the bytes it
reads become outside memory.

## Rule 1: `--null-edges` (no assumption)

On the edge where `beqz r` or `bnez r` found r == 0 (the taken edge for beqz, the fall-through for bnez), r's value
is replaced by exactly `{C 0}`. The `BL` byte tags are kept, as the `--index` edge narrowing does. On that edge,
r's `--index` narrowing is skipped because the value is already exact.

- This is the instruction's semantics, not a premise: on that edge the register equals 0. Other registers and
  memory are unchanged, which is sound and only less precise.
- The existing NUL removal on the non-zero edge is untouched.

## Rule 2: `--ret-uses` use `read-bytes` {max: N}

A `ret-uses/1` entry `{"use": "read-bytes", "max": N}` (0 < N ≤ 4096) states that every outside call site:

- only reads bytes `[p, p + N)` of the returned a0 value p;
- never stores through p;
- keeps no pointer derived from p past those reads.

The read bytes may be copied into outside memory. ptsto then applies the following at the entry's returns, in
place of `return-to-external` on a0:

- **Tracked object, known offset k** (not strided, not a `--layout` sub-object): the contents of the words that
  overlap `[k, k + N)` escape (keys `k - 3 .. k + N - 1`, plus keys of unknown offset), with the object's smear.
  The reason is `ret-read-content`. The object itself does not escape.
- **Global, known offset:** the same over its words, with its smear.
- **Unknown offset, strided or sub-object view:** the whole base object's contents escape, plus the smear. The
  object itself still does not escape. For a `--layout` sub-object view this is the whole base, not the
  sub-object's range: N bytes may run past the sub-object's end. Review 82 found the committed c3c1ad9f narrowing
  to the sub-object; this commit fixes it, with no effect on the C3 figures, where only ebd has a layout.
- **Anything else** (a stack pointer, a function address): it escapes as before (`return-to-external`).

The claim is limited in three ways:

- It holds only while the function's address has not escaped (`FNADDR`), as for `null-test`. Outside code that
  holds the address may call it anywhere.
- It covers a0 only. a1 is handled by `--exact-ret` and still escapes as before, so A-PROTO for a1 is **not** used
  here. `read-bytes` refuses to run without `--fnptr --exact-ret`: without `--exact-ret`, a1 would join a0 under the
  claim.
- It needs `--fnptr`, which excludes `--channels`, so a run combining `read-bytes` with `--channels` is refused.

Premises a reviewer should check:

- **P1 (census).** The caller list above is complete for the default C3 image: ESP-IDF code compiled into it plus
  the pinned archives. The function is private-header, so app calls are out of domain (2026-12-22 ruling).
- **P2 (read extent).** Each in-domain use reads only within `[p, p + 257)`, and none writes through p or keeps it.
  The setters' `os_memdup` and `wpa_hexdump` read exactly `len = p[1] + 2` bytes. The one-byte reads are at fixed
  indices 0, 1, 2 and 6, and at 2..5.
- **P3 (copies).** Treating the copied bytes' contents as escaped is conservative. ESP-IDF parses the copies as
  bytes, but the rule does not rely on that.
- **P4 (in bounds).** As everywhere in ptsto, the read is modelled inside the returned object's words: keys past
  the end of the object don't exist. This rule doesn't analyse whether `p + p[1] + 2` stays within the object it
  points into. That would be a memory-safety question, not a points-to one.

## Controls

[controls-retm.sh](controls-retm.sh) ([c_retm.S](c_retm.S)) has 39 checks and 15 mutants. It is standalone,
because pt-stack owns `controls-stack.sh`. A node (1008 bytes) holds global addresses around the read window
`[600, 857)`:

- g_lo at +596, which is before the window;
- g_in at +604;
- g_edge at +856, the last word that overlaps it;
- g_past at +860, after the window;
- a 64-byte buffer at +8, holding g_bin.

The checks:

- **Without the option,** the node escapes (`return-to-external`), and every field follows.
- **CASE=1, node+600 with `read-bytes` 257:**
  - the node does not escape;
  - g_in and g_edge escape (`ret-read-content`);
  - g_lo, g_past, the buffer and g_bin do not.
- **CASE=2, the address of getie handed to an external:** the claim is void, and the node escapes.
- **CASE=3, the buffer pointer loaded from the node:** only the buffer's read words escape (g_bin). The buffer and
  the node do not.
- **CASE=4, an unknown offset:** every word's contents escape (g_lo, g_past, the buffer), but the node does not.
- **CASE=8, the node also in a1:** it escapes. a1 is not covered.
- **Review 82's cases** (after its `ctl/c_r82.S`):
  - CASE=9, node+602, an unaligned k like the real +830: g_ov at +600 overlaps bytes 602..603 and escapes, and g_lo
    does not;
  - CASE=10, node+8 plus an unknown offset under `--layout node=a@0,b@512`: g_sub at +520, in sub-object b,
    escapes, and node.a does not;
  - CASE=11, `&g_tab+8`, a global at a known offset: g_y at +12 escapes, and g_x at +4 and g_tab do not;
  - CASE=12, node+600 with g_sm stored at an unknown offset before the other fields exist, so only the node's
    smear holds it (under `--index`): g_sm escapes.
- **Schema:** a `read-bytes` entry without `max` is refused, and so is `read-bytes` without `--exact-ret`.
- **`--null-edges`:**
  - CASE=5 (beqz) and CASE=6 (bnez): returning the register on its zero edge escapes nothing with the option, and
    the node without it;
  - CASE=7: the non-zero edge still returns the node with the option.

The mutants, each caught:

- `retread-ptr-escapes`: the pointer escapes instead of its contents;
- `retread-no-content`: the contents are not escaped;
- `retread-fnaddr-kept`: the claim is kept after the address escapes;
- `retread-short-range`: the range is one byte short;
- `retread-low-overlap`: the lower overlap is one key too wide;
- `retread-no-low-overlap` (review 82): the lower overlap is dropped (k-3 → k);
- `retread-no-smear-T`: the object's smear is not escaped;
- `retread-G-no-content` and `retread-G-ptr-escapes`: the global branch does nothing, or escapes the pointer;
- `retread-sub-narrow`: a sub-object view escapes only the sub-object's range;
- `retread-a1-covered`: a1 is put under the claim;
- `retread-no-exact-ret`: the `--exact-ret` check is dropped;
- `retread-no-max-check`: the max check is dropped;
- `null-edge-swapped`: the zero state is applied on the wrong edge;
- `null-edge-off`: the option does nothing.

Without the options, `controls-stack.sh` still passes in full, including its `ret-uses-ignore-addr` mutant.

## Results (C3, pass 1, seeded)

The configuration is the step-16 evidence configuration: pt-stack's command line, `ires44.json` seed, the fixed
`osi.json`, and the d66e299e data files. The entry is the one in
[ret_uses.json](ret_uses.json).

| Run | vap+312 | vap+324 | node+0 | `g_ic+16` | `g_ic+436` | eb +4/+64/+76 | vap/node first escape |
|---|---|---|---|---|---|---|---|
| step 16 (reproduced) | 257 | 255 | 255 | 18 | 22 | 24/23/20 | `esp_wifi_sta_get_ie+0x70` (return-to-external) |
| `read-bytes` entry only | 257 | 255 | 255 | 18 | 22 | 24/23/20 | `esp_wifi_sta_get_ie+0x70` (node via ret-read-content, vap+0 among the returns) |
| `--null-edges` only | 228 | 226 | 227 | 18 | 22 | 24/23/20 | `cnx_node_alloc+0x6c` (store-through-untracked) |
| both | 228 | 226 | 227 | 18 | 22 | 24/23/20 | `cnx_node_alloc+0x6c` (store-through-untracked) |

- In pass 1, `--null-edges` alone moves the escape. With both options, the function's returned set is `{0}`; a
  debug copy of ptsto printed it (`RETREAD-VAL`, not part of the commit).
- The `read-bytes` rule covers the real returns, which appear only once the record search has returned. Its
  effect is therefore checked by the controls, and in pass 2 (below).
- `g_ic` does not escape in pass 1, as at step 16.

**The next first escape,** `cnx_node_alloc+0x6c`, stores the new node into a table inside the AP vap, through the
pointer loaded from `g_ic+20`. The base holds `{vap (unknown offset), X}`, which shows as a `WILD tracked-through-X`
row. The X comes from the never-stored `g_ic+20` word (`--zero-init`, so 0) plus a scaled index: a constant plus a
non-constant offset becomes X in `shift`. That loses A-NULL, even though the index is bounded below 0x1000 on that
edge. Under `--index`, a candidate refinement is NULL plus a bounded R offset, which stays below 0x1000 and is
therefore an A-NULL no-access address. That is not done here.

## Pass 2 (diagnostic)

See the handover report. In the d66e299e configuration `g_ic` escapes in pass 2 at `rcUpdateTxDoneAmpdu2+0x104`
(pt-stack step 16), so pass-2 counts are not evidence for this rule.

## Reproduction

The evidence command line is pt-stack's step-16 one (README, step 16; `go2.sh` there), plus
`--ret-uses ret_uses.json --null-edges`, with this directory's `ret_uses.json`. Pass 1 takes about 30 s under
CPython.

## Follow-up: cnx_node_alloc and cnx_sta_leave (`--null-index`, `--const-add`)

These two rules came after the first handover (c3c1ad9f) and review 82's changes (18e3d9be), at the coordinator's request. Both change only the
`--index` transfer of `add` (`idx_op`), and both need `--index`.

**`--null-index` (A-NULL, already accepted).**

- At `cnx_node_alloc+0x6c` the base is the word at `g_ic+20` (the AP vap) plus a scaled loop index. The index is
  bounded to at most 10, so the offset is at most a few hundred bytes. The word may also be 0: it is never
  stored in pass 1, and `--zero-init` reads that as 0.
- Before, a scalar member of the pointer set (here the 0) plus any index became X, and the store through X escaped
  the new node (`store-through-untracked`).
- Now, in an add of a pointer set and a bounded index, each scalar member with a known upper bound gives the exact
  sum as an R, provided the sum's upper end is below 0x1000. That R is a no-access address (`isnull`, A-NULL, the
  2026-12-21 ruling), so the store writes no object memory, as the existing NULL-plus-small-offset rule already
  says for `addi`.
- Pointer members, unbounded indices and unknown scalars (X) are unchanged.
- The 0x1000 guard only keeps the rule to the A-NULL page. An R above it is untracked at its use, as X is, so
  dropping the guard is an equivalent mutant. It is not listed.
- **Scope: the rule is global**, not specific to this site. Review 83's instrumented C3 pass-1 run counted about 501
  fires at about 70 sites (e.g. `mesh_tx_task_main+0x2b8`, 36 times). Every fire gives an R below 0x1000 by
  construction.

**`--const-add` (no assumption beyond the model's own).**

- At `cnx_sta_leave+0x192` the base of a store is `&g_cnxMgr` plus the absolute `lui` value 0x1000. The store lands
  at `g_cnxMgr+4068`, inside the 4104-byte object.
- The generic `add` transfer gave the pointer an unknown offset and added X, and the X escaped the node.
- Now, when one operand set is all pointers and the other is all exact constants (an absolute `lui` value, a
  constant, or a one-value R), the result is each pointer moved by each constant, as `addi` does (`shift`). The
  constant is read as signed 32-bit.
- This is the arithmetic itself. A pointer that left its object would break the model's in-bounds premise, which
  `addi` already relies on. With 32-bit constants that premise reaches much further, so (review 83) the rule now
  **checks it**. Each shifted offset is exact, and it is kept only when it lies in `[0, size]`:
  - for a global, `GSIZE`, its section's size;
  - for an allocated type, its `--alloc` size, when every `--alloc` entry for the type has a fixed size.

  Anything else falls back to the old transfer (unknown offset plus X): an out-of-range offset, an unknown size, a
  stack, strided or sub-object view, or an unknown offset. Every run prints a `## CONSTADD` line with the number of
  kept shifts, the number of fallbacks and the fallback sites.
- **Scope: the rule is global.**
  - In review 83's instrumented C3 pass-1 run it fired 139 times at about 110 sites.
  - The reviewer checked every fire's largest offset against its object's size (for example g_cnxMgr 4096 of
    4104, g_ic 720 of 760, the TOUCH_v2 allocation 2732 of 2824): all were in bounds.
  - With the check, C3 pass 1 reports `## CONSTADD 128 exact shifts in bounds; 29 fallbacks ... at 16 sites`. The
    fallbacks are unknown-size allocations (auto-allocated types), stack views and similar. None of them is an
    out-of-range offset of a sized object, and the figures below are unchanged.

**Controls** (`controls-retm.sh`):

- `c_nidx.S` covers `--null-index`:
  - CASE=1, NULL or `&g_tab` plus an index bounded to 28: g_obj does not escape with the option;
  - CASE=2, an unbounded index: it still escapes;
  - CASE=3, an index up to 0x1ffc, past the page: it still escapes;
  - CASE=4, an unknown scalar instead of 0: it still escapes;
  - `--null-index` without `--index` is refused.
- `c_cadd.S` covers `--const-add`:
  - CASE=1, `&g_big + 0x1000` and a store at -28: g_obj does not escape, and the store is a `g_big+4068` writer;
  - CASE=2, a non-constant addend: it still escapes;
  - CASE=3, `(&g_big+4100) + 0xfffff000`: the store is a `g_big+4` writer, so the constant is read as signed.
- The new mutants, each caught:
  - `null-index-x-as-null` (X treated as 0);
  - `null-index-off`;
  - `const-add-unsigned`;
  - `const-add-no-shift` (moved by 0);
  - `const-add-off`.
- Review 83's controls (`c_r83.S`, its `ctl/c_r83.S` CASE 1–7 unchanged) and the bounds check:
  - CASE=1, a non-zero base (2040) plus an index up to 0xffc, which passes the page: it escapes;
  - CASE=5, the same base with an index up to 0x7fc, which stays below the page: it does not escape;
  - CASE=2, an index set whose largest member passes the page: it escapes;
  - CASE=3, `&g_big` plus a ranged index: the store reaches the element set 0..28 (not g_big+0 only);
  - CASE=4, 6 and 7, mixed addend sets (`{lui, X}`, `{0, X}`, `{lui, a range}`): each falls back, and g_obj escapes;
  - CASE=8, `&g_big + 0x1000`, in bounds: a g_big+4096 writer, no escape;
  - CASE=9, `&g_big + 0x2000`, past the object: the fallback, so g_obj escapes.
- Review 83's mutants, each caught: `r83-ni-base-ignored`, `r83-ca-ranged`, `r83-ca-partial`, plus
  `const-add-unchecked` (the bounds check dropped).
- Totals: 66 checks and 24 mutants.
- **Approved, review 83 re-check, 2026-12-22:** `--null-index` and `--const-add` (bounds-checked), with the re-check's
  controls (`c_r83b.S` CASE 1–3: a negative global offset falls back, a 1008-byte node + 0x1000 falls back, node +
  1000 is kept) and mutants `r83b-G-neg-ok`, `r83b-T-no-upper` and `r83b-G-no-upper`.

**Results** (C3, pass 1, seeded; same configuration as above):

| Options | vap+312 | vap+324 | node+0 | `g_ic+16` | `g_ic+436` | eb +4/+64/+76 | vap/node first escape |
|---|---|---|---|---|---|---|---|
| read-bytes + `--null-edges` | 228 | 226 | 227 | 18 | 22 | 24/23/20 | `cnx_node_alloc+0x6c` (store-through-untracked) |
| + `--null-index` | 226 | 224 | 238 | 18 | 22 | 24/23/20 | `cnx_sta_leave+0x192` (store-through-untracked) |
| + `--null-index --const-add` | 209 | 207 | 209 | 18 | 22 | 24/23/20 | `cnx_auth_done+0x23e` (spill-to-escaped-stack) |

- One-pass counts are lower bounds and need not be monotone. With `--null-index`, node+0 gains 12 writers (11
  net), all of them ESP-MESH getters that memcpy into their app out-parameter, and loses `cnx_node_remove+0x18a`.
  The out-parameter is X plus ESC, so whether it counts as a node writer depends on whether node is already in
  ESC when the getter is analysed in this pass. Moving node's escape later in the pass changed that order.
- With `--const-add` the count falls to 209.

**Next first escape** (`cnx_auth_done+0x23e`, `spill-to-escaped-stack`): vap is spilled into a frame that already
counts as escaped. The fallbacks, in order (`STACK` lines):

- `+0x10a`: `ieee80211_phy_mode_show` on a1. The callee returns with a1 unchanged (`reta0/a1`), so a frame address
  left in a1 counts as returned. This is the per-site a1 liveness check of the A-RET32 ruling (pt-stack).
- `+0x184` and `+0x208`: `wifi_log` retains through its variadic spill (`spilled to a leaked frame`).

Either one escapes the frame, so both need settling before the spill stops escaping.

## Follow-up 2: a1 liveness (`--a1-live`) and the cnx_auth_done blockers (`--su-quiet-frame`, `--su-copy-bounds`)

All three options are opt-in and need `--stack-summaries`. Review status: not reviewed yet.

### `--a1-live` (A-RET32 as a checked fact; needs `--exact-ret`)

**The problem** (reported by pt-maclist).

- At a call to an external, ptsto puts the external's return value in a1 as well as a0. After memcpy, a1 = dst.
- hostap_add_in_mac_list returns an int, but on its early-error path after the MAC memcpy it returns with that a1.
- Under `--exact-ret`, RET1 then carries the element pointer, and so do the PARAM a1 of every callee that the
  callers reach afterwards. RET/RET1 are per function, not per call site, so a value one caller leaves in a dead
  a1 reaches every caller of a shared callee.

**The rule** has three parts, each a liveness fact rather than an assumption (ruling 2026-12-21: A-RET32 only as a
checked fact per site).

1. **Interprocedural a1 liveness at returns** (stackuse `A1`).
   - A return reads a1 only if some caller may read a1 after the function returns. A1[f] is the least fixpoint of
     the following, each making it true:
     - f is forced;
     - some direct call site of f has a1 live after the call (stackuse's per-site liveness, which now uses A1 at
       the caller's own returns);
     - some function that tail-calls f has A1 true;
     - f is reached by an indirect call (`note_indirect`).
   - Forced functions are those code outside the model may call: entries (not declared void/scalar in the entry
     refs, A-PROTO), address-taken functions, ROM bodies, ROM-script names and `--extern-entry`. Their outside
     caller may read a1.
   - Before, every return read a1. That made a1 live after any call followed by a return.
2. **Call sites.** Where a1 is dead after a call, it is X there, and ptsto's `setRET` records X for a1 when A1[f]
   is false.
3. **PARAM binding.** A register r carries nothing from a call site into the callee unless:
   - r ∈ USE(callee), meaning the callee reads it for its own use; or
   - r ∈ PASS(callee), meaning it may reach the callee's return unwritten, and r is live after the call. For a
     tail call, a0 counts as live, and a1 counts as live when A1 of the tail caller is true.

   Liveness after a call is computed only for a0 and a1, so a2..a7 always count as live there. A dead register is
   bound as X.

**Soundness.** Every exclusion rests on liveness. The register is written before any read on every path, or the
callee neither reads it nor returns it to a reader of this call. The liveness model is pt-stack's: calls read USE ∪
(PASS ∩ live-out), TOP and untabled externals read a0–a7, and unmodelled instructions read every register they name.
Escapes happen only at reads, so this changes values only in dead registers.

**C3 pass 1:**
- A1 is true for 1,786 of 3,010 functions, 716 of them forced.
- The counts and the first escape are unchanged.
- The RET1 spread of the `@hostap_add_in_mac_list+0x98` element pointer falls from 508 to 297 functions. This was
  measured with a print-only scratch copy. The a0 spread (RET) is unchanged at 118.
- The rule makes no escape disappear in pass 1. Its value is the narrower value sets, which pt-maclist's diagnostics
  read.

**Controls** (`c_a1.S`; pass1 returns at once, so a1 passes through it):
- CASE 1: c1 leaves &g_obj in a dead a1 and c2 hands its a1 to an external. g_obj escapes without the option, but
  not with it.
- CASE 2: c1 reads a1 after the call: it escapes.
- CASE 3: pass1 reads a1 itself: it escapes.
- CASE 4: the call goes through a tail-calling mid: no escape with the option.
- CASE 7: as 4, with c1 reading a1, so the tail caller's reader counts: it escapes.
- CASE 5: c1 is a non-void entry: it escapes.
- CASE 6: pass1 is address-taken and called through a pointer: it escapes.
- `--a1-live` without `--exact-ret` is refused.

Mutants: `a1-bind-always`, `a1-no-pass`, `a1-site-always-dead`, `a1-tail-dead`, `a1-entry-unforced`,
`a1-taken-unforced` (the taken set and the indirect hook) and `a1-tail-a1-not-propagated`.

**Review 86 (2026-12-22).**

`--su-quiet-frame` and `--su-copy-bounds` are approved, with the reviewer's two extra controls. `--a1-live` was
returned with CHANGES. All of the following is applied (its own commit):

- **The fixpoint re-scan.** `_run` records every function whose call-site liveness changed (`la_dirty`), and
  `_a1_fix` re-checks their call sites too, not only the newly grown functions'. Before, an indirect site that ptsto
  resolved later grew a callee's USE/PASS, and with it the liveness at an earlier call in the caller. That reader
  was missed.
  - `c_r86.S` CASE 1 is that cascade: g_obj escaped without the option but not with it.
  - The reviewer's verifier found no instance in C3 pass 1, so the figures are unchanged.
- **`note_indirect` ordering.** It reads the version before growing A1, so an A1-only change is reported to ptsto.
- **Seeded indirect sites.** The targets of seeded indirect-call resolutions (`--stack-ires`) are forced at
  initialisation, as indirect callees; seeds never pass through `note_indirect`.
- **A-PROTO at TOP sites.** An entry declared void/scalar is not forced. Under `--fnptr` an unresolved (TOP) indirect
  call may reach such an entry, and an *analysed* caller that reads a1 after that call then relies on A-PROTO for
  an inside caller too: its call type must match the entry's declared type, which returns nothing in a1. This
  extends the A-PROTO use stated above (outside callers) to inside indirect callers.
- **New controls** (`c_r86.S`):
  - CASE 1, the indirect cascade: g_obj escapes;
  - CASE 2, the non-tail chain `c1 → mid2 → pass1`, with the reader in c1: escapes;
  - CASE 3, a va_list address stored at an *unknown* own-frame offset, then reloaded: escapes;
  - CASE 4, a second function whose strcpy jr is at the same offset as pm's: the bound must not apply, so it
    escapes.
- **New mutants:** `r86-a1-fix-no-rerun`, `r86-qf-unknown-offset` and `r86-cb-addr-only`.

### The cnx_auth_done blockers

The earlier reading of `+0x10a` (above: "the per-site a1 liveness check") was wrong.

**`+0x10a`.** `ieee80211_phy_mode_show(node, buf)`'s summary for buf was "writes=?":

- it tail-calls `strcpy(buf, s)`, and the ext table gives strcpy no length;
- every path to that tail call loads s with one of seven constant strings, the longest 5 characters.

`--su-copy-bounds` lets the summaries use reviewed `--copy-bounds` entries for copy-kind externals.
[copy_bounds.json](copy_bounds.json) gains `ieee80211_phy_mode_show+0x3a`, max 6, with the string list as its
provenance. Each run reports the entry as used or unused (`COPYBOUND`), whether ptsto or the summaries use it.

**`+0x184` and `+0x208`.** `wifi_log` is variadic:

- it spills a4..a7 into its frame;
- it stores the va_list address (its own frame) in a local slot;
- it hands that address only to OS-adapter slots `_log_write`, `_log_writev` and `_log_timestamp`, all in
  `OSI_QUIET`.

Either action marked its frame "leaked", so every spilled argument (the caller's %s buffer) counted as retained.

`--su-quiet-frame` changes two things:

1. An own-frame address handed to an `OSI_QUIET` slot does not leak the frame. Such a slot keeps nothing and writes
   nothing, which is the definition the existing rule for caller pointers already uses. Its reads are console text,
   which is outside the model (ruling 2026-12-21, no `%n`).
2. A word store of an own-frame address at a known offset of the own frame does not leak it. S tracks the slot,
   so a later word load hands the address back, and the existing leak checks apply to it.

An app vprintf hook (`esp_log_set_vprintf`) receives the va_list. W-LOG-HOOK-WRITE makes a hook that writes
through its arguments out of domain. The ruling of 2026-12-22 (COORDINATOR-NOTES, pt-getie) covers keeping them: "An
app vprintf hook (esp_log_set_vprintf) must not use its va_list, or any pointer derived from it, after it returns ...
Keeping and later using it is out of domain." With both, the premise stands.

**Agreement with `proofs2/livein.py` (rule R3, accepted by review 85 for txcbflow2).** livein.py fixes wifi_log's
consumed registers at a0..a3: the variadic registers are only formatted (no `%n` in any pinned archive string), so
they carry no write-through. `--su-quiet-frame` reaches the same conclusion for the stack summaries, mechanically
rather than by name: wifi_log's a4..a7 spill slots stay unretained because the frame they sit in reaches only quiet
(console) adapter slots. Both rest on the console ruling (no `%n`) and the vprintf-hook rulings above. They differ in
scope:
- R3 is a per-name table entry, used by livein.py's liveness.
- `--su-quiet-frame` is a general rule over own-frame addresses, checked per function, and it applies to any function
  with the same shape. Its controls show it does not fire when the frame reaches a non-quiet slot, a global, or a
  reloaded slot passed to an external.

**Controls** (`c_qf.S`):

- CASE 1, the wifi_log shape: no escape with `--su-quiet-frame`.
- These still escape:
  - CASE 2, the va_list also handed to a non-quiet slot;
  - CASE 3, the address stored into a global;
  - CASE 4, the slot reloaded and passed to an external.
- CASE 5, the strcpy shape:
  - no escape with the bound (`used`);
  - with an entry that names the auipc, the bound is `unused` and g_obj escapes.

Mutants: `qf-any-slot-quiet`, `qf-any-store` and `cb-any-site`.

`controls-retm.sh` totals: 92 checks and 37 mutants at 59a12a0f; with review 86's controls, 97 checks and 40
mutants, all caught.
`controls-stack.sh` passes unchanged (the new options are off by default).

**C3 pass 1** (step-16 evidence configuration with read-bytes, `--null-edges`, `--null-index`, `--const-add`,
`--a1-live`, `--su-quiet-frame` and `--su-copy-bounds`; the bound file is this directory's `copy_bounds.json`):

| Options | vap+312 / vap+324 / node+0 | g_ic+16 / g_ic+436 | eb +4/+64/+76 | vap/node first escape |
|---|---|---|---|---|
| up to `--const-add` | 209 / 207 / 209 | 18 / 22 | 24/23/20 | `cnx_auth_done+0x23e` |
| `+ --a1-live` | 209 / 207 / 209 | 18 / 22 | 24/23/20 | the same |
| `+ --su-quiet-frame --su-copy-bounds` | **205 / 203 / 207** | 18 / 22 | 24/23/20 | **`cnx_auth_done+0x4fc`** (indirect-unresolved) |

- All of cnx_auth_done's frame calls are now refined (`STACK` lines): +0x10a writes 6 bytes, and +0x184/+0x208
  read and write nothing.
- The next site, `+0x4fc`, is a call through the `wpa_funcs` table (`g_ic+436`) at slot +12, which this branch's
  `cb_tables.json` (d66e299e) does not declare. That is the cb-tables lane's data (pt-stack / pt-maclist).

### Follow-up 3: wpa_funcs slot +12 (cnx_auth_done+0x4fc)

**The site.** At `cnx_auth_done+0x4fc` the call goes through `g_ic+436` (the wpa_funcs table) at offset 12, with a0
pointing at the node's MAC field. Offset 12 is `struct wpa_funcs`'s fourth member, `wpa_sta_connected_cb`
(`esp_wifi_driver.h:142`). esp_wpa_main.c:541 installs `wpa_sta_connected_cb` (:313) there. That function only
calls `supplicant_sta_conn_handler(bssid)` (esp_common.c:340). Under the default `CONFIG_IEEE80211KV` (RRM and WNM
support default y), the handler passes bssid only to `wpa_bss_get_bssid`, which memcmp's 6 bytes of it. The function
reads its argument and keeps and writes nothing.

**Where the entry lives.** pt-maclist owns the cb-tables data, so the slot and its ext entry are committed on
claude/pt-maclist (5ebbe4bb86b5bdce9931de8c400ae7ac114ac869): `"12": "wpa_sta_connected_cb"`, with one pointer
argument that is not retained and a scalar return. This branch's `cb_tables.json` (d66e299e) is left unchanged.

**Measurement.** C3 pass 1, with the Follow-up 2 configuration and a local copy of this branch's `cb_tables.json`
plus that one slot and its ext entry:
- the counts are unchanged (205 / 203 / 207; g_ic+16 18, g_ic+436 22, eb 24/23/20);
- the table applies (`CBTABLE wpa_funcs ... applied`);
- vap and node still first escape at `cnx_auth_done+0x4fc` (indirect-unresolved).

**Why the escape stays.** A print-only debug copy shows the call target. It is
`wpa_sta_connected_cb` plus X and escaped atoms, so the slot resolves, but the holder load at `+0x4f6`
(`g_ic+436`) also yields X. Candidate writers of g_ic+436..439 in this run include `ieee80211_set_tim+0x4a/+0x66`,
byte stores at the element set g_ic+431..759 (the TIM bitmap). That is the unbounded INDEXED row of the review-71
ruling ("TIM bitmap from +431 ... must be bounded away from +436..439"). A load from the holder therefore includes
the bytes those stores may leave there, and a call through anything loaded from it is unresolved.

**Next step.** Bound ieee80211_set_tim's bitmap index (the AID range) away from +436..439, by a census or a reviewed
bound. The zero stores at E320..756/4 (cnx_node_alloc, cnx_node_remove, esp_wifi_set_ap_key_internal) only write 0
and are harmless here.

### Follow-up 4: what blocks cnx_auth_done+0x4fc (correction), and the set_tim lemma

**Correction to Follow-up 3.** The X in the `g_ic+436` holder load is **not** from `ieee80211_set_tim`'s byte
stores. ptsto writes the global word map (`setGM`) only for `sw`; sub-word stores into a global are recorded as
candidate writers (`GWRITE`) but never reach a loaded word. The holder load adds X | ESC because the pseudo-table
`@cb:wpa_funcs` itself has escaped.

- The escape happens at `wifi_station_start+0x4c` (`G-ESC @cb:wpa_funcs ... indirect-unresolved`). That is a call
  through wpa_funcs slot 0, `wpa_sta_init` = `wpa_attach(void)` (esp_wpa_main.c:136, :537), which no cb-tables
  entry declares.
- The unresolved call escapes all argument registers. One of them, a4, holds the table pointer.
- With slot 0 declared as well (nargs 0, measured with a local table copy), the table does not escape in pass 1:
  - the counts are unchanged at 205 / 203 / 207;
  - the next vap/node first escape is `cnx_auth_done+0x520` (`stack-read:wifi_event_post`).
- libnet80211 loads about 23 distinct wpa_funcs slots. Each undeclared one that is reached escapes the table in
  the same way. The slot data belongs to the cb-tables owner (pt-maclist); slots 0 and 12 have been proposed there.

**The set_tim index.** The lemma is [../settim/LEMMA-settim-aid.md](../settim/LEMMA-settim-aid.md), with the
mechanical check [../settim/settim_check.py](../settim/settim_check.py) (`--controls`). It bounds the TIM-bitmap
index to 0..1 (`g_ic+431..432`). After review 89 it is a recorded argument: it closes review 71's "TIM bitmap from
+431" row only once the node points-to lemma is established. It does not change the points-to figures.

### Follow-up 5: typed event payloads (`--event-types`, cnx_auth_done+0x520)

Review status: not reviewed yet. Its premise R-EVT is ruled (below).

**The site.** `cnx_auth_done+0x520` calls `wifi_event_post(4, sp+96, 48)`, which posts WIFI_EVENT_STA_CONNECTED.
Its payload is a 48-byte frame buffer. The stack summary already bounds the read to [-80, -32), and the contents
of the read words escape (`stack-read`). In pass 1 the words around sp+126..133 hold escaped objects. They come
from the 6-byte copy of the BSSID out of the STA vap (`vap+156`). The model copies the contents of whole words,
and vap's words there carry what unknown-offset stores have smeared into vap.

**What the post does.**

- `wifi_event_post(id, data, size)` (ieee80211_api.o) calls the OS-adapter `_event_post` slot with base
  `WIFI_EVENT`. ESP-IDF's `esp_event_post_wrapper` (esp_adapter.c:273) calls `esp_event_post`, which copies `size`
  bytes into the event.
- Handlers receive a pointer to that copy, so the copy is a bounded read: `--osi-event-copy` and the summaries
  already model it as one.
- What remains is whether the copied *bytes* can act as pointers for whoever receives them.

**The rule.** `--event-types FILE` (event-types/1; C3 file [event_types.json](event_types.json)) lists the
event-post wrapper, its id, data and size argument registers, and the event ids whose documented payload type has
no pointer member, each with its size. At a direct call to the wrapper the rule applies when:

- the id is a constant listed in the file;
- the size is bounded and within the type's size.

The frame bytes the data argument reads then count as *typed reads*: their contents do not escape. If a frame
address lies in a typed slot, the call falls back, as before. Each run prints `## EVTYPES` with the sites used.

**C3 entry.** Id 4 = `WIFI_EVENT_STA_CONNECTED` (esp_wifi_types_generic.h:1270-1275). Its payload
`wifi_event_sta_connected_t` (:1355-1365) holds `uint8_t ssid[32]`, `ssid_len`, `bssid[6]` and `channel`, the enum
`authmode` and `uint16_t aid`: 48 bytes and no pointer member.

**Premise R-EVT, ruled 2026-12-22.** COORDINATOR-NOTES says: "Event handlers (esp_event, Wi-Fi events) may use
event_data only through its documented event type (within sizeof the documented struct) and only for the duration of
the handler call; other use is out of domain." So a handler of an id listed here sees only the type's scalar fields.
Using bytes of a non-pointer field as a pointer, or keeping the payload pointer past the call, is out of domain.

**Controls** (`c_evtype.S`, with `evt_ctl.json` declaring id 4 as 48 bytes):

- CASE 1: id 4, size 48: g_obj, stored in the payload, does not escape with the option, and escapes without it.
- These still escape:
  - CASE 2: an undeclared id;
  - CASE 3: size 64, larger than the type;
  - CASE 4: an id that is not a constant.
- CASE 5: a frame address inside the payload makes the call fall back, and a later spill escapes.

Mutants: `evt-any-id`, `evt-no-size` and `evt-no-addr-check`. `controls-retm.sh` totals: 106 checks and 43 mutants,
all caught.

**Review 92: approved**, once two controls were added (done):

- CASE 6: the same call goes to `wep2`, a body identical to the wrapper but not the declared wrapper. It escapes.
- `evt_ctl_d2.json` declares `data_arg` 2 (the size register), so the real payload in a1 is not typed. It escapes.

Their mutants are `m92-any-wrapper` (any callee counts as the wrapper) and `m92-data-any-arg` (every frame argument
counts as typed), and both are caught (`controls-retm.sh`: 116 checks and 47 mutants). Review 92's non-blocking note: the size check uses only the upper bound. A
negative size, as an unsigned `size_t`, is far above any type size, so it already fails the bound.

**C3 pass 1** (Follow-up 2 configuration plus `--event-types`):

| cb_tables | vap+312 / vap+324 / node+0 | g_ic+16 / +436, eb | vap/node first escape |
|---|---|---|---|
| this branch's (d66e299e) | 205 / 203 / 207 | 18 / 22, 24/23/20 | `cnx_auth_done+0x4fc` (the undeclared wpa_funcs slots; Follow-up 4) |
| local copy + wpa_funcs slots 0 and 12 (pt-maclist 61c331b7) | **202 / 200 / 204** | 18 / 22, 24/23/20 | **`offchan_txop_start+0x370`** (`bytecopy-to-untracked`) |

`EVTYPES`: one site used, `cnx_auth_done+0x520`.

**Next site.** `offchan_txop_start+0x370` is a halfword store of a loaded halfword plus 1 (a sequence counter)
through the off-channel context pointer, which is untracked there. The byte-copy guard (pt-stack step 7) treats a
sub-word store of a loaded value as a block copy, and the BL tag survives the `addi`. So the increment counts as
copying memory contents into untracked memory. Two possible fixes:

- drop the BL tag on arithmetic other than masking;
- track the off-channel context.

### Follow-up 6: arithmetic clears the byte-copy tag (`--bl-arith-clears`, offchan_txop_start+0x370)

Review status: not reviewed yet.

**The site.** `offchan_txop_start+0x368..0x370` loads a halfword from the off-channel context (`lhu`, +206), adds
1, and stores it back (`sh`): a sequence-counter increment. The context pointer is untracked at that point.

The byte-copy guard (pt-stack step 7; ruling 2026-12-22, "byte-copy loops are block copies") tags every sub-word load
with `('BL', load site)`. It then treats a sub-word store of a tagged value as a block copy of whatever the loaded
memory may hold. `addi` (`shift`) kept the tag, so the increment counted as copying memory contents into untracked
memory (`bytecopy-to-untracked`). Because the load base's abstraction includes escaped objects, this made vap and
node escape.

**The rule.** `--bl-arith-clears`: an `addi` with a non-zero constant drops the BL tag from its result.

- The sum of a loaded byte or halfword and a non-zero constant is not a copy of the memory's bytes. A store of it
  writes a computed scalar, which `--subword-store-scalar` already treats as X.
- An `addi` of 0 is printed as `mv` and is handled by the `mv` transfer, which keeps the tag.
- A value whose only atom was the tag becomes X. An operand not reached yet (bottom) stays bottom.
- The other arithmetic transfers (`add`, `sub`, `or`, ...) already drop the tag. Only `andi` and `zext` keep it,
  because a masked byte is still that byte.

**Soundness.** The guard exists so that byte-wise copies of pointers (copy loops, `lbu`/`sb` pairs) are not missed.
A loaded byte plus a constant that is not a multiple of 256 is a different byte, so storing it does not copy the
source byte. After review 95 (N1), the rule fires only when `imm % 256 != 0`, which also covers `sb`; for `sh`, a
multiple of 256 changes the halfword, so this is conservative.

**Domain limit (stated).** A chain of `addi`s whose constants sum to a multiple of 2^(8·width), such as `addi 1;
addi -1`, is a net copy the rule does not see. Review 95 screened C3 flash and ROM and found no such load → `addi`* →
store chain; compilers do not emit one. Control R95 CASE 2 documents this limit.

**Reassembly is not covered by this guard (review 95, N2).** A pointer reassembled from byte loads with `slli`/`or`
was already X in ptsto's main loop before this change, because `slli` and `or` drop the tag. The `slli`/`or`
reassembly guard exists only in stackuse's `--stack-subword-scalar`, and `SHIFTPTR` only catches right shifts of
possible pointers. This is a pre-existing gap, not introduced here. Review 95 found about 40 flash functions with
4-byte `lbu`+`slli 24` reassembly; by eye all are frame fields, but that is a separate audit.

**Controls** (`c_blarith.S`):

- CASE 1, `lhu`, `addi 1`, `sh` into an untracked destination: no escape with the option, and the node escapes
  without it.
- These still escape:
  - CASE 2: a plain `lhu`/`sh` copy;
  - CASE 3: `addi 0`, i.e. `mv`;
  - CASE 4: an `addi` into another register while the original loaded byte is stored.

Mutants: `blarith-off`, and `blarith-source-cleared` (the tag dropped from the source register instead of the
result).

**Review 95: approved** (non-blocking notes N1–N5 applied):

- Its controls (`c_r95.S`) are added. These still escape:
  - CASE 1: half a pointer copied after an `addi` on the other half;
  - CASE 3: a byte-copy loop with `addi` only on the pointer registers;
  - CASE 4: a join of the tagged and the added value.
- CASE 2 is the documented limit, so it is checked as *not* escaping.
- Equivalent mutants, listed and not run:
  - `anyimm` (drop the `!= 0` test): objdump prints `addi rd,rs,0` as `mv`, so this transfer never sees 0;
  - `mod256` (the N1 guard itself): no control has a multiple-of-256 constant.

`controls-retm.sh` totals are given under Follow-up 7.

**C3 pass 1** (Follow-up 5 configuration, with pt-maclist's wpa_funcs slots 0 and 12 in a local table copy):

| Options | vap+312 / vap+324 / node+0 | g_ic+16 / +436 | eb +4/+64/+76 | vap / node |
|---|---|---|---|---|
| Follow-up 5 | 202 / 200 / 204 | 18 / 22 | 24/23/20 | first escape `offchan_txop_start+0x370` |
| `+ --bl-arith-clears` | **7 / 5 / 9** | 18 / 22 | 24/23/20 | **neither escapes in pass 1** |

`g_ic` does not escape in pass 1 either. Pass 1 is a lower bound.

**Pass 2 (review 95, N5: the 7 / 5 / 9 figures are pass-1 lower bounds only).** Run on the large build host in 29m51s, with `--max-passes 2`. The data were main's step-17 `ind_arity.json`
(dbf2be94), pt-maclist's `cb_tables.json` (61c331b7: wpa_funcs slots 0/12/28/48/60/88, wpa2_funcs, wps_funcs) plus
`--gfield g_ic:440:4`, and every pt-getie option:

| Pass | vap+312 / vap+324 / node+0 | g_ic+16 / +436 / +440 | eb +4/+64/+76 | ESC | first escapes |
|---|---|---|---|---|---|
| 1 | 7 / 5 / 9 | 18 / 22 / 22 | 24/23/20 | 21 | vap, node and g_ic: none |
| 2 | 1271 / 1276 / 1417 | 979 / 982 / 982 | 1426/1425/1422 | 188 | vap and node at `esp_wifi_get_negotiated_channel_local+0x9a`, g_ic at `hostap_input+0x14c` (both field-of-escaped) |

Two sites restore the escapes in pass 2. Review 95's own three-pass runs show the same picture, with or without
`--bl-arith-clears`.

1. **`rcUpdateTxDoneAmpdu2+0x104`.** Its indirect call is still unresolved in these runs and escapes `g_ic`,
   `g_cnxMgr` and `gScanStruct` (review 95's runs). In this run that call's step-17 `ind_arity` entry was used,
   and g_ic first escaped at `hostap_input+0x14c` instead.
2. **`pp_post+0x7e`** (`stack-escape`). pp_post builds the message it posts on its own
frame and hands the frame address to the OS-adapter queue-send slot. Under `--fnptr` that slot keeps its pointer
argument (`OSI_RETAIN`), so the whole frame escapes. The frame holds every API's IPC message object, and those
carry vap, node and g_ic. Pass-1 global escapes also feed the global-content cascade: `g_pm` through a timer
callback, and the tx/rx callback registrations. Follow-up 7 models the queue send.

### Follow-up 7: reviewed queue sends (`--queue-items`, pp_post+0x7e)

Review status: not reviewed yet.

**The site.** `pp_post` builds an 8-byte message on its own frame: the signal at sp+8 and the parameter at sp+12. It
zeroes the woken flag at sp+4 and calls OS-adapter slot 104 (`_queue_send_from_isr`) with:

- a0 = `xphyQueue`;
- a1 = sp+8, the item;
- a2 = sp+4, the flag.

Under `--fnptr` every queue-send slot is in `OSI_RETAIN`, so the frame address counted as kept and the whole frame
escaped (`stack-escape`). In pass 2 this is what brings every API's IPC message object, and with them vap, node and
g_ic, into ESC (Follow-up 6).

**What the send does.**

- `xphyQueue` is stored only at `pp_create_task+0xc6` (relocation scan of libpp and libnet80211; a ROM data name,
  under the accepted flash-twin assumption). The handle stored there is the queue that `pp_create_task+0x8a..0x98`
  creates through slot 376 (`_wifi_create_queue`, `queue_len` 200, `item_size` 8).
- ESP-IDF v6.1.1: `wifi_create_queue` (esp32c3/esp_adapter.c:83) calls `xQueueCreate(queue_len, item_size)`.
  `queue_send_from_isr_wrapper` (:220) calls `xQueueSendFromISR(queue, item, hptw)`, which copies 8 bytes of
  `*item` into the queue, keeps no pointer to `item`, and writes a `BaseType_t` through `hptw`.

**The rule.** `--queue-items FILE` (queue-items/1; C3 file [queue_items.json](queue_items.json)) lists reviewed
queue-send call sites, each with the item size, the item argument and any out arguments. At a listed site whose
target slots are all queue sends:

- **The item:** only the contents of the frame words overlapping `[item, item + size)` escape (`osi-queue-copy`),
  and the frame itself does not escape. A heap or global item escapes its contents.
- **Out arguments:** they receive a scalar word, and are not kept.
- **Other arguments** (the handle) escape as before.

The stack summaries (stackuse.py) apply the same rule:

- the parameters spilled into the item's slots count as kept, because they reach the receiving task;
- an item that is a parameter pointer is read for `size` bytes;
- an out argument is written for 4 bytes;
- the frame does not leak.

Each run prints a `QUEUEITEMS` line per entry, marked used or unused.

**Controls** (`c_queue.S`):

- CASE 1: `qpost`, the pp_post shape with `_queue_send_from_isr`. g_in, inside the item, escapes as
  `osi-queue-copy`; g_out, spilled outside the item, does not. Without the option both escape (`stack-escape`).
- CASE 2: `_queue_send_to_front` at the same site behaves the same way.
- These still escape:
  - a 16-byte entry, which covers g_out;
  - an entry naming the wrong address (reported `unused`);
  - CASE 3, a non-send slot at the listed site.

Mutants: `queue-off`, `queue-size-ignored` and `queue-any-slot`.

**Review 100 (CHANGES, applied).** Three changes.

1. **A second send was unlisted.** `pp_post` also sends the same 8-byte item on the same queue at `+0x10a`. That is
   the task-context path for signals up to 17: slot 100 `_queue_send`, where a2 is a tick count, a scalar. ESP-IDF's
   `queue_send_wrapper` (esp_adapter.c:211) calls `xQueueSend`, which copies too. It is now listed in
   [queue_items.json](queue_items.json).
   - **Correction.** In the pass-1 and pass-2 runs reported earlier, only `+0x7e` was listed, so the frame *still
     escaped at `+0x10a`*. The earlier reading "the frame no longer escapes, the 212 lines now carry
     `osi-queue-copy`" was wrong: that was only first-reason attribution, and the unchanged ESC 188 does not show the
     frame escape gone. Those figures are withdrawn as evidence for this rule.
   - **Not re-run.** Pass 1 and pass 2 must be re-run with both sites listed.
   - **Earlier runs, for the record:** pass 1 was 7 / 5 / 9 and `QUEUEITEMS pp_post+0x7e used`. Pass 2 was
     1271 / 1276 / 1417, g_ic+16 979, ESC 188, with vap and node first escaping at
     `esp_wifi_get_negotiated_channel_local+0x9a` and g_ic at `hostap_input+0x14c`.
2. **An own-frame address inside the item** now makes the frame escape (`stack-escape`) in ptsto, and leak in the
   stack summaries. Before, a frame address stored in the item reached the receiver without the frame escaping.
   With a task-context send the higher-priority receiver runs before the send returns, so this is a live-frame
   access. Control `c_qframe.S` (review 100) covers it. `pp_post`'s item words are a scalar signal and a parameter,
   so this was not reachable there.
   - **Open, pre-existing.** `--osi-event-copy` has the same hole for a frame address inside `_event_post` data:
     review 100's `c_evframe.S` escapes without the option and not with it. It is recorded here as an open item
     against that rule, which is the precedent for this one. It is not fixed in this lane.
3. **Stack-summary controls added:**
   - `c_qparam.S`: the caller's frame is the queued parameter, spilled into the item;
   - `c_qparam3.S`: the item is the parameter pointer itself;
   - `c_qmore.S` CASE 1: an item at an unknown own-frame offset;
   - `c_qmore.S` CASE 2: a pointer in the out slot, which survives because the adapter's write is conditional (a weak
     update);
   - `c_qmore.S` CASE 3: a frame address in the item of a callee.

   Review 100's three surviving mutants are killed, and so is the new check:
   - `r100-su-queue-no-retain`;
   - `r100-su-queue-no-leak-unknown`;
   - `r100-pt-out-as-scalar`;
   - `queue-frame-in-item-off`.

   A stack-summary-only variant of the frame-in-item check is equivalent here: ptsto's frame escape already carries
   the caller pointer. It is not listed.

**Controls.** `controls-retm.sh` totals, including review 95's (Follow-up 6) and review 100's controls: 138 checks
and 54 mutants, all caught.

