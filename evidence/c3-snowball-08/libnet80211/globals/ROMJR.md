<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ROM `jr` tail calls in globflow.py and romflow.py: the fix and its impact (romjr, 2026-12-22)

## The gap

A ROM `jr rX` that is not `jr ra` is one of two things:
- a switch through a local jump table;
- a tail call through a register, e.g. `lw t1,228(a5); jr t1` through an OS-adapter slot.

Both tools treated every such `jr` as an intra-function jump and reported nothing:
- globflow.py followed it to every instruction of the function and recorded only an informational
  `rom_jr` entry;
- ptapply/romflow.py ended the path there. So it reported no call row for a tail call, and it never
  analysed the cases behind a switch.

A target-derived address in a0-a7 at a slot tail call was therefore never an escape row. The
gpm-close lane found this through 15 g_pm sites (libpp/refresh/ADDENDUM-gpm-escapes.md, item 4b).

## The fix

- **[romjr.py](romjr.py)** classifies each non-return ROM `jr`. It is a *table* only on positive
  evidence:
  - the walk back must read `jr R <- lw R,K(B) <- add B,X,Y <- X or Y a lui/addi/mv constant C`;
  - the ROM word at C+K must lie inside the function. The targets are the consecutive in-function
    words from there.

  Everything else is a *tail* call. That fails closed: a switch the walk misses becomes a reported
  escape, not a hidden one. Over the whole C3 ROM, rev3 has 30 tables and 550 tail `jr`s (rev0 30/535,
  rev101 31/551). The tail class consists of:
  - 516 `jr` through a word loaded from a loaded pointer (slots);
  - 6 through an indexed handler table whose entries lie outside the function;
  - libgcc millicode returns and a few `mv`/`li` targets.
- **globflow.py:** a non-table ROM `jr` now also gets what a flash indirect tail call gets:
  - an ESC_IND row `jr rX (rom tail) aN` per target-derived a0-a7;
  - the frame escape;
  - a0 as the return value.

  The intra-function successors are kept as before, so classification can cost precision but not
  soundness.
