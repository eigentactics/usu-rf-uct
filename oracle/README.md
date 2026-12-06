<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Differential oracles

- `rv32/`: the ESP32-C3 oracle. `verify.py` runs a retail body and its C candidate under
  Unicorn with the same arenas, register arguments and scripted callees, and compares
  results, memory, preserved registers and ordered calls. `case_families/` and
  `wave*_callbacks.py` are the per-family fixtures; `case_search.py`, `mesh_cases.py`,
  `btdm_flash_search.py` and `ble_mesh_search.py` search for cases that drive every retail
  branch both ways. See `rv32/README.md`.
- `xtensa/`: the ESP32-S3 oracle. `oracle-proto/xtemu.py` is a pure-Python Xtensa LX7
  emulator; `oracle-proto/unicorn/` adapts the Unicorn Xtensa fork as a second engine.
  `xtensa/oracle/` is the grading package (catalog, packets, case search, mutants, survivor
  classes, ledger). Run its tests from `oracle/xtensa/`:
  `python3 -B oracle/catalog.py --rebuild && python3 -B -m unittest oracle.test_oracle`.
- `armv8m/`: the EFR32MG21 RAIL leaf pilot, with a Arm M33 Unicorn runner, memory-access trace,
  mutation sweep, archive inventory and PA relink audit. See [the STYRBAR target](../targets/efr32mg21/).
- `regenerate-cases.py` and `case-manifest.json`: rebuild the searched case pools from your
  SDK (they are not shipped). `oracle/regenerate-cases.py --dry-run` prints the plan (tested in
  tier 1); the full run has not yet been repeated from a clean checkout.

## Generated tables (tier 3, not shipped)

Besides the pools, the RV32 oracle and some tests read tables generated from the pinned
archives or a built image. Tests that need one are skipped, naming the file, while it is absent
(`tools/_needs.py`). `oracle/regenerate-cases.py` runs these first, in this order, before the case
searches (`--no-tables` skips them):

| File | Generator |
|---|---|
| `oracle/rv32/calleeargs_live.json`, `calleeargs_slots.json` | `python3 -B oracle/rv32/calleeargs_live.py --osi-elf local/cumulative-check/removed/c3_diagnostic.elf` (after tier 2's build) |
| `oracle/rv32/calleeargs_btdm.json` | `python3 -B oracle/rv32/btdm_live_args.py --calleeargs` |
| `oracle/rv32/calleeargs_links.json` | `python3 -B oracle/rv32/table_links.py` (reads the shipped `calleeargs_label_sites.json`: every call-site label of the arity sweep, as function names, call-site offsets and call counts) |
| `tools/rom-survey/rom_tables.json` | `python3 -B tools/rom-survey/generate_rom_tables.py` |
| `tools/rom-survey/rom_functions.json` | `python3 -B tools/rom-survey/generate_rom_functions.py` (after rom_tables.json) |
| `tools/rom-survey/rom_exec.json` | `python3 -B tools/rom-survey/classify_rom_exec.py` (after rom_functions.json) |
| `targets/esp32s3/phy-map/phy_map.json` | see `targets/esp32s3/README.md` |

Unicorn (GPL-2.0) is a runtime dependency, installed separately; see the top-level README.
