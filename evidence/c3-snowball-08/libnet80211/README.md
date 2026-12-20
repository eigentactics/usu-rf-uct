<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 08: libnet80211 reach census (desk)

`census.json` summarises `tools/caller_census.py --archive libnet80211.a` for the libnet80211 ledger
bodies that have no reach receipt yet, grouped by how each could be reached:
- a public API, either through a caller or because the body is the API itself;
- an ESP-IDF internal (`esp_private`) caller;
- a table or dispatch entry only (timer and ioctl handlers);
- no caller or reference;
- a ROM linker-script binding.

It is a desk census only. No board round has used it yet.

`caller_census.py` now treats a ledger entry without an `archive` field as `libnet80211.a`, the
convention `tools/rom-override/rom_override.py` already uses.

Regenerate (then group as described in `census.json`'s note):

    . $IDF_PATH/export.sh
    python3 -B tools/caller_census.py --archive libnet80211.a --json census-full.json

## no-c3-caller dispositions (proposal)

`dispositions.json` proposes `no-c3-caller` for the 93 bodies in the census's "no caller or
reference" group, in the format of `evidence/c3-snowball-05/dispositions.json`. Each was checked
three ways:
1. `caller_census.py` finds no relocation in any pinned C3 archive.
2. A separate `objdump -r` pass over every section of the seven Wi-Fi archives finds no relocation
   naming the body or its section symbol, so neither function-pointer tables in `.data`/`.rodata` nor
   section-relative calls refer to it.
3. No ESP-IDF source, header, ld or lf file mentions it, and the C3 ROM linker scripts don't bind it.

The coordinator decides how the ledger records them.

## Round apih (2026-12-20): the public-API sweep, scenario h

**Targets.** The census's 39 "public API (the body itself)" bodies.
- Three are declared in ESP-IDF's public headers only under non-default Kconfig, so this
  default-sdkconfig image leaves them out. `dispositions.json` gives them `disabled-by-esp-idf`
  (coordinator, 2026-12-20), citing the Kconfig symbol and the header guard:
  - `esp_wifi_coex_pwr_configure`: `CONFIG_ESP_COEX_POWER_MANAGEMENT`;
  - `esp_wifi_beacon_offset_sample_beacon`: `CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`;
  - `esp_phy_apply_phy_init_data`: `CONFIG_ESP_PHY_MULTIPLE_INIT_DATA_BIN`.
- The other 36 are called in one fixed sequence: `tools/leaf-campaign/probe.c`,
  `C3_MESH_SCENARIOS` with `C3_MESH_SCENARIO=h`.

**Conditions** (`apih-20261220T035231/round.json`):
- one board, with no peer, no AP and no association;
- one passive scan on channel 1, with results counted only;
- TX capped at 10 dBm and read back;
- a random, locally administered STA MAC;
- mesh initialised and configured but never started.

**Image.**
- **Coverage instruments the whole of libnet80211, except `ieee80211_sta_new_state`.**
  Instrumenting a source links the reconstructed C for it. With that body also instrumented, every
  caller of `wl_clear_ap_no_lr` is reconstructed C, and the build's linkage audit then finds no
  retail ancestor. The same failure happens with scenario g, so it is not specific to this scenario.
  Leaving the one non-target caller uninstrumented keeps a retail path.
- **Flashed with the project partition table.** The board's factory partition table allows a 1 MiB
  app, and this image is about 1.05 MB before coverage, so no coverage shard fits. The round
  therefore flashes the build's `flash_args`: bootloader, partition table (factory app 0x280000)
  and app.
- **The board's full 4 MB factory image** was read back and matched before the first flash. It was
  written back and read back to the same hash afterwards.

**Result.** Retail and source both passed. All 37 logged return codes are identical between the
two images. 35 of the 36 targets show a board caller in `coverage.json`.

**Not shown: `esp_wifi_scan_get_ap_records`.** It returned `ESP_OK` in both images, but its
reconstructed source is in `main/`, which this coverage build does not instrument (no profile
hook in the linked body). It stays a candidate until a JTAG plain-reach run.

**Not promoted yet.** `tools/reach_receipts.py promote` refuses libnet80211 (`PROMOTE_FENCED`: the
Rust lane's fence). Promotion waits for the coordinator.