- **romflow.py** takes an optional `--elf ROM_ELF` (after main's optional fourth argument, the pointer cell):
  - a proven table continues at its targets (before, the cases were unreached);
  - a tail call gets a call row `tail jr rX with g_ic in ...` and ends the path;
  - without the ELF, no `jr` is a proven table, so each is reported as a tail call and its path also
    continues at every instruction.
- **Mutant:** `ROMJR_MUTANT=1` classifies every `jr` as a table, which is the old behaviour.

## Controls

- **`ptapply/controls/run-romjr.sh`, synthetic** ([romjr-control.s](../ptapply/controls/romjr-control.s)):
  - a slot tail call with g_ic in a0 gives the row;
  - a store behind an unproven switch is found;
  - a tail call with g_ic only in a register overwritten before the `jr` gives no row;
  - the mutant loses both positives.
- **`ptapply/controls/run-romjr.sh`, real rev3:**
  - ppTask's signal switch is a table with 30 targets (negative: it stays a switch);
  - `pm_disable_dream_timer`'s `jr t1` through slot 228 is a tail call (positive);
  - the mutant flips it.
- **globflow, real:** the census-gpm scope-A run (17 archives + 3 ROM ELFs, targets g_pm:11-11 and
  g_pm:15-15) has 15 `(rom tail)` sites with the fix, 0 under the mutant, and 0 with main's
  globflow. The mutant run's rows equal main's exactly (333 = 333, no difference).
- **Unchanged:** `run-romflow.sh` (review 68's controls) still passes with the fixed romflow.

## Impact: every tracked census that analyses ROM bodies

Method: main's tool against the fixed tool, same inputs. Default worklist order for globflow (its
escape sites are order-independent); all three ROM revisions for romflow.

| Census / result | ROM bodies analysed? | Old vs fixed | New rows | Changes an approved conclusion? |
|---|---|---|---|---|
| globals/census-gic.txt, census-nvs.txt (scope N) | no: libnet80211.a + ROM ld names only, no `--rom-elf`, so the changed branch (`if rom:`) never runs | identical by construction | none | no |
| proofs2/census-p2.txt (scope N) | no (as above) | identical by construction | none | no |
| refresh/census-gic16.txt, census-gic628.txt; ptapply/census-gic16.txt (scope N) | no (as above) | identical by construction | none | no |
| pointsto/stack/census-s_wifi_nvs.txt (scope N) | no (as above) | identical by construction | none | no |
| audit-a1222-full/libespnow/census-gchm.txt (espnow-res/espnow-ranges, not on main yet) | no: libnet80211.a + libespnow.a + ROM ld names | identical by construction | none | no |
| sweep2/census-gic20, -gic572, -gic628 (libnet80211.a + ROM rev3/rev101; the README's run, all 5 targets) | yes | re-run: 674 = 674 rows, no difference | none | no |
| census-nvs targets, scope A (rerun-20261222/sweeps.txt row) | yes | re-run: 312 = 312 rows, no difference | none | no |
| libpp/refresh/census-gpm.txt (scope A) | yes | re-run: +15 ROM tail-call sites (the 15 that gpm-close already classed), +1 flash site `pm_check_state` 0x50 (a0 = g_pm+260.. at slot 400 `_coex_status_get(void)`: not-passed; it appears because a ROM tail now returns a0), and flash escape offsets widened (sites unchanged) | 16 sites | no: all settled in the gpm-close addendum's classes (re-run below); reviews 43/46 are already on hold for that addendum |
| ptapply/rom-gic16.txt (romflow, g_ic+16..19 and +113..119), ESCAPES-rom.md's ROM rows, review 68's approved ROM parts (PROOF-mbn-gic16, PROOF-wcp-gic116, PROOF-esc-crypto_encap) | yes | re-run, rev0/rev3/rev101: byte-identical output | none | no |
| romflow at the other cited ranges: g_ic+572..575 (REVIEW-71), +582..583 (controls), +628..631 and +444..447 (pointsto/stack README) | yes | re-run, all three revisions: byte-identical output | none | no |
| romflow with cell 0x3fcdf864 (g_chm; audit-a1222-full/libespnow PROOF-mt_get_peer_info-0x8's ROM part, ranges 0..591 and 16..19) | yes | re-run, all three revisions: byte-identical (only `chm_is_at_home_channel` derives the object; no `jr` with it) | none | no |

Why romflow does not change: the g_ic-deriving ROM functions (18 in rev3) contain three non-return
`jr`s, all tail calls (`ampdu_dispatch` ×2, `wifi_rf_phy_disable`). At none of them is a g_ic-derived
value in a0-a7, and none of those functions has a jump table.

**Not covered here** (other tools, not changed by this fix): review 56's `taint56.py`/`romref56.py`
(sweep2 ROM slot readers), the snowball-07 reviewer copies of an older `romflow.py` (lemma-Q),
`libpp/hal-tsf-desk`'s rom-census, `libmesh-p39`'s p39flow, and `audit-a1222-full/libespnow/txcbflow.py` (which already reports a `jr` through loaded words as a tail row, line ~176). Whether they handle ROM `jr` the same
way needs a separate check. The points-to tool (`pointsto/ptsto.py`) already has its own split: a
`jr` right after `lw rX,0(rY)` that follows an `add` is a switch, and anything else is an indirect tail
call (ptsto.py around lines 280 and 1830). Unlike romjr.py, it does not check the table word against the
function's range.

## Reproduce

    # listings: objdump -dr --no-show-raw-insn (archives), objdump -d --no-show-raw-insn (ROM ELFs)
    ptapply/controls/run-romjr.sh ROM_LISTING_DIR ROM_ELF_DIR
    ptapply/controls/run-romflow.sh ROM_LISTING_DIR
    python3 -I globals/romjr.py esp32c3_rev3_rom.elf rom_rev3.s | tail -1          # class counts
    for r in rev0 rev3 rev101; do for rg in "16 19" "113 119" "572 575" "582 583" "628 631" "444 447"; do
      python3 -B ptapply/romflow.py rom_$r.s $rg --elf esp32c3_${r}_rom.elf; done; done    # vs main's romflow.py
    # and with the g_chm cell: romflow.py rom_$r.s 0 591 3fcdf864 --elf ... (and 16 19 3fcdf864)
    # globflow, main's vs fixed (and ROMJR_MUTANT=1), each census's own scope and targets:
    #   sweep2: --archives libnet80211.a --rom-elf rev3 rev101 --rom-ld rom.ld rom.eco3.ld
    #           --target g_ic:20-23 g_ic:580-583 g_ic:628-631 g_ic:572-575 g_ic:116-119
    #   gpm:    17 archives, --rom-elf rev0 rev3 rev101, --rom-ld ld/*.ld, --target g_pm:11-11 g_pm:15-15
    #   nvs A:  as gpm, --target s_wifi_nvs:1480-1483 s_wifi_nvs:1011-1011 s_wifi_nvs:1028-1039 g_wifi_nvs:0-3
