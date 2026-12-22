<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 65: two libphy infeasible-site proofs (2026-12-21)

An independent Claude reviewer re-checked two one-way branch sites in libphy.a (sha256
`65d3591a…202f`) that `tools/infeasible_sites.json` listed as infeasible since 2026-12-03.

| Ledger key | Site | Verdict | Result |
|---|---|---|---|
| `register_chipv7_phy` | 0xa2 | rejected | proof withdrawn; `evidence_strength` back to `partial` |
| `set_rx_gain_cal_iq` | 0x23e | approved | proof re-reviewed from the retail object: [PROOF-set_rx_gain_cal_iq-0x23e.md](PROOF-set_rx_gain_cal_iq-0x23e.md) |

## `register_chipv7_phy` 0xa2: rejected

The site re-reads the "registered" byte of `phy_param` (offset 229) right after the call to
`register_chipv7_phy_init_param`. An earlier read in the same activation already found the byte
clear, and the uncovered arm needs it to be non-zero at the re-read.

The single-threaded part of the original argument holds, and the reviewer re-verified it:

- the callee between the two reads is a leaf, and it does not store to offset 229;
- an anchor- and addend-aware store census over every object that references `phy_param`
  (libphy, librftest, libbtbb, libbttestmode) and over both C3 ROM revisions finds only one
  non-zero writer of byte 229. That writer is `register_chipv7_phy`'s own store at the end of
  the body. The other covering stores write zero, or they sit on an arm with no caller. A planted
  control showed that the census catches stores through offset bases and addend forms, which a
  plain text grep misses.

The argument fails on concurrency. It relied on "ESP-IDF calls this body only under
`s_phy_access_lock`". That lock is taken by `esp_phy_enable()`, though, not by
`esp_phy_load_cal_and_init()`, which reaches this body. `esp_phy_load_cal_and_init()` is
declared in the public header `esp_phy_init.h`, appears in the C3 API reference, takes no lock
itself, and, unlike its neighbours in that header, carries no "users should not call this API"
note. Concurrency races are in domain, and a proof may not rest on an undocumented usage
convention (COORDINATOR-NOTES, 2026-12-18).

Counterexample schedule on the single-core C3:

1. Task A starts Wi-Fi. The stack's `esp_phy_enable()` takes the lock and calls
   `esp_phy_load_cal_and_init()`, which enters `register_chipv7_phy`. A finds the flag clear and
   calls the init-param helper.
2. A is preempted inside that window. Application task B, at a higher priority or time-sliced
   at the same one, calls the public `esp_phy_load_cal_and_init()`. B takes no lock, runs
   `register_chipv7_phy` to completion and sets the flag.
3. A resumes. The re-read sees the flag set, and the branch at 0xa2 takes its uncovered arm.

The librftest certification entry points that call the body without the lock are a second route,
if those APIs count.

**What could restore the site:** a case that reaches the arm. Or a coordinator ruling that
application calls to `esp_phy_load_cal_and_init()` concurrent with the stack's own PHY enable
are out of domain, together with closure of the census's 76 unclosed call-argument escapes, or an
argument that every other writer of `phy_param` runs under the same exclusion.

Changes made for this verdict:

- the `register_chipv7_phy` entry was removed from `tools/infeasible_sites.json`;
- the `assert_hangs` entry in `oracle/rv32/verify.py` now records the site as one-way and not
  reached, with the proof rejected, instead of infeasible. The entry stays because the RV32
  oracle rejects a body that has any unexcused one-way site. Removing it would turn the body
  `unverified` rather than `partial`. This matches the table's other "not reached" entries:
  strength comes only from `tools/infeasible_sites.json`;
- the fixture docstring (`oracle/rv32/phy_hook_cases/register_chipv7_phy.py`) was corrected
  to match;
- the body was regraded with `tools/regress.py` (accepted, branches 10/11, one-way 0xa2),
  and `tools/ledger_sync.py` was applied. Only `register_chipv7_phy` changed:
  `evidence_strength` went from `strong` to `partial`, and its `infeasible_sites` was dropped.
  Its coverage (`whole`, from its reach receipt) is unaffected.

## `set_rx_gain_cal_iq` 0x23e: approved

The reviewer re-derived the bound from the retail object: attenuation is at most 44 at the
clamp test against 120. A path-exploring checker confirmed it,
[`tools/iqexplore.py`](tools/iqexplore.py), together with two byte-patch mutants that make the
clamp reachable ([`control/iqexplore.txt`](control/iqexplore.txt)). The infeasible-site entry
now cites the proof file and names this review as its reviewer.
