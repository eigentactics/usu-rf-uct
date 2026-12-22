<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp: post-audit census of the partial bodies' one-way sites (pp-sweep, 2026-12-22)

**Question.** After audit A-1222 and the 2026-12-22 rulings, which one-way sites of the libpp.a
`partial` bodies can close now, and what blocks each of the others? This is the libnet80211 sweep2
method ([../../libnet80211/sweep2/](../../libnet80211/sweep2/README.md)) applied to libpp, and it
repeats [../refresh/](../refresh/README.md) (2026-12-21) at the current main.

**Scope.** At main a6f195e8, 14 libpp.a entries are `partial`, with 27 one-way sites between them.
- Held bodies and held sites (claims-audit held names, and the site holds the refresh census
  withheld) appear as counts only.
- The two bodies with a `strength_hold` ("re-review pending: g_pm escape rows") belong to another
  lane and appear as counts only.
- Bodies whose terminal disposition is outside the default domain (`tools/c3_dispositions.py`) are
  classed, and reported in their own column as the top-level README does.

**Inputs.**
- Grading: `tools/regress.py --keys` with `--case-edges` on a build host, 14/14 passed. Every
  receipt's branch coverage equals the ledger's. `tools/partial_classes.py` gives the class letters
  (a 10, b 9, u 8).
- Approvals: `tools/infeasible_sites.json`.
- Rulings through COORDINATOR-NOTES 2026-12-22. These include the @param and function-pointer-field
  contracts (review 76, espnow-res), the init/deinit lifecycle (a1222-n80, review 71), private
  headers (pt-stack), aborted waits (a1222-small), dead writers (a1222-fix), [P-abort-PMP]
  (review 70) and review 78's guarded-args rule.
- Global writers: the order-independent `../../libnet80211/globals/globflow.py`, re-run here for
  `esp_mesh_quick_funcs`+128..131 (below).

## Outcome

[census.json](census.json) lists every site that is not held, with its regress class letter, the
outcomes reached, any beyond-domain label reasons, its class and a note.
[build_census.py](build_census.py) regenerates it. The build fails on any unclassified site, and on
any receipt whose branch coverage differs from the ledger's.

| Class | Sites | Bodies | What it means here |
|---|---:|---:|---|
| closed: case | 0 | 0 | none |
| case debt | 0 | 0 | none: no site outside the holds has an in-domain arm that a case could add |
| guarded-args (review 78) | 0 | 0 | none: no entry NULL test outside the holds is left open |
| domain-excluded (ruling) | 4 | 2 | `ppAddTimCount` (3) and `wDev_IndicateAmpdu` (1): terminal no-c3-caller (the README's "Not in the default domain" column) |
| analysis debt | 0 | 0 | none |
| approved | 4 | 2 | `ppTxPkt` 0x130, 0x16c, 0x1b0 (reviews 14 and 34) and `ppRxFragmentProc` 0x66 (review 34). Both bodies are partial only because of held sites |
| held | 14 | 1 held body, 7 bodies with only held sites, and held sites in both approved bodies | held (private); see coordinator. Counts only |
| other lane | 5 | 2 | the two `strength_hold` bodies (g_pm escape re-review). Counts only |

That makes 27 sites. **No site closes in this pass, so no key changes and the ledger is unchanged.**
Of the 9 partial bodies with an in-domain caller and no hold, every one-way site is either approved
or held. A case or a proof could only target a held site, and the brief rules those out. The
README's libpp row (646 strong, 12 partial, 262 not in the default domain) still matches the ledger.

The 2026-12-22 rulings have nothing to act on here: outside the holds and the two no-c3-caller
bodies, no site is unapproved. None of them reopens an approved site either:
- The @param/function-pointer contract, lifecycle, private-header and aborted-wait rulings bound
  public-API arguments and call order. The approved arguments rest on internal callers' registers
  and on one global slot, not on a public-API argument.
- The review-78 rule (a caller's dereference before the call shows the argument non-NULL) applies
  to entry NULL tests. In scope it has no site to apply to (every unapproved site is held), and
  `ppRxFragmentProc` 0x66 is approved without it.
- The dead-writer ruling can only shrink a writer census. The one global-writer premise outside the
  holds is re-checked below, and it has no writer to remove.

## Re-checks of the approved sites

- **`ppTxPkt` 0x130** (kick == 1) and **`ppRxFragmentProc` 0x66** (dequeued frame non-NULL) are
  register-only arguments over the callers. Their slot readers were re-censused in
  [../refresh/slots.txt](../refresh/slots.txt). They have no global-writer or heap premise.
- **`ppTxPkt` 0x16c and 0x1b0 (M').** `ppMapTxQueue` returns 0 or 1, because `pm_tx_data_process`'s
  result byte is written only with the constants 0 and 1, or by the mesh TX callback in
  `esp_mesh_quick_funcs`+128 (`esp_mesh_pm_tx_data_process`, which stores only 0 or 1). The approved
  proof's writer census of that slot is a relocation and anchor scan
  ([libpp-gaps/PROOF-ppTxPkt.md](../../libpp-gaps/PROOF-ppTxPkt.md)), and the
  refresh did not re-run it.
  - **Re-run here** with the order-independent globflow over the 17 pinned archives and the C3 ROM
    rev0/rev3/rev101 ELFs, target `esp_mesh_quick_funcs:128-131`:
    [census-mqf128.txt](census-mqf128.txt).
  - It finds one STORE (`esp_mesh_quick_funcs_init` +0x168, offset 128) and one BULK
    (`esp_mesh_quick_funcs_deinit` +0xe, a 176-byte memset of the whole object to zero), and **no
    INDEXED row and no escape group**. These are exactly the two writers the proof names. The object
    is a 176-byte `.bss` symbol in `ieee80211_mesh_quick.o`.
  - Unlike the `g_pm` census (155 escape sites), nothing here needs an A-EXT argument, so M' stands
    with today's tool.
  - `order_sweep.py` (PYTHONHASHSEED 0-3, `--order-seed` 0-7, 12 runs): the rows are the same in
    every run, with 2 writer sites, 0 escape sites and no limits. The file is the union run's report.

## Files

| File | What |
|---|---|
| [census.json](census.json), [build_census.py](build_census.py) | the census and its generator |
| [census-mqf128.txt](census-mqf128.txt) | globflow rows for `esp_mesh_quick_funcs`+128..131 (function, offset, kind and range; no instruction text) |

## Commands

    # receipts and case edges (KEYS: the 14 libpp.a partial keys at the base commit; build host with
    # ESP-IDF v6.1.1 and the generated tables of oracle/README.md)
    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    # needs the untracked held list local/embargo/pp-sweep-held.json (from the coordinator)
    python3 -B evidence/c3-snowball-08/libpp/sweep2/build_census.py PC.json RC > census.json
    # LST: objdump -dr --no-show-raw-insn of the 17 archives, objdump -d of the 3 ROM ELFs
    # (../../libnet80211/globals/README.md)
    G=evidence/c3-snowball-08/libnet80211/globals
    python3 -B $G/order_sweep.py $G/globflow.py OUT/mqf128 --lst LST --idf $IDF_PATH \
      --archives $(awk -v i=$IDF_PATH '{print i"/"$2}' tools/c3-radio-archives.sha256) \
      --rom-elf ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev{0,3,101}_rom.elf \
      --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld --target esp_mesh_quick_funcs:128-131
    python3 -B $G/report.py OUT/mqf128-union.json
