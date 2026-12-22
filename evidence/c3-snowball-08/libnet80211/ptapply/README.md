<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211: same-task and slot-content debt closed with the points-to contexts (pt-apply, 2026-12-21)

Lane claude/pt-apply. Input: the pt-channels tool (`../pointsto/`, merged at b706480a) and its full
run D on a build host (libnet80211 + libpp, `--channels --entry-list --contexts-out --slots-out`), plus
the globals census tool (`../globals/globflow.py`). Nothing here changes the ledger or
`tools/infeasible_sites.json`; every PROOF file is for independent review.

## Outcomes

**2026-12-22, after the globflow order fix (claude/pp-refresh 397ec7fd):** census-gic16.txt is regenerated
with the order-independent tool (union of 12 orders). Its 6 new escape sites (5 ESC_MEM, the `wifi_log`
frame escape) are classed in [ESCAPES-rom.md](ESCAPES-rom.md); PROOF-mbn-gic16, PROOF-esc-crypto_encap and
PROOF-wcp-gic116 §4 cite them. These changes go back to review 68 before the infeasible-site entries merge.

Infeasible review 68 ([REVIEW-68.md](REVIEW-68.md)): first pass CHANGES on all three proofs, second
pass (on 446c1313) APPROVE for all three and for ESCAPES-rom.md; premise E of PROOF-wcp-gic116 judged
closed.

| Site(s) | Field | Outcome | File |
|---|---|---|---|
| ESCAPES-gic row `free_bss_info` 0x54 | `g_ic` (any offset) | **approved** (class F): `_free` writes only heap memory or aborts on a static pointer; W-FREE-INVALID, W-HEAP | [PROOF-esc-free.md](PROOF-esc-free.md) |
| ESCAPES-gic row `ieee80211_crypto_encap` (ROM rev3 body; flash 0x72 discarded) | `g_ic` (any target outside +572..579) | **approved** (class W) on the decap row's premise C | [PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md) |
| ROM-originated and libespnow escape rows | `g_ic` | **approved**: all classed (NL, NS, T, R, TQ) | [ESCAPES-rom.md](ESCAPES-rom.md) |
| `ieee80211_max_bandwidth_negotiation_process` 0x86, 0xa6, 0xc6, 0xd0, 0xf4, 0x10a, 0x12c, 0x142, 0x154 | `g_ic`+16 | **infeasible** (`tools/infeasible_sites.json`); the body is now strong (14/23 with 9 infeasible) | [PROOF-mbn-gic16.md](PROOF-mbn-gic16.md) |
| `wifi_connect_process` 0xfc | `g_ic`+116 | **infeasible**: premise E closed; the body stays partial for its other one-way sites | [../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md) |

The two escape rows are re-anchored in [../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md)
(classes F and W). One held draft uses the same escape rows; held (private); see coordinator.

The heap-field sites (`ieee80211_auth_construct` 0x118, `ieee80211_ht_attach` 0x172,
`ieee80211_mgmt_output` 0x24e) have their window analysis in [WINDOWS-vap.md](WINDOWS-vap.md): the
nested part is closed for 0x118 and (with one aliasing premise) 0x172, and open for 0x24e. Their
other-context part needs the converged `--channels` contexts, which were not written when this lane
worked (run D still iterating); they stay analysis debt.

## Tools here

- [ctxjoin.py](ctxjoin.py): joins a `ptsto.py --channels` writer census (WRITE/GWRITE lines) with its
  `--contexts-out` JSON; prints only names, offsets and context sets.
- [rootclass.py](rootclass.py): union of the direct-call roots of a function list, by PROOF-started §C
  class (uses `../proofs2/cg.py`).
- [romflow.py](romflow.py): flow-sensitive ROM `g_ic` tracker (review 68's, adopted; replaces
  romgic.py, which review 68 showed unsound). Controls: [controls/run-romflow.sh](controls/run-romflow.sh).
- [datawords.py](datawords.py): addend-aware data-word census (review 68's, adopted). Control:
  [controls/run-datawords.sh](controls/run-datawords.sh).

Derived outputs: [census-gic16.txt](census-gic16.txt) (globflow), [roots-gic16.txt](roots-gic16.txt)
(cg.py), [rom-gic16.txt](rom-gic16.txt) (romflow.py), [datawords-cipher.txt](datawords-cipher.txt)
(datawords.py), [cell-readers.txt](cell-readers.txt) ([cell/cellread.py](cell/cellread.py),
[cell/tailuse.py](cell/tailuse.py): readers of the cells the single-order census missed).

## Named windows

- **W-ISR-API** (PROOF-mbn-gic16.md §5): `wDev_ProcessFiq` → `pp_post` has a WARNING `wifi_log`; with
  the default `LOG_VERSION_1` the application's vprintf hook then runs in interrupt context. If that
  hook called a Wi-Fi API while the interrupt preempted ppTask, `ieee80211_ioctl` would see
  `current_task_is_wifi_task()` true and run the IPC handler inline, inside any ppTask window. The proofs
  here treat that as out of domain (non-`FromISR` FreeRTOS calls from an ISR), named W-ISR-API,
  accepted by the coordinator (COORDINATOR-NOTES 2026-12-21). PROOF-wcp-gic116 and
  PROOF-started carry a one-line note naming it.
- **W-FREE-INVALID** (coordinator ruling, review 68): a free of a heap pointer that is not the start of
  a live allocation is C UB (PROOF-esc-free.md).
