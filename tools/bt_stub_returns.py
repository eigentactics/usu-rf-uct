#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT domain screen (i), input: the result set of each libbtdm_app stub callee (bt-audit, coordinator
ruling 2026-12-21 "BT hook/value audit" (1); modelled on tools/mesh_stub_returns.py).

The wave53..wave57 fixtures stub every callee by name. A named callback is the function of that
name. A table slot (ip_slot_N, mod_slot_N, plf_slot_N) is the function the pinned archive's
r_ip_funcs_ro / r_modules_funcs_ro / r_plf_funcs_ro table holds at byte offset N, read from that
table's R_RISCV_32 relocations. tools/stub_retsets.py then derives each function's result set over
the pinned libbtdm_app.a members. Only a set made of constants with no marker is "exact".
Everything else is "unconstrained", with the reason:
  - markers (a load, an indirect call, an entry value, an external callee);
  - an OS-adapter, coexistence or PHY slot (osi_/coex_/phyfun_: ESP-IDF C or another archive);
  - a slot the tables leave empty;
  - a callee the archive does not define.
For a ROM-bound callee the set is its archive copy's: the archive body is the ledger unit, and
ROM equivalence is the separate debt (2026-12-18 coex batch 4 ruling).
Markers keep only their kind and offset (no instruction text). With --held FILE (the coordinator's
private held list: members, bodies, substrings), held callees are left out of the table altogether
and only counted: held (private); see coordinator. They are then never screened.

    . $IDF_PATH/export.sh
    python3 -B tools/bt_stub_returns.py --out oracle/rv32/btdm_stub_returns.json
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV32 = ROOT / "oracle/rv32"
ARCHIVE = "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"
SHA = "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7"
TABLES = {"ip_funcs.o": "ip", "modules_funcs.o": "mod", "plf_funcs.o": "plf"}
FAMILIES = ("wave53", "wave54", "wave55", "wave56", "wave57")


def callbacks():
    """Every stub name of the five families, read from their CALLBACKS lists without importing
    the modules (they need Unicorn)."""
    names = set()
    for family in FAMILIES:
        text = (RV32 / f"{family}_callbacks.py").read_text()
        ns = {}
        for line in text.splitlines():
            if line.startswith("CALLBACKS ="):
                exec(line, {}, ns)   # the tracked list literal (and its slot extensions)
        names |= set(ns.get("CALLBACKS", ()))
    return sorted(names)


def slot_map(members):
    out = {}
    for obj, tag in TABLES.items():
        text = subprocess.run(["riscv32-esp-elf-readelf", "-rW", str(members / obj)], capture_output=True,
                              text=True, check=True).stdout
        section = None
        for line in text.splitlines():
            m = re.match(r"Relocation section '\.rela(\S+)'", line)
            if m:
                section = m.group(1)
                continue
            parts = line.split()
            if section and "funcs_ro" in section and len(parts) >= 5 and parts[2] == "R_RISCV_32":
                out[f"{tag}_slot_{int(parts[0], 16)}"] = parts[4]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--idf", type=Path, default=None)
    ap.add_argument("--held", type=Path, help="private held list; held callees are left out and counted")
    a = ap.parse_args()
    import os
    idf = a.idf or Path(os.environ["IDF_PATH"])
    archive = idf / ARCHIVE
    import hashlib
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise SystemExit(f"{archive}: not the pinned libbtdm_app.a")
    with tempfile.TemporaryDirectory() as tmp:
        members = Path(tmp)
        subprocess.run(["riscv32-esp-elf-ar", "x", str(archive)], cwd=members, check=True)
        slots = slot_map(members)
        defined = set()
        for obj in members.glob("*.o"):
            text = subprocess.run(["riscv32-esp-elf-nm", "--defined-only", str(obj)], capture_output=True,
                                  text=True).stdout
            defined |= {ln.split()[-1] for ln in text.splitlines() if len(ln.split()) == 3 and ln.split()[1] in "TtWw"}
        names = callbacks()
        function, unconstrained = {}, {}
        for cb in names:
            if re.match(r"(osi|coex|phyfun)_slot_\d+$", cb):
                unconstrained[cb] = "OS-adapter / coexistence / PHY table slot: ESP-IDF C or another archive"
            elif re.match(r"(ip|mod|plf)_slot_\d+$", cb):
                if cb in slots:
                    function[cb] = slots[cb]
                else:
                    unconstrained[cb] = "table slot the pinned archive leaves empty (no R_RISCV_32)"
            else:
                function[cb] = cb
        wanted = sorted({f for cb, f in function.items() if f in defined})
        for cb, f in function.items():
            if f not in defined:
                unconstrained[cb] = f"{f}: not defined in libbtdm_app.a"
        sets = {}
        if wanted:
            sys.path.insert(0, str(ROOT / "tools"))
            import stub_retsets as sr
            rd = sr.load_rd()
            with tempfile.TemporaryDirectory() as w:
                where = sr.members(w, sorted(str(p) for p in members.glob("*.o")))
                for f in wanted:
                    try:
                        sets[f] = sr.show(sr.retset(rd, where, f))
                    except Exception as exc:   # e.g. an empty section: no set, never a guess
                        sets[f] = [f"ANALYSIS-ERROR:{type(exc).__name__}"]
    held = json.loads(a.held.read_text()) if a.held else {"members": [], "bodies": [], "substrings": []}

    def is_held(n):
        return n in held["bodies"] or any(x in n for x in held["substrings"])
    dropped = {cb for cb in names if is_held(cb) or is_held(function.get(cb, cb))}
    exact = {}
    for cb, f in sorted(function.items()):
        if cb in unconstrained:
            continue
        vals = sets.get(f, [])
        if vals and all(re.fullmatch(r"-?0x[0-9a-f]+", v) for v in vals):
            exact[cb] = sorted({int(v, 16) & 0xffffffff for v in vals})
        else:
            unconstrained[cb] = f"{f}: " + (" ".join(re.sub(r"\[.*$", "", v) for v in vals) or "no result")
    out = {"about": __doc__.strip().splitlines()[0], "archive_sha256": SHA, "held_left_out": len(dropped),
           "function": {cb: f for cb, f in sorted(function.items()) if cb != f and cb not in dropped},
           "exact": {cb: v for cb, v in exact.items() if cb not in dropped},
           "unconstrained": {cb: v for cb, v in sorted(unconstrained.items()) if cb not in dropped}}
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(names)} callbacks: {len(out['exact'])} exact, {len(out['unconstrained'])} unconstrained, "
          f"{len(dropped)} held left out")


if __name__ == "__main__":
    main()
