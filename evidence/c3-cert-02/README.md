<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 cert 02: librftest.a and libbttestmode.a out of the link

`tools/archive-out/archives.json` had both archives as `not-pursued` since 2026-12-01: the C was
complete, but no workload linked them. The owner clarified on 2026-12-23 that this meant
deprioritized, not ruled out. c3-cert-01 added the cert-test workload (`C3_CERT_LOCAL=ON`,
`CONFIG_ESP_PHY_ENABLE_CERT_TEST=y`), and the two archives now go `out` (method `identity`).

## What still came from librftest.a

c3-cert-01's audit of the cert image found every linked body in C. Retail data was still linked:
24 input sections, 41,768 bytes (139 B data, 41,629 B bss), all from 3 librftest.a members.
libbttestmode.a linked no data. The first archive-out build of the cert image failed to link, with
24 undefined data symbols, all of them from those 3 members.

## Retail data in C

`tools/gen-data-c.py` transcribes every global data object of `mac_common.o`, `wifi.o` and
`phy_test.o`: 52 objects in 3 files, listed in `targets/esp32c3/gen/data-manifest.json`. The bytes
come from your own SDK (`targets/esp32c3/gen/regen-data.py`) and are not in this repository.
The ledger gains 52 `data_entries` rows, and `c3_data_members(librftest.a rftest_edits)` compiles
them in every removal build.

`tools/data_verify.py` on the archive-out cert image graded 24 rows `whole`, 0 `fail` and
28 `unlinked`. The 24 whole rows are the 24 sections listed above. The image links 0 bytes of
retail data. All 3 members are therefore `drop` in `tools/data-members.txt`.

## Pair (`pair/`)

```sh
. ~/esp/esp-idf/export.sh
sdk/fetch-and-verify.sh && python3 targets/esp32c3/gen/regen-data.py
tools/archive-out/pair.sh "librftest.a;libbttestmode.a" local/c3-cert-02/pair "cert wifi ble ble-flash coex-station"
```

Built from 57f3e425 on a build host. `pair.sh` gains the `cert` image: `check-ble-workload.sh
removed` with `C3_BLE_ADV_ONLY=ON C3_CERT_LOCAL=ON`, the c3-cert-01 workload.
`CONFIG_ESP_PHY_ENABLE_CERT_TEST=y` is in the baseline `sdkconfig.defaults`, so both archives are on
the link line of the default images too. Those images were paired as well.

| Image | `blob_bytes --require-out` | `image_identity` (ELF; flashed .bin) |
|---|---|---|
| cert | librftest.a OUT, libbttestmode.a OUT | identical: 14 sections, 6,134 symbols, 0 app-desc bytes; .bin 0 derived bytes |
| wifi | OUT, OUT | identical: 15 sections, 14,898 symbols, 3 app-desc time/date bytes; .bin 68 derived bytes |
| ble | OUT, OUT | identical: 15 sections, 10,143 symbols, 0 app-desc bytes; .bin 0 derived bytes |
| coex-station | OUT, OUT | identical: 14 sections, 20,041 symbols, 4 app-desc time/date bytes; .bin 69 derived bytes |
| ble-flash | not built | the base build fails before linking (below) |

Every pair that built is byte-identical apart from esp_app_desc's time and date. With the data
members dropped, the base images also link nothing from either archive: each base map has
0 `librftest.a(` and 0 `libbttestmode.a(` references. As a check on that filter, the wifi retail map
has 996 `libphy.a(` references. Identical pairs need no board run (integrator, 2026-12-01), so this round has no board
run, and no board was flashed.

**ble-flash:** the base build fails to compile `targets/esp32c3/baseline/main/btdm_flash_rom_tables.c`:
`uint32_t` is used, but `<stdint.h>` is not included. The file has not changed since the initial
import, so this failure predates this round. The image was not built, so `ble-flash` is not in the
`images` list.

`pair/` holds the outputs: `summary.txt` (as written, with the ble-flash failure line),
`image-hashes.txt`, and `*-identity.json` and `*-archive-out.json` for each image. In the identity
reports, ELF paths are repository-relative.

## Bodies

The ledger has 72 `whole` bodies across the two archives (librftest 47, libbttestmode 25). As of
main 72922626, every other body has a terminal disposition (`no-c3-caller`, `rig-gap` for TX-only
paths, or `superseded-by-esp-idf`; `evidence/c3-cert-01/dispositions/`). This round changes no
function entry.

## Radio

This round made no board run and no RF emission.
