#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Remove searched libmesh cases that change the fixed OS-adapter ABI, and record why.

A stored case (mesh_cases.py) is out of domain when its diff changes the g_wifi_nvs /
g_osi_funcs_p pointers (g_osi_funcs_p := NULL is kept), the OS adapter jump table
or the mesh function table: those are fixed by ESP-IDF, and re-pointing them re-routes
callbacks. A kept NULL g_osi_funcs_p is in domain only for public entries called before
esp_wifi_init: for every other body (reachable only after esp_mesh_init/esp_mesh_start)
targets._w5x_stub_domain labels such a case beyond domain (audit A-1222, coordinator ruling
2026-12-22). The case stays in the pool so the C's own guard is still compared. Pointers the case makes up into code/rodata are judged dynamically by
mesh_domain.py. Removed cases are appended to mesh_cases/excluded.json.

  uv run --script oracle/rv32/mesh_filter.py [DIR]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "leaf-campaign"))
from cases import case, IC, NVS  # noqa: E402
import targets as T  # noqa: E402
from catalog import TARGETS  # noqa: E402

ARENA = 0x400000


def reason(name, base, c):
    osi = 0x2500 if TARGETS[name][3] == "wave50" else 0x2600
    guard = [(0x810, 0x814), (0x840, 0x844), (osi, osi + 0x200), (0x37c0, 0x3800)]
    mem = bytearray(base[c["base"]][1])
    for off, data in c["diff"]:
        chunk = bytes.fromhex(data)
        mem[off:off + len(chunk)] = chunk
    for off, data in c["diff"]:
        end = off + len(bytes.fromhex(data))
        for lo, hi in guard:
            if off < hi and end > lo and not ((lo, hi) == (0x840, 0x844) and mem[0x840:0x844] == bytes(4)):
                return f"diff at arena+{off:#x} changes the OS-adapter ABI range {lo:#x}..{hi:#x}"
    return None


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "mesh_cases"
    log_path = root / "excluded.json"
    log = json.loads(log_path.read_text()) if log_path.is_file() else {}
    for path in sorted(root.glob("*.json")):
        if path.name == "excluded.json":
            continue
        name = path.stem
        data = json.loads(path.read_text())
        base = list(T.cases(name, ARENA, NVS, IC, case, mesh_base_only=True))
        keep = []
        for c in data["cases"]:
            why = reason(name, base, c)
            if why:
                log.setdefault(name, []).append(dict(case=c, reason=why))
            else:
                keep.append(c)
        if len(keep) != len(data["cases"]):
            print(name, len(data["cases"]), "->", len(keep))
            data["cases"] = keep
            path.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    log_path.write_text(json.dumps(dict(sorted(log.items())), separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
