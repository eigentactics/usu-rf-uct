# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Archive-level disabled-by-esp-idf proposal for libble_mesh.a (both ledger variants).

usage: archive_gate.py OUT_JSON

ESP-IDF v6.1.1 links libble_mesh.a only through components/bt/esp_ble_mesh/CMakeLists.txt
register_ble_mesh_libs(), which returns unless CONFIG_BLE_MESH (menuconfig BLE_MESH in
components/bt/Kconfig: no default, so n) and then needs CONFIG_BLE_MESH_V11_SUPPORT (default y); the
log_compressed/libble_mesh.a variant additionally needs CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE (default
n). So no image of the BT desk domain (default sdkconfig + CONFIG_BT_ENABLED=y) contains any body of
either archive. Every outstanding entry gets the proposal; whole entries stay, reached under the
opt-in mesh build (as the FTM whole entries are, coordinator 2026-12-20)."""
import collections, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GATE = {
    "libble_mesh.a": "CONFIG_BLE_MESH (default n) with CONFIG_BLE_MESH_V11_SUPPORT (default y) and without "
                     "CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE (components/bt/esp_ble_mesh/CMakeLists.txt "
                     "register_ble_mesh_libs)",
    "log_compressed/libble_mesh.a": "CONFIG_BLE_MESH (default n), CONFIG_BLE_MESH_V11_SUPPORT (default y) and "
                                    "CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE (default n; depends on "
                                    "BLE_COMPRESSED_LOG_ENABLE) (register_ble_mesh_libs)",
}


def main():
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    bodies, counts, whole = {}, collections.Counter(), collections.Counter()
    for key, e in sorted(entries.items()):
        if e.get("archive") not in GATE:
            continue
        if e["coverage"] == "whole":
            whole[e["archive"]] += 1
            continue
        counts[e["archive"]] += 1
        bodies[key] = {"archive_field": e["archive"], "member": e["member"],
                       "disposition": "disabled-by-esp-idf", "gate": GATE[e["archive"]]}
    out = {"schema": "c3-snowball-dispositions/1 (proposal; the coordinator decides how the ledger records it)",
           "archive": "libble_mesh.a", "desk": "bt-desk-1", "date": "2026-12-21", "ruling": "coordinator 2026-12-21 (COORDINATOR-NOTES 'rulings: bt-desk-1 second pass'): archive-level disabled-by-esp-idf is sufficient for libble_mesh.a and its log_compressed variant (linked only with CONFIG_BLE_MESH, default n); existing whole entries keep an opt-in note, as with FTM",
           "domain": "BT desk domain (coordinator 2026-12-21): default sdkconfig plus CONFIG_BT_ENABLED=y",
           "dispositions": {"disabled-by-esp-idf": "the archive is linked only under a non-default Kconfig option, "
                                                   "so the body is absent from every default-configuration image"},
           "counts": dict(counts), "whole_kept": dict(whole), "bodies": bodies}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(dict(counts), "whole kept:", dict(whole), file=sys.stderr)


if __name__ == "__main__":
    main()
