<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libble_mesh desk (bt-desk-1, 2026-12-21): archive-level disabled-by-esp-idf

BLE Mesh is a host component, and ESP-IDF v6.1.1 links its prebuilt library only on request:
`components/bt/esp_ble_mesh/CMakeLists.txt` `register_ble_mesh_libs()` returns unless
`CONFIG_BLE_MESH` is set. That `menuconfig BLE_MESH` (components/bt/Kconfig) has no default, so it is n.
- `libble_mesh.a` (ledger `archive` "libble_mesh.a", sha256 4f006a2c…) is linked with
  `CONFIG_BLE_MESH_V11_SUPPORT` (default y) and without `CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE`.
- `log_compressed/libble_mesh.a` (sha256 faea63b2…) additionally needs
  `CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE` (default n).

So no image of the BT desk domain (default sdkconfig plus `CONFIG_BT_ENABLED=y`, coordinator
2026-12-21) contains any body of either archive, and no per-body work is needed to dispose of
them. `dispositions.json` (written by `archive_gate.py`) proposes `disabled-by-esp-idf` for all
1,284 outstanding entries: 633 of `libble_mesh.a` and 651 of `log_compressed/libble_mesh.a`.

The 18 `whole` entries, all `libble_mesh.a`, stay. They were reached under the opt-in mesh workload
(`targets/esp32c3/baseline/sdkconfig.ble-mesh`, `CONFIG_BLE_MESH=y`), as the FTM whole entries were
kept (coordinator 2026-12-20).

No split into no-c3-caller and disabled-by-esp-idf was made: both are terminal, and the gate covers
every body. A per-body split would need the ESP-IDF esp_ble_mesh sources as roots, the way
`../libbtdm_app/btreach.py` uses bt.c.

    python3 -B evidence/c3-snowball-08/libble_mesh/archive_gate.py evidence/c3-snowball-08/libble_mesh/dispositions.json
