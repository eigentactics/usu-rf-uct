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
