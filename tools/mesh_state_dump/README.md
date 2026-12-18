<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Board entry-state dumps for libmesh (c3-snowball-08 option ii)

Opt-in tooling. None of it changes a default build or the oracle's case lists.

- `refs.py`: for each retail libmesh body, lists the writable data objects its retail section references.
- `gen.py`: writes C wrappers (`--wrap=<body>`) that record, on a body's first K entries:
  - a0-a7;
  - those objects (addresses from a first build's linker map; `--check-map` verifies the second
    build's layout is unchanged);
  - 96 bytes behind each DRAM pointer argument.
  `C3_STATE_DUMP_DIR` (baseline CMake, `tools/leaf-campaign/integration.cmake`) links them, into the
  retail image only (`tools/check-wifi-workloads.sh`). The diagnostic prints `STATE` lines at its end.
- `to_cases.py`: turns a dump into oracle cases (`oracle/rv32/mesh_board_cases/<body>.json`, loaded by
  `targets.mesh_board_cases`; opt-in per body, appended last; `tools/test_mesh_board_cases.py` checks
  byte-identical case lists without a file).
  - Identities (MACs, mesh ID, passwords, SSIDs) are scrubbed by consistent substitution first; raw
    dumps stay off the tree.
  - Deeper pointers fall back to the base fill.
  - A case is kept only if every outcome it adds is reached under all twelve generic base fills, so its
    credit derives from captured bytes alone (coordinator rule, 2026-12-18).

**Control.** In scenario a's retail dump, checked by hand against the app's own calls:
- mesh_set_type a0 = 1 (MESH_ROOT);
- mesh_set_router a0 points at the round's router SSID;
- esp_mesh_send:
  - a2 = 2 (MESH_DATA_P2P);
  - a0 points at the peer's address;
  - a1 is a mesh_data_t with size 11 = strlen("c3m ping 0")+1, proto BIN, tos P2P;
- g_is_root_fixed = 1, g_is_mesh_started = 1, g_mesh_self_sta_addr = the board's own STA MAC.

**Result (scenarios a and b): no cases.** See `evidence/c3-snowball-08/README.md`, "Board entry-state
dumps". The open arms depend on callee returns and deep heap state, which entry dumps cannot carry. And
`--wrap` reaches only 24 of the 84 bodies in the retail image.

One bug was found on the board and fixed: the DRAM-range check must not wrap around, since an argument
register often holds -1.
