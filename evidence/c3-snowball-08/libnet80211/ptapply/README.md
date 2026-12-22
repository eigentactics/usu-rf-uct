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

| Site(s) | Field | Outcome | File |
|---|---|---|---|
| ESCAPES-gic row `free_bss_info` 0x54 | `g_ic` (any offset) | **complete**: Lemma F, `_free` writes only heap memory or aborts on a static pointer | [PROOF-esc-free.md](PROOF-esc-free.md) |
| ESCAPES-gic row `ieee80211_crypto_encap` 0x72 | `g_ic` (any target outside +572..579) | **complete** on the decap row's premise C: the five cipher encap callees write `key`+152..159 only, keep no copy | [PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md) |
| `ieee80211_max_bandwidth_negotiation_process` 0x86, 0xa6, 0xc6, 0xd0, 0xf4, 0x10a, 0x12c, 0x142, 0x154 | `g_ic`+16 | **complete given premise E** (79 rows under review with PROOF-wcp-gic116, 2 rows here) and the flagged W-ISR-API window | [PROOF-mbn-gic16.md](PROOF-mbn-gic16.md) |

**Review 68 (CHANGES on all three) is applied** in the second commit: W-FREE-INVALID named; the
crypto_encap row re-anchored on the ROM rev3 body the default image runs, with an addend-aware census;
romgic.py retired for romflow.py; the census scope extended to the other archives; and the escape rows
ESCAPES-gic.md never enumerated (ROM-originated, one in libespnow) listed and classed in
[ESCAPES-rom.md](ESCAPES-rom.md).

With the two row proofs and ESCAPES-rom.md, every escape row of
[../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md) and every ROM-originated row has a class, so premise E of [../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md)
(`wifi_connect_process` 0xfc) has no open row left. The owning lane applies the row changes if the
review accepts them. For `sta_rx_eapol` the two escape rows are settled the same way; the body stays
held (private) for its other row.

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
(datawords.py).

## Flagged for a ruling

- **W-ISR-API** (PROOF-mbn-gic16.md §5): `wDev_ProcessFiq` → `pp_post` has a WARNING `wifi_log`; with
  the default `LOG_VERSION_1` the application's vprintf hook then runs in interrupt context. If that
  hook called a Wi-Fi API while the interrupt preempted ppTask, `ieee80211_ioctl` would see
  `current_task_is_wifi_task()` true and run the IPC handler inline, inside any ppTask window. The proofs
  here treat that as out of domain (non-`FromISR` FreeRTOS calls from an ISR), named W-ISR-API. Every
  earlier same-task proof has the same gap.
