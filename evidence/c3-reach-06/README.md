<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 06: ESP-WIFI-MESH, the board as fixed root with a peer node

This is one paired round on a C3 SuperMini against the host test AP on channel 1. The board was
capped at 10 dBm, the AP card at 0 dBm.

**Peer.** A second C3 ran `targets/esp32c3/wifi-peer` built with `C3_PEER_MESH`: stock ESP-IDF
ESP-WIFI-MESH, using the rig AP as router, on channel 1 at 10 dBm.

**Workload.** The round ran the extra and candidates-01 phases, then the candidates-03 mesh phase:
- the board became the fixed mesh root, with the rig AP as its router and the shared mesh ID;
- the peer joined as a layer-2 child;
- data went both ways (`c3m ping` and `pong`, and the child's `c3m up`).

Everything stayed on channel 1, with no channel switch.

The retail image ran first, then the archive-out source image, with the same workload. Both
passed, and all 86 `CAND` lines matched retail. That includes mesh init, configuration and
start, root up, child joined, and the data exchange.

## Instrumentation and parity

The source image instruments `libmesh.a` with `C3_COVERAGE`; only naked bodies are left out.
`tools/coverage_unsafe.py` flags 344 of the 560 bodies. 122 of the bodies reached here are among
them, and `instrumented-despite-flag.json` lists them. Under the coordinator's ruling of 2026-12-06
they count, because the same workload passed with full `CAND` parity on the *uninstrumented*
archive-out image too (`audits-and-parity.json`, `uninstrumented_parity`).

The first coverage attempt hung the mesh network task in the naked body
`esp_mesh_clear_parent.constprop.0.isra.0`. CMake's `NAME_WE` had collapsed that source's stem to
`esp_mesh_clear_parent`, an ordinary body's, so it was instrumented by mistake. The fix is to keep
dotted stems whole (`NAME_WLE`, commits 86ebcafa and 227934b5). This round ran after the fix. The
five dotted sources it instrumented are all ordinary (not naked) bodies, selected under their own
stems.

## Images and audits

The images were built by `tools/check-wifi-workloads.sh` from branch `claude/c3-reach` at 86ebcafa.
The coverage build, and the parity build alike:
- 2,141 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail Wi-Fi code;
- `libmesh.a` and every other archive marked out are absent;
- graded-built, shadow and data audits: 0 findings.

The board's own partition table was replaced once with the project's (`partitions.csv`, a 2.5 MB
app): the mesh images are larger than the 1 MB partition it had.

## Result

185 libmesh candidates got a first caller. By retail member: `mesh_parent.o` 43, `mesh_quick.o` 43,
`mesh.o` 30, `mesh_schedule.o` 29, `mesh_route.o` 14, `mesh_utilities.o` 9, `mesh_wifi.o` 6,
`mesh_main.o` 4, `mesh_io.o` 4, `mesh_config.o` 2 and `mesh_common.o` 1. They cover parent handling,
quick-join, scheduling, routing tables, the mesh IE, beacons, and the data path. A libpp body
reached in the same round shares its name with another ledger body, so it is not credited.

Files follow the earlier fixtures (`tools/reach_reduce.py`). The published files record the
86-line `CAND` match for the uninstrumented parity round only; the match in the coverage round and
the board's 10 dBm cap are from the unpublished serial log and build records.

**Later results (ledger at main `063c2982`, 2026-12-06, while the reproduction sweep was still running).** Of the 185
bodies this fixture made whole, 19 were
`unreproduced` (the recorded grade does not reproduce on today's oracle) and one,
`esp_mesh_best_effort_tx`, was `revoked`: today's oracle shows its C diverging from retail. See
`evidence/c3-strength-audit-01/` and `evidence/c3-reproduce-01/`; the ledger has the current
labels. Reach is unaffected, but note what it means: this round passed, with full `CAND` parity,
with that divergent C in the image. A passing round is not evidence that every reached body is
correct.
