<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libphy: post-screen sweep of the partial bodies' one-way sites (phy-sweep, 2026-12-22)

**Question.** After the libphy argument and pointer-field screens (`../../phy-argscreen/`,
`../../phy-ptrscreen/`) and the 2026-12-22 rulings, which one-way sites of the libphy.a `partial`
bodies can close, and what blocks the others? This is the libpp/libnet80211 sweep2 method
([../../libpp/sweep2/](../../libpp/sweep2/README.md)) applied to libphy.

**Scope.** At main 34bc2a2d, 15 libphy.a entries are `partial`, with 33 one-way sites between them.
None is a held name (claims-audit list) and none has a `strength_hold`. libcoexist.a has no
`partial` entry and librtc.a no ledger entry, so the sweep is libphy only.

**Inputs.**
- Grading: `tools/regress.py --keys` with `--case-edges` on a build host (nice 15, `ulimit -v`
  12 GB), with the libphy pools and generated tables of audit A-1222, at 34bc2a2d (before) and at
  c4d6a589 (after this lane's cases) and again at 69572025 (review 84 applied). 15/15 passed each time; before, every receipt's branch
  coverage equalled the ledger's.
- Approvals: `tools/infeasible_sites.json`. Rulings through COORDINATOR-NOTES 2026-12-22, in
  particular the override-image caller domain for eco3-bound bodies (none of the 15 is ROM-bound),
  the @param and function-pointer-field contracts and review 78's guarded-args rule (no site here
  is an entry NULL test), and the PHY-namespace and init-data rulings (phy_param contents are in
  domain as the loaders leave them).

## Outcome

[census.json](census.json) lists every site with its classes, the outcomes reached, the
beyond-domain label reasons and a note; [build_census.py](build_census.py) regenerates it and fails
on any unclassified site or any receipt whose branch coverage differs from the ledger's.

| Class | Sites | Bodies | What it means here |
|---|---:|---:|---|
| closed: case | 3 | 2 | `register_chipv7_phy` 0xa2; `ram2_rfpll_cap_correct` 0xc6, 0xd4 (below) |
| approved | 30 | 14 | 29 in [PROOF-constant-args.md](PROOF-constant-args.md) (review 84, [REVIEW-84.md](REVIEW-84.md)): the tested value is fixed by a constant argument; `set_rx_gain_cal_iq` 0x23e (review 65) |
| case debt | 0 | 0 | none left: both case-debt items were closed here |
| guarded-args (review 78) | 0 | 0 | no site is an entry NULL test |
| domain-excluded (ruling) | 0 | 0 | none |
| analysis debt | 0 | 0 | none |

**Ledger changes.** All 15 entries are strong; no libphy.a entry is partial.
- First pass (case-driven, `tools/ledger_sync.py`, receipts at c4d6a589): `register_chipv7_phy`
  10/11 partial → 11/11 strong; `ram2_rfpll_cap_correct` 12/16 → 14/16.
- After review 84 (regrade at 69572025, receipts re-recorded there): the 29 sites are in
  `tools/infeasible_sites.json`, and `ledger_sync` moves the other 14 entries partial → strong:
  `freq_get_i2c_data`, `freq_i2c_write_set`, `gen_rx_gain_table`, `get_power_atten`,
  `get_rfcal_rxiq_data`, `pbus_rx_dco_cal`, `phy_rfcal_data_sub`, `ram2_rfpll_cap_correct`,
  `rfcal_pwrctrl`, `rfcal_txcap`, `rxiq_get_mis`, `set_rx_gain_cal_dc`, `set_rx_gain_cal_iq`,
  `txdc_cal_init`. Branch coverage is unchanged by the review (the clamp model below keeps
  `ram2_rfpll_cap_correct` at 14/16). The README's libphy row is 243 strong, 0 partial, 668 / 716.

## The two case-debt items

