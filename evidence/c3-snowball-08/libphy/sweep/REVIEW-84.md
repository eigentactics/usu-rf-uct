<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 84: PROOF-constant-args (classes F and B) and the two case-debt closures (claude/phy-sweep 043a78d0)

Reviewer: independent Claude subagent, coordinator-run, read-only on the repo (work directory
`~/scratch/review-84/`). Every conclusion was re-derived with the reviewer's own tools; the lane's
checkers were only re-run and mutated. This file paraphrases the verdict (no retail instruction text).

| Item | Verdict |
|---|---|
| PROOF-constant-args.md, class F (22 sites) | **APPROVE** (non-blocking checker fixes) |
| PROOF-constant-args.md, class B (7 sites) | **APPROVE** |
| `register_chipv7_phy` 0xa2 race witness (4 cases and their 4 in-domain twins) | **APPROVE** |
| `ram2_rfpll_cap_correct` cases (use_saved 1, +801 clear) | **APPROVE the 0xc6/0xd4 closure**; changes (non-blocking) to the case set |

## Constant-argument proof

- **P1, callers.** All 17 pinned archives match `sdk/c3-radio-archives.sha256`. The reviewer dumped
  every relocation of every member. Every reference to the 14 bodies, to the pass-through callers and
  to their sections is a call relocation; nothing takes an address. The call sites equal the proof's
  table. The only other callers are in librftest.a (CERT_TEST, default n). A section-relative
  cross-reference found nothing else. No C3 ROM linker script (eco3 or eco7) binds any of the names,
  and no ESP-IDF source names them for C3.
- **P2, values.** A forward abstract interpretation over each whole caller (constant sets or
  symbolic incoming arguments, joined to a fixpoint, a/t/ra clobbered at calls, unknown indirect jumps
  to every label) gives every value in the proof, including both pass-throughs. The pairing of
  `set_rx_gain_param`'s two paths, (a0, a2) = (1, 1) and (0, 3), was read off the two blocks by hand.
  Its controls come out unknown.
- **Class F.** A symbolic check starting each body with its arguments unknown, with the site's
  excluded edge removed, requires the tested register to hold exactly the incoming argument at the
  site. All 22 hold, and the branch outcome at the P2 constant equals the reached successor for all
  22. A loop-index control fails as expected, and a mutant that clobbers the argument before its copy
  is caught.
- **Class B, by hand.**
  - `freq_get_i2c_data` 0xec: the loop body is entered only from the loop test. The count slot is
    stored once (10). The jump-table targets do not include the site's block. Index at most 9.
  - `freq_i2c_write_set` 0xd4/0x152/0x300: the indices are bytes bounded by a7 = 10, which is never
    written. The comparands (1, 8, 1) are not written inside their loops.
  - `rfcal_pwrctrl` 0x82: a single iteration with the index equal to a2 - 1 = 0.
  - `rfcal_pwrctrl` 0x9e: the step's writers enumerated. With the error clamped to [-24, 24], exact
    16- and 8-bit arithmetic gives the negated step within [-18, 18].
  - `set_rx_gain_cal_dc` 0x110 (and the "index 2 needs a2 = 3" fact behind 0x15e): the index changes
    only by its increment, and the bound slot is stored once. The frame pointers handed to callees, and
    the callee stores through them, never reach the slot.
- **The lane's checkers.** Re-running both gives identical rows; the committed site-regs output had one
  stale control line. Mutants: M3 (a call-site constant turned into a load) is caught by
  `callsite_args.py`, and M2 (the tested register written in the loop) by `site_regs.py`. **M1 (the
  argument clobbered just before its copy) was not caught.** D checked only that the copy dominates the
  site. The real code is unaffected (the reviewer's own check covers it).
- **Requested, non-blocking:**
  - an "argument intact at the copy, copy on no cycle" check, with M1 kept as a control, and the
    output regenerated;
  - fix the `callsite_args.py` docstring, which said the walk stops at branch targets although it
    follows every predecessor;
  - make `preds()` fail closed on jump-table predecessors (sound today, since no checked caller has
    one);
  - "13 bodies" should read 14.

## `register_chipv7_phy` 0xa2

- Up to the site, the body consumes only its arguments, one store, stub calls and the two reads of
  byte 229. Review 65's schedule produces exactly "clear at the first read, set at the second". The
  reviewer re-checked that `esp_phy_load_cal_and_init` in v6.1.1 is public, takes no lock and always
  passes non-NULL init and calibration data. The witness's modes 0, 1 and 2 are all reachable
  (default, deep-sleep reset, NVS load failure).
- Using the OUT hook is fine as a fixture mechanism: one byte, value 1, at phy_param+229, on the
  single call.
- After the arm, the path is the same one the accepted flag-set-at-entry cases take. Fixture fill in
  the other bytes is acceptable, as the README says.
- **Mutation control:** a C mutant that drops the re-read is rejected at the first witness (case 88):
  call trace and three arena bytes differ. The in-domain twins also catch it.

## `ram2_rfpll_cap_correct`

- use_saved = 1 is the only default-build value. +801 clear is in domain on stronger grounds than
  first given: the only caller clears byte 801 itself at `ram2_rfpll_cap_track` +0x54, just before the
  call. Cite it.
- g_phyFuns slot 40 is a clamp(value, high, low), from its libphy call sites. Some of the new cases
  returned a value outside [0, 511] (the ci = 1 cap pair), and the ci = 0 returns were not coupled to
  the input. The ci = 2 cases are consistent.
- **The closure stands** on consistent cases (98 for 0xc6, 107 for 0xd4).
- **Changes (non-blocking):** drop or label the ci = 1 cases, preferably model slot 40 as the clamp,
  and flag the same inherited pattern in the family cases (`targets.py`) for a family audit.

## Applied (phy-sweep, after the review)

- The 29 sites are in `tools/infeasible_sites.json` (reviewer: independent Claude reviewer
  (coordinator-run), infeasible-review-84, 2026-12-22).
- `site_regs.py` gained check I (argument intact at the copy, copy on no cycle), with M1 and M2 as
  controls.
- `callsite_args.py`: docstring fixed; jump-table predecessors fail closed, with a switch-target
  control.
- The proof's body count is fixed.
- slot 40 is modelled as the ROM clamp for `ram2_rfpll_cap_correct`, confirmed from the rev3 ROM: word
  10 of `g_phyFuns_instance` is `rom_get_data_sat`, which returns high above high, low below low,
  else the value, and `phy_get_romfunc_addr` does not override it (`wave43_callbacks.CLAMP_MODEL_TARGETS`).
  The hook cases no longer set a slot-40 return. The regrade keeps 0xc6/0xd4 two-way.
- The +0x54 store is cited.
