<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-ht-open-rom: guarded-argument sites of the "open-ROM" bodies, with their ROM callers counted

Author: strength-ht2 (libnet80211 fan-out), 2026-12-20. For independent review; nothing here is in
`tools/infeasible_sites.json` yet.

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`,
member `ieee80211_ht.o`. ROM ELFs: C3 rev0, rev3 and rev101 from esp-rom-elfs (first 16 hex digits of
each sha256 are in `romslots/results.txt`). The method is the same as review 52's
PROOF-ht-guarded-args (`guardnn/`, approved). What is new here is the ROM side.

## Sites

| Body | Site | Instruction | ROM-bound (`esp32c3.rom.ld`) | Other one-way sites |
|---|---|---|---|---|
| `ampdu_dispatch_as_many_as_possible` | 0xa | `beqz a0` (after `addi sp` and four `sw`) | yes, 0x4000182c | 0x12 (below) |
| `ampdu_dispatch_as_many_as_possible` | 0x12 | `bnez a1` (`a1` only read, by `mv s2,a1`, at 0xe) | yes | none |
| `ampdu_dispatch_all` | 0xa | `beqz a0` (after `addi sp` and four `sw`) | yes, 0x40001828 | 0x12 (below) |
| `ampdu_dispatch_all` | 0x12 | `bnez a1` (`a1` only read, by `mv s0,a1`, at 0xe) | yes | none |
| `ieee80211_ampdu_request` | 0x16 | `bnez a0` (before it: `lui`/`lw` of a5, `addi sp`, `sw`) | no | none |
| `ieee80211_ampdu_reorder` | 0x18 | `beqz a0` (after `addi sp` and eleven `sw`) | no (the line is commented out) | 0x1c (open) |

If approved:
- `ampdu_dispatch_as_many_as_possible`, `ampdu_dispatch_all` and `ieee80211_ampdu_request` become
  `strong`.
- `ieee80211_ampdu_reorder` gains a reviewed site but stays `partial`.

## Claim

In every in-domain execution, each body is entered with the tested parameter non-NULL.

## Argument

1. **Flash callers.** These come from `guardnn/callers.py` over all 17 pinned archives, listed in
   `guardnn/results.txt` under "PROOF-ht-open-rom.md".
   - `ampdu_dispatch_as_many_as_possible`: one call, from `ieee80211_ampdu_reorder`
     (`.wifirxiram.46` +0x162). Both `a0` and `a1` are NN.
   - `ampdu_dispatch_all`: two calls, from `ieee80211_ampdu_reorder` +0x1f4 and +0x256. `a0` and `a1`
     are NN at both.
   - `ieee80211_ampdu_request`: three calls, all with `a0` NN:
     - `ieee80211_encap_esfbuf` (`.wifi0iram.20` +0x502);
     - `esp_test_sta_create_addba` +0x38;
     - `esp_test_ap_create_addba` +0x80.
   - `ieee80211_ampdu_reorder`: two calls, `hostap_input` +0x5de and `sta_input` (`.wifirxiram.55`
     +0x510). `a0` is NN at both.

   For each body, the only other relocations are `net80211_funcs_init`'s HI20/LO12 address
   formation. It stores the address into the heap table that `net80211_funcs` points to, at:
   - +76 for `ampdu_request`;
   - +92 for `ampdu_reorder`;
   - +136 for `ampdu_dispatch_as_many_as_possible`;
   - +144 for `ampdu_dispatch_all`.

   There are no `MID` references, meaning none from another section into any body at a non-zero
   offset (the review-52 C2 extension).
2. **No flash code reads those slots.** Every flash relocation that names `net80211_funcs` is listed
   in `romslots/results.txt` ("flash" block), with the instructions that follow it. Apart from the
   stores in `net80211_funcs_init`, the reads are of slots 132, 176 and 192–212. None reads 76, 92,
   136 or 144. `net80211_softap_funcs_init` writes slot 132 only.
3. **ROM reads of the slots.** `romslots/romslots.py` follows every load of the `net80211_funcs`
   pointer in each ROM revision to the slot read and its use. No load is `UNRESOLVED`, which the
   tool reports when it can't follow a load to a slot read. Results:
   - Slots 76 and 92 are never read in any revision. So `ieee80211_ampdu_request` and
     `ieee80211_ampdu_reorder` have no ROM callers in any image, and step 1 is their whole caller set.
   - Slots 136 and 144 are read only inside the ROM copy of `ieee80211_ampdu_reorder`:
     - rev0: slot 144 at 0x40044eb8;
     - rev3: slot 144 at 0x400456e4;
     - rev101: slot 144 at 0x40047364 and 0x400473c2;
     - no revision reads slot 136.
4. **That ROM copy never runs.** In each revision, the ROM copies of `ieee80211_ampdu_reorder`,
   `ampdu_dispatch`, `ampdu_dispatch_all`, `ampdu_dispatch_as_many_as_possible`,
   `ampdu_dispatch_upto` and `ieee80211_ampdu_start_age_timer` are referenced only by their own
   `__call_<name>` jump-table stubs (`romslots/results.txt`, reference counts). No ROM instruction
   reaches the stubs:
   - no annotated jump or call;
   - no `auipc` pair resolving to a stub or a copy (`romaddr.py`);
   - no `lui` that could form the high part of one.

   No ROM data word equals any of these addresses (`romwords.py`), in all three revisions. A stub
   therefore runs only if image code links to its address through `esp32c3.rom.ld`:
   - For `ieee80211_ampdu_reorder` that never happens: its line in `esp32c3.rom.ld` is commented
     out, so every image links the flash body.
   - For the ROM-bound bodies, the caller set by the 2026-12-18 ruling is the `C3_ROM_OVERRIDE`
     image. `tools/rom-override/bodies.json` lists all of them, so the filtered ROM scripts bind
     those names to the image's bodies, and nothing in the image refers to the ROM stubs. This
     assumes the default override set, with `C3_ROM_OVERRIDE_ONLY`/`_EXCLUDE` unset.

   So the slot 144 reads in step 3 are dead code, and the ROM adds no caller to any of the four
   bodies.
5. **ESP-IDF sources.** `grep -rlwI` over `components/`, `examples/` and `tools/` (excluding `.a`)
   finds the dispatch and reorder names only in ROM linker scripts. For C3 that is
   `esp32c3.rom.ld`, already covered by step 4; S3's script is irrelevant. It finds
   `ieee80211_ampdu_request` nowhere.

## Domain points

- **Register facts only**, as in review 52. The verdicts do not depend on memory contents,
  concurrency, callbacks, faults or retail UB. Copy tracking (strength-ht2) is used once:
  `ampdu_dispatch_as_many_as_possible` passes `s2`, a copy of its guarded `a1`, to
  `ampdu_dispatch`. That call is not claimed here.
- **Embargo.** The `ampdu_dispatch*` and `ieee80211_ampdu_reorder` arguments are reorder-state
  pointers, tested for NULL. No frame field is involved, and the callers here are on the data
  receive path (`sta_input`, `hostap_input`, through `ieee80211_ampdu_reorder`), not the BA/ADDBA/BAR
  action path. `ieee80211_ampdu_request` is the send-side request; the coordinator's 2026-12-20
  ruling on send-side entry NULL tests applies to it.

## Not claimed (recorded in README.md)

- `ampdu_dispatch` 0x0: every flash call passes NN `a0`, but one caller is `ampdu_dispatch_upto`,
  which the BAR handler `ieee80211_process_bar_info` also calls. Held for the coordinator. The body
  stays `partial` anyway because of 0x6, a heap-field re-read.
- `ampdu_dispatch_upto` 0x18 and 0x1c: one caller is `ieee80211_process_bar_info`, on the BAR
  receive path (0x18's `a0` is NOT-NN there). Held.
- `ieee80211_ampdu_reorder` 0x1c: `a1` is the entry `a1` of `sta_input` and `hostap_input`, which the
  rx path reaches through `net80211_funcs` slots 88 and 132 from ROM and libpp. Open-caller.
- `ieee80211_ampdu_start_age_timer` 0x18 tests the global byte `g_ic`+584, not an argument. Its
  flash callers (`ieee80211_ampdu_age_all`, `ieee80211_ampdu_reorder`) do not guard it. It is
  analysis debt: it needs an anchor-aware writer census and a deinit race analysis.

## Reproduction

    ARS=$(grep -v '^#' ../../../../tools/c3-radio-archives.sha256 | awk '{print "'$HOME'/esp/esp-idf/"$2}')
    (cd guardnn && ./results.sh $ARS > results.txt)
    ROMDIR=<esp-rom-elfs dir> PY=<ESP-IDF python with pyelftools> romslots/run.sh $ARS > romslots/results.txt