**`ram2_rfpll_cap_correct` 0xc6 and 0xd4.** The only default-build caller passes use_saved = 1, and
with the saved-cap flag (phy_param+801) set retail leaves the trial loop at its first test, so the
loop's status arms run in domain only with the flag clear. The family cases put every status
sequence that reaches 0xc6's taken arm or 0xd4's not-taken arm on the flag set, so after screen (ii)
those arms were reached only by labelled cases. `oracle/rv32/phy_hook_cases/ram2_rfpll_cap_correct.py`
runs the family's sequences with use_saved = 1 and the flag clear (18 cases; 169 -> 187).
The caller clears the flag itself just before the call (`ram2_rfpll_cap_track` +0x54), so clear is
the normal entry state. After review 84, g_phyFuns slot 40 is modelled for this body as the ROM
clamp it is (rev3 `g_phyFuns_instance` word 10 is `rom_get_data_sat`: high above high, low below
low, else the value; not overridden by `phy_get_romfunc_addr`): `wave43_callbacks.CLAMP_MODEL_TARGETS`.
The hook cases no longer set slot-40 returns, one set of which lay outside what the clamp can return.

**For the family audit (review 84).** The wave43 family cases in `oracle/rv32/targets.py` (the
`ram2_rfpll_cap_correct` block, about line 2518) set constant slot-40 returns that are not coupled to
the clamp's input, and some are outside its range. For this body they are now unused (the model
replaces them). Other wave43/wave44 bodies that call slot 40 with constant returns, such as
`get_power_atten`, `rfcal_txcap` and `pbus_rx_dco_cal_1step_new` (its `lim` return), have the same
pattern and are not changed here. The family audit is in [../clamp/](../clamp/README.md) (phy-clamp):
the clamp model now applies to every target, and no body lost a site.

**`register_chipv7_phy` 0xa2.** Review 65 rejected the single-threaded proof with a schedule: an
application task's public `esp_phy_load_cal_and_init()` completes `register_chipv7_phy` (setting
phy_param+229) while the stack's activation is inside `register_chipv7_phy_init_param`, between the
two reads. Concurrency is in domain. The cases appended to
`oracle/rv32/phy_hook_cases/register_chipv7_phy.py` model it with a phy_hooks OUT entry that stores 1
into byte 229 during that call (4 cases; the stub screen labels them for their fill-valued `phy_get_rf_cal_version` result and runs each again as an in-domain twin, which reaches the arm: 178 -> 186 cases); the C matches retail on the arm. The verify.py
"not reached" exemption for 0xa2 is removed.
- The OUT hook is addressed from the init-data buffer argument to reach phy_param+229 and stands
  for the racing task's last store; the racing task's other phy_param stores are not modelled
  (fixture fill, unconstrained in domain). Review 84 accepted this, with a C mutant that drops the
  re-read rejected at the first witness.

## Files

| File | What |
|---|---|
| [census.json](census.json), [build_census.py](build_census.py) | the census and its generator |
| [PROOF-constant-args.md](PROOF-constant-args.md), [REVIEW-84.md](REVIEW-84.md) | 29 sites, classes F and B; approved by review 84 |
| [callsite_args.py](callsite_args.py), [callsite-args.out.txt](callsite-args.out.txt) | P2: the call-site constants, re-derived by a path walk over libphy.a (controls included) |
| [site_regs.py](site_regs.py), [site-regs.out.txt](site-regs.out.txt) | class F: dominance of the copy, no reaching rewrite, outcome (controls included) |

## Commands

    # KEYS: the 15 libphy.a partial keys at 34bc2a2d. Build host with ESP-IDF v6.1.1, the libphy pools
    # (oracle/regenerate-cases.py) and the generated tables of oracle/README.md.
    python3 -B tools/regress.py --keys KEYS -j 8 --receipts RC0 --case-edges CE0 --report R0.json   # tree 34bc2a2d
    python3 -B tools/regress.py --keys KEYS -j 8 --receipts RC --case-edges CE --report R.json      # tree 69572025 (first pass: c4d6a589)
    python3 -B tools/grade_reproduce.py R.json --raw-receipts RC --commit 69572025... --out S.json --date 2026-12-22 --write
    python3 -B tools/ledger_sync.py --without-evidence --apply R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B evidence/c3-snowball-08/libphy/sweep/build_census.py PC.json RC RC0 > census.json
    L=$IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a
    python3 -B evidence/c3-snowball-08/libphy/sweep/callsite_args.py $L
    python3 -B evidence/c3-snowball-08/libphy/sweep/site_regs.py $L
