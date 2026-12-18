<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 08: libmesh.a

There are 560 bodies. 489 are outstanding:
- candidate: 162 strong, 186 partial, 25 unreproduced and 2 revoked;
- whole: 94 partial, 19 unreproduced and 1 revoked.

## Census

`census.json` is a trimmed form of the output of `tools/caller_census.py --archive libmesh.a`
(53 s). Candidate bodies keep their callers, their first 20 roots and the root count, their
ESP-IDF reference files and the ROM fields. Whole bodies keep only their caller count.
- Most candidate roots are public `esp_mesh_*` APIs: `esp_mesh_start` (271 bodies),
  `esp_mesh_send`, `esp_mesh_waive_root`, `esp_mesh_set_parent`, `esp_mesh_deinit` and more.
  Their reach needs mesh running, which means a two-node mesh for most of them.
- 28 bodies have no caller at all (below).

## no-c3-caller, 28 bodies (approved 2026-12-18) (`dispositions.json`, `reloc-search.txt`)

- `reloc-search.txt` (`evidence/c3-snowball-04/reloc_search.py`): 0 relocations in any section of the
  17 pinned C3 archives name any of the 28 bodies or their own sections. The data-table controls
  `sms4_encap` (`.data.sms4`) and `agg_cli_init` (`.srodata`) are found, which matters because
  libmesh dispatches through many callback tables.
- The census finds no ESP-IDF reference in `components/` or `examples/` for any of them, no C3 ROM
  linker-script line and no ROM ELF symbol.
- 20 are candidate+strong and 8 are candidate+partial.

## Open

- `esp_mesh_remove_nonassociated_children`: its pool, regenerated with the manifest seed, still lacks
  both outcomes at 0x17c and 0x1a6. regress reports `infrastructure_failure`; this is an open
  infrastructure item.
- Strength (coordinator ruling, option b): the class A/B site proofs go to independent review as
  infeasible_sites entries only. Bodies are promoted one at a time, after their remaining both-ways
  coverage is checked against their real callers. The 263 "other" one-way sites wait until after
  that review.

## Class A/B logging guards: 580 sites reviewed infeasible (infeasible-review-05)

- 116 class A sites and 464 class B sites, in 172 bodies (`tools/infeasible_sites.json`, reviewer
  "infeasible-review-05"). The independent reviewer worked from a blind site list and agrees with
  the class of every site. Its report is `infeasible-review-05/REVIEW.md`, and the approved list is
  `infeasible-review-05/approved-sites.txt`.
- Domain, as amended by this review:

  > After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
  > reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
  > &g_wifi_osi_funcs), and the call containing the site was entered after that return.

- No evidence_strength changes (option b). A body is promoted only after its other counted arms
  are checked against the coordinator's domain rule for arms:
  - callee returns: what the real callee can return in domain;
  - globals: a named in-domain writer;
  - arguments: what real callers pass.
- Tool defects the reviewer found (the classifier treats `jr` as an exit, which drops jump-table
  edges; the store scan is single-pass) are recorded in REVIEW.md. The local tools will be fixed,
  or replaced by the reviewer's scripts, before they are reused.

## Class A sites counted both ways: 348 sites reviewed infeasible (infeasible-review-06)

- These are 348 class A sites in 157 bodies (`tools/infeasible_sites.json`, reviewer
  "infeasible-review-06"). Retail counts each of them both ways, but the NULL arm is reached only by
  generic cases with g_osi_funcs_p == NULL, which are outside the domain. Without a proof those arms
  could not count.
- The author found the sites with review 05's reaching-definitions classifier (rd.py). The reviewer
  re-derived them independently with a per-site backward slice over all 4269 libmesh zero-tests:
  exactly the 688 class A sites pass, matching rd.py site for site, and 8 synthetic mutations per
  site were all rejected.
- The report is `infeasible-review-06/REVIEW.md`, and the approved list is
  `infeasible-review-06/approved-sites.txt`.
- The domain is review 05's amended sentence (above).
