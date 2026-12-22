<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222, libphy: the stub/argument domain screen (2026-12-22)

Audit A-1222 (WRONG #2) found that no `set_rx_sense` case was in the default domain: the fixture fed
`read_hw_noisefloor` results such as 2149 and 4,200,320 and arguments such as 0, 50 and 128, and
`phy_stub_callers.json` had no entry for the body, so `targets._phy_stub_domain` never looked. The cause
was general: the 2026-12-19 libphy stub audit screened only callees with an exact result set, and
`read_hw_noisefloor`'s set carries a computation marker (`srai`).

## What changed (oracle commit 33b29418)

- **Range-valued results** (`oracle/rv32/phy_stub_returns.py`). A marker whose operation bounds its output
  whatever its input (`srai`/`srli` by k, `zext.b/h`, `lb/lbu/lh/lhu`, `andi` with a non-negative mask,
  `ori` with a negative mask) gives a sound interval. `STUB_RANGES` holds the union of those intervals for
  the 21 stubbed callees whose result some libphy caller reads (`a0use.json`) and whose set is not exact but
  bounded; the test regenerates it from `libphy-stubs/retsets.json`. `HAND_RANGES` tightens one:
  `read_hw_noisefloor` is exactly [-1024, -1] (`PROOF-set_rx_sense-domain.md`, premise 2; checked by
  `srx_domain.py`). `get_power_db` in `rfcal_pwrctrl` comes from a sequence model and is not range-screened.
  The C3 default (REV_MIN 3) links the libphy definitions of all 21; three of them would bind to ROM only
  with REV_MIN ≥ 101.
- **Argument domain** (`ARG_DOMAIN`): `set_rx_sense` a0 ∈ [-99, -65], the values `reset_cs_thres` and
  `update_cs_thres` can pass (`g_dynamic_cs` +0/+1 never written; anchor-aware census in the proof,
  premise 1). The librftest caller is `CONFIG_ESP_PHY_ENABLE_CERT_TEST` only (default n).
- **Screen** (`targets._phy_stub_domain`): a case whose stub hands back an out-of-range word, or whose
  argument is outside the domain, is labelled beyond domain and gets a twin. The value the stub hands back
  is now read where it really comes from: a `phy_hooks` RET or RUNS sequence when the case has one,
  otherwise the RET_MAP slot (this also applies to the exact sets). A twin keeps the bits the bounding
  operation keeps (low k bits for `srli`/zero-extension, sign-extended for `srai`, high bits set for the
  `ori`-style [-2^k, -1]); an argument twin takes the nearest in-domain value.
- **In-domain cases** (`DOMAIN_CASES`): 12 explicit `set_rx_sense` cases (argument, noise floor) covering
  every outcome a default-build call can take, appended after the twins.
- **Callers table**: `phy_stub_callers.json` is regenerated from `a0use.json` for every wave43/wave44 body
  and every screened callee: 37 bodies (was 10); the test checks it is complete. The only exact-set
  callers already listed were complete; the 27 new rows are range callees.
- **Pool pin**: `case-manifest.json` pins `phy_cases/set_rx_sense.json` at `--iters 5144 --seconds 7200
  --require-iteration-bound` (last gain at iteration 5143). Regenerated twice (unpinned stale stop at 13,146
  and pinned): same sha256 `4dd08a3a…cb50`.

## Controls

`tools/test_phy_stub_domain.py` (stdlib part in tier 1; the unicorn part through `uv`, as in
test_w5x_stub_domain):
- the range table equals what the retail markers give; hand ranges lie inside it; operation bounds for
  known markers, and unbounded mutants (`or`, `sub`, `ori` with a positive mask, `andi` with a negative
  mask, loads, ENTRY, INDIRECT) stay open;
- the callers table is complete (and lists set_rx_sense → read_hw_noisefloor);
- twins are in range for every table range and keep the read bits;
- set_rx_sense: noise floor 2149 is labelled with an in-range twin; arguments 0, 1, 128, -1, -100, -64 and
  0x7fffffff are labelled with in-domain twins; (-99, -1024), (-65, -1), (-80, -300) are not labelled; a
  hook RET sequence [-5, 3000] is labelled on the 3000;
- **negative controls**: with the range removed (the pre-fix state) the 2149 case goes through unlabelled;
  with the argument domain removed the argument-0 case goes through unlabelled.

## Regrade (maldoror, at 33b29418; pools regenerated from the manifest)

All 293 libphy bodies pass. The 37 screened bodies were graded before (main 4014be75) and after:
21 gained labelled cases and twins (15 to 43 labels each); only `set_rx_sense` changed coverage.

| key | before | after |
|---|---|---|
| set_rx_sense | whole, 18/20, strong | whole, 10/20, partial |

The other 292 libphy bodies grade equal to the ledger. The 37 receipts are re-recorded at 33b29418
(`tools/grade_reproduce.py`, dated 2026-12-22). `rfcal_txcap`'s arms at 0xe4/0xec, which a nearest-value
twin lost, are kept by the bit-keeping twin (`get_tone_sar_dout` results ≥ 0x8000 are in its range).

## For review

- `PROOF-set_rx_sense-domain.md`: 8 sites (0x3a, 0x5a, 0x78, 0xb4, 0x19e, 0x1c8, 0x202, 0x22a) one-way in
  the default domain, by hand and by exhaustive retail runs (`srx_domain.py`, output `srx_domain.json`).

## Debt found, not applied: libphy argument screen (screen ii)

`phy_caller_args.py` (output `phy_caller_args.json`) runs the libmesh screen (ii) call-site analysis
(`tools/mesh_caller_args.py`) for libphy bodies over the Wi-Fi, PHY and BT-controller archives, with
librftest/libbttestmode call sites set apart (CERT_TEST only). 246 libphy bodies: 95 unconstrained
(public, named in ESP-IDF source, address-taken, or no default-build caller); 47 have argument registers
that every default-build caller sets to constants. `arg-screen-candidates.json` crosses that with the
cases: for 42 of them some constrained register lies within the catalog arity, and in 26 (all strong) the
branch sites reached both ways drop when only cases whose arguments match a real caller are kept (for
example `pbus_rx_dco_cal`, `rfcal_pwrctrl`, `rfcal_txcap`, `set_rx_gain_cal_dc`, `set_rx_gain_cal_iq`,
`gen_rx_gain_table`: every case passes arguments no default-build caller passes). This is an upper bound:
the catalog arity, not register liveness, says which registers count, and caller-constant twins would
recover the arms that do not depend on the argument. A libphy screen (ii) on the libmesh model
(conservative liveness, per-call-site tuples, twins) is needed before these bodies' strength can be
trusted; it is not applied here. The libcoexist archive is not in the call-site scan (`esp_coex`); it
should be added when the screen is built.
