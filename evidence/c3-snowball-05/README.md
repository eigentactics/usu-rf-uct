<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 05: libphy.a

There are 123 outstanding bodies: 101 `linked-reach-unshown`, 6 `not-linked-reach-unshown`,
12 `rom-bound` and 4 `whole`+`partial`.

## Census

`census.json` is a trimmed form of the output of `tools/caller_census.py --archive libphy.a`, run
over all 293 libphy bodies. Outstanding bodies keep their callers, roots, ESP-IDF references and
group; bodies already `whole` keep their callers and group. The tool regenerates the full output.
The tool now indexes the ESP-IDF source tokens and caches the results, so the run takes
seconds rather than most of an hour.
- Its output is the same as the old search's. The libwapi census is byte-identical to the one in
  `evidence/c3-snowball-04`.
- The libbtbb census has the same content as `evidence/c3-snowball-01`'s. Only the order of a few
  ESP-IDF reference lines differs, because `os.walk` lists directories in a different order now.

The 118 non-whole bodies fall into these groups (a first sort; each disposition will get its own
evidence):

| Group | Bodies | What the census shows |
|---|---:|---|
| A | 23 | No relocation names the body in any pinned C3 archive, and no ESP-IDF reference |
| B | 15 | No archive caller. ESP-IDF references are mostly other chips' ROM linker scripts; `phy_eco_version_sel` (`phy_init.c`, ESP32-S2 only) and `phy_reg_check` (an 802.15.4 example) are the exceptions |
| C | 29 | Every root is in the RF-test / certification path (`run_rftest_case`, `esp_phy_wifi_tx`/`rx`, `esp_phy_ble_*`, `esp_en_retest`, ...) |
| D | 40 | Other roots: Wi-Fi/BT init and tracking, CSI configuration, antenna (`ant_rx_cfg`/`ant_tx_cfg` via `esp_phy_set_ant`), temperature sensor, mesh |
| rom-bound | 12 | `blocked-rom-equiv` unless shown otherwise |
