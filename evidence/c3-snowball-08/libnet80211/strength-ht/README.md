<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 `ieee80211_ht.o`: census of the one-way sites of the 27 `partial` bodies

Lane: strength-ht (libnet80211 fan-out), 2026-12-20, from main `bd890504`.

## How the census was made

- **Sources.** Three were checked:
  - the ledger `branch_coverage`;
  - `oracle/rv32/verify.py`'s `assert_hangs` exemption table;
  - `tools/infeasible_sites.json`, which has no libnet80211 entries.
- **Regrade.** `tools/regress.py --case-edges` was run on these 27 keys in a fresh clone after
  tier 1+2 passed. All 27 pass; the per-body counts are in `regrade-before.json`. For every body,
  total minus two-way equals the number of exemption-table sites, so the exemption table is the
  complete list of one-way sites.
- **Cases.** None was added. Every one-way site is either:
  - the NULL or out-of-range arm of an assert that ends in `wifi_log` then `j .`; or
  - one of two sites that the regrade reaches one way because of how the code is built (0xbc and
    0x172 below).

  None is a fixture gap that an in-domain argument, global or stub value could close. A hang-outcome
  case would need the arm to be reachable in domain, and for none of them is that established.

## Classes

- **P-guard.** Every entry is a direct call passing a guarded non-NULL register:
  [PROOF-ht-guarded-args.md](PROOF-ht-guarded-args.md). Submitted for review.
- **P-dispatch.** Entered only through `ieee80211_send_action`'s `a0`-guarded `jr`:
  [PROOF-ht-send-action-dispatch.md](PROOF-ht-send-action-dispatch.md). Submitted for review.
- **held (private); see coordinator.** The body is on the BA receive or parse path (embargo area), or
  the site depends on a private lead. No case or proof work was done.
- **open-ROM.** The body is ROM-bound, or its address is stored by `net80211_funcs_init` into the
  `net80211_funcs` table that the mask ROM calls through. A proof needs the ROM callers (rev0/3/101)
  under the ROM-override caller set (ruling 2026-12-18). Not attempted.
- **open-field.** The test is on a pointer loaded from a heap object at offset 0 (the node's or vap's
  back pointer). A proof needs an anchor- and addend-aware writer set for that field. Not attempted.
- **open-loop/writer.**
  - setup_htrates 0xbc: the arm is never taken within one call, because each call clears the
    counter and accepts at most 77 indices (0..76). A concurrent second writer on the same node
    could add to it, though. A proof needs a node-field writer lemma plus the task context of the
    callers.
  - ht_attach 0x172: the bit is set at 0x8c and later only ORed in or kept by the 0xf6ffffff mask.
    Other writers of +324 found by an offset scan of libnet80211:
    - zero stores in `ieee80211_ifattach` (0xb0, 0xd4) and `ieee80211_ht_deattach` (0x36);
    - read-modify-write stores in `wl_cnx.o` `ieee80211_max_bandwidth_negotiation_process` (0x7a,
      0xe8), not yet classified. A proof must exclude them running concurrently with
    `ht_attach` on the same vap.

  Neither is submitted.
- **open-caller.** At least one caller passes an unguarded value; the verdict lines are in
  `guardnn/`. Not attempted.

## Census

| Body | Sites (one-way) | Class |
|---|---|---|
| `ieee80211_setup_basic_htrates` | 0x0 | P-guard |
| `ieee80211_add_htcap` | 0x0 | P-guard (chained through `ieee80211_beacon_construct` a3) |
| `ieee80211_add_htinfo` | 0x0 | P-guard (same chain) |
| `ieee80211_add_htinfo_vendor` | 0x0 | P-guard |
| `ieee80211_ht_deattach` | 0x4 | P-guard |
| `ieee80211_ht_node_init` | 0x8 | P-guard |
| `ht_send_action_ba_addba` | 0xc | P-dispatch |
| `ht_send_action_ba_delba` | 0xc | P-dispatch |
| `ieee80211_setup_htrates` | 0xe; 0x16; 0xbc | 0xe P-guard; 0x16 open-field; 0xbc open-loop/writer |
| `ieee80211_ht_attach` | 0x4c; 0x172 | 0x4c P-guard; 0x172 open-loop/writer |
| `ieee80211_add_htcap_body` | 0xa; 0x10 | 0xa P-guard; 0x10 open-field |
| `ieee80211_add_htinfo_body` | 0xa; 0x12 | 0xa P-guard; 0x12 open-field |
| `ieee80211_ht_updateparams` | 0x1a; 0x22 | held (private): 0x1a's unguarded caller is `cnx_update_bss_more` from the scan beacon parser; 0x22 open-field |
| `ieee80211_parse_htcap` | 0xc; 0xe | open-caller (`ieee80211_ht_updatehtcap` a0/a1 and `ieee80211_ht_updateparams` a1 unguarded) |
| `ieee80211_update_channel` | 0xf4 | open-caller (channel byte outside 1..14; needs analysis of where the channel value comes from at each caller) |
| `ieee80211_ampdu_request` | 0x16 | open-ROM (address in `net80211_funcs`; also called from `.wifi0iram.20`) |
| `ieee80211_ampdu_reorder` | 0x18; 0x1c | open-ROM (address in `net80211_funcs`; also called from `.wifirxiram.55`) |
| `ieee80211_ampdu_start_age_timer` | 0x18 | open-ROM (ROM-bound; `g_ic`+584 state) |
| `ampdu_dispatch` | 0x0; 0x6 | open-ROM (ROM-bound, in `net80211_funcs`) |
| `ampdu_dispatch_as_many_as_possible` | 0xa; 0x12 | open-ROM |
| `ampdu_dispatch_all` | 0xa; 0x12 | open-ROM |
| `ampdu_dispatch_upto` | 0x18; 0x1c | open-ROM |
| `ht_recv_action_ba_addba_request` | 0x22 | held (private); see coordinator |
| `ht_recv_action_ba_delba` | 0xa | held (private); see coordinator |
| `ieee80211_recv_bar` | 0x0; 0x2 | held (private); see coordinator |
| `ampdu_rx_start.constprop.0` | 0x24 | held (private); see coordinator |
| `ampdu_alloc_rx_ba_index` | 0x0 | held (private); see coordinator (only caller is `ampdu_rx_start`) |

If both proofs are approved:
- 8 bodies become `strong` through `tools/ledger_sync.py`;
- 4 bodies (`setup_htrates`, `ht_attach`, `add_htcap_body`, `add_htinfo_body`) gain reviewed sites
  but stay `partial`.

No ledger entry changes before review.

## Tools

`guardnn/` holds the evidence tools:
- `guardnn.py` checks one call site;
- `callers.py` runs the relocation census and checks every call site;
- `results.sh` regenerates `results.txt`;
- `controls/` holds 10 assembled controls with their expected verdicts;
- `rd.py` is an unmodified copy of review 05's reaching-definitions module, as shipped in
  `../../infeasible-review-16/argaddr_verify/`.

Usage is in each file's docstring. Retail disassembly is not committed; the proofs give the
`objdump` commands.
