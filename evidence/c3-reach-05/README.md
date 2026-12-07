<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 05: BLE mesh, onoff_server node against a C3 provisioner

This fixture holds four paired BLE mesh rounds (`tools/ble-mesh-pair.py`).
- **Node under test:** a C3 SuperMini running ESP-IDF's `onoff_server`. The retail variant runs
  `mesh-retail`; the reconstructed variant runs `mesh-removed`, which leaves `libble_mesh.a`,
  `libbtdm_app.a` and the other radio archives out of the link.
- **Provisioner:** a second C3 running IDF's stock provisioner example with
  `tools/ble-mesh-prov/cycles.patch` (50 acknowledged Generic OnOff Set/Get cycles) and
  `tools/ble-mesh-prov/allowlist.patch`. The allowlist patch makes it provision, and log, only the
  bench's own boards.
- **Radio:** all images ran at 0 dBm (`tools/check-ble-workload.sh` checks the level in each build).

In each round a fresh provisioner provisioned a fresh node. Then it ran the 50 cycles. Both node
images passed all four rounds: the pass sequence held on both consoles, and every round completed.

| Round | Instrumented | Lost messages of 100, retail / ours | Candidates reached |
|---|---|---|---:|
| `mesh-shard1-20261206T231355` | libble_mesh shard 1 of 4 | 4 / 4 | 4 |
| `mesh-shard2-20261206T231649` | shard 2 of 4 | 3 / 3 | 4 |
| `mesh-shard3-20261206T231936` | shard 3 of 4 | 7 / 9 | 3 |
| `mesh-shard4-20261206T232306` | shard 4 of 4 | 4 / 5 | 7 |

## What libble_mesh covers

`libble_mesh.a` is not the mesh stack's core: that is open source in ESP-IDF. The archive holds
the Mesh 1.1 extensions. The 18 bodies reached here are the hooks a plain provisioning and OnOff
exchange calls, from callers in the open-source core:
- enhanced-provisioning salt and confirmation helpers;
- composition-data paging;
- security-credential selection and tags;
- `bt_mesh_v11_init`.

Directed forwarding, private beacons, SAR, remote provisioning, BLOB transfer and opcode
aggregation would need Mesh 1.1 workloads.

## Instrumentation and parity

Coverage used `C3_COVERAGE` over libble_mesh shards. Only naked bodies were left out.
`tools/coverage_unsafe.py` flags 474 of the 651 libble_mesh sources, which is 948 of the 1,302
ledger entries, since each source serves both archive variants; 11 of the 18 reached here are among
them (`instrumented-despite-flag.json`). Under the coordinator's ruling of 2026-12-06 they count
because:
- the instrumented node passed the same workload as retail in every round;
- five rounds of the same workload on *uninstrumented* source images also passed in both images.

Those five rounds are a plain round and four earlier "shard" rounds. In the four, a fault in the
coverage build (fixed in 02bd61d7: the coverage loop now also matches the `ble_mesh_helpers` sources)
had left the mesh sources uninstrumented. Messages lost per round, retail / ours: 2/5, 6/1, 3/5,
1/7 and 4/1. Over all nine rounds of this fixture retail lost 34 of 900 messages and ours 40 of
900. The per-round ranges overlap (retail 1 to 7, ours 1 to 9) and these rounds do not separate
the two images; where the losses happen was not measured.
`audits-and-parity.json` records them with the image hashes.

## Images and audits

The node images were built by `tools/check-ble-workload.sh` (variant `mesh-removed`) from branch
`claude/c3-reach` at 02bd61d7. Per-shard audits come from the build logs:
- 807 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail radio code;
- `libble_mesh.a` out of the link;
- graded-built, data-verify and bt-regions audits pass.

Each round directory holds `tools/reach_reduce.py --mesh` output. Consoles and addresses are not
published.
