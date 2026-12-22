# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""(libphy desk copy of libpp/refscan.py: archive list = every archive in sdk/c3-radio-archives.sha256,
so librftest.a, libbttestmode.a and the BLE/OpenThread archives are scanned too.)

Anchor-aware reference scan for a function name over the pinned ESP32-C3 archives.

usage: refscan.py OUT_JSON NAME [NAME ...]   (needs IDF_PATH and riscv32-esp-elf-readelf on PATH)

A function can be referenced by any relocation that names its symbol, or names its section's
section symbol or a .LANCHORn alias at the same address, with an addend that lands inside the
function's [value, value + size). For each NAME this reports every such relocation in the pinned
archives, data relocations (R_RISCV_32 in tables) included. Relocations inside the function's own
range (its own branches and loads) are listed apart as "self". A NAME with no outside reference has no caller
and no address taken in any pinned archive."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

ARCHIVES = [l.split()[1].removeprefix("components/") for l in
            (Path(__file__).resolve().parents[4] / "sdk/c3-radio-archives.sha256").read_text().splitlines()
            if l.strip() and not l.startswith("#")]


def members(archive, tmp):
    subprocess.run(["riscv32-esp-elf-ar", "x", str(archive)], cwd=tmp, check=True)
    return sorted(Path(tmp).glob("*.o"))


def symbols(obj):
    out = subprocess.run(["riscv32-esp-elf-readelf", "-sW", str(obj)], capture_output=True, text=True).stdout
    rows = []
    for l in out.splitlines():
        f = l.split()
        if len(f) >= 8 and f[0].rstrip(":").isdigit():
            size = int(f[2], 0) if f[2].isdigit() or f[2].startswith("0x") else 0
            rows.append({"value": int(f[1], 16), "size": size, "type": f[3], "ndx": f[6],
                         "name": f[7] if len(f) > 7 else ""})
    return rows


def section_names(obj):
    out = subprocess.run(["riscv32-esp-elf-readelf", "-SW", str(obj)], capture_output=True, text=True).stdout
    names = {}
    for l in out.splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", l)
        if m: names[m.group(1)] = m.group(2)
    return names


def addend(text):
    m = re.search(r"([+-])\s*([0-9a-f]+)\s*$", text or "")
    return 0 if not m else (int(m.group(2), 16) * (1 if m.group(1) == "+" else -1))


def relocs(obj):
    out = subprocess.run(["riscv32-esp-elf-readelf", "-rW", str(obj)], capture_output=True, text=True).stdout
    sec = None; rows = []
    for l in out.splitlines():
        m = re.match(r"Relocation section '([^']+)'", l)
        if m: sec = m.group(1); continue
        f = l.split()
        if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0] or ""):
            name = f[4] if len(f) > 4 else ""
            rows.append({"in": sec, "offset": f[0], "type": f[2], "sym": name, "addend": " ".join(f[5:])})
    return rows


def main():
    out_path, names = sys.argv[1], sys.argv[2:]
    idf = Path(os.environ["IDF_PATH"]) / "components"
    report = {n: {"defined_in": [], "references": [], "self": []} for n in names}
    with tempfile.TemporaryDirectory() as td:
        for rel in ARCHIVES:
            arch = idf / rel
            if not arch.exists():
                continue
            sub = Path(td) / rel.replace("/", "_"); sub.mkdir()
            for obj in members(arch, sub):
                syms = symbols(obj)
                rel_rows = relocs(obj)
                secs = section_names(obj)
                for n in names:
                    defs = [x for x in syms if x["name"] == n and x["ndx"] not in ("UND",)]
                    if defs:
                        report[n]["defined_in"].append(f"{Path(rel).name}({obj.name})")
                        d = defs[0]
                        sec = secs.get(d["ndx"], "")
                        lo, hi = d["value"], d["value"] + max(d["size"], 1)
                        # section symbol and .LANCHORn names of the defining section, with their values
                        anchors = {x["name"]: x["value"] for x in syms if x["ndx"] == d["ndx"]
                                   and (x["type"] == "SECTION" or x["name"].startswith(".LANCHOR"))}
                        anchors[sec] = 0  # readelf prints the section name for section-symbol relocations
                    for r in rel_rows:
                        hit = r["sym"] == n
                        if not hit and defs and r["sym"] in anchors:
                            tgt = anchors[r["sym"]] + addend(r["addend"])
                            hit = lo <= tgt < hi
                        if not hit:
                            continue
                        own = bool(defs) and r["in"] == ".rela" + sec and lo <= int(r["offset"], 16) < hi
                        (report[n]["self"] if own else report[n]["references"]).append(
                            {"archive": Path(rel).name, "member": obj.name, **r})
    Path(out_path).write_text(json.dumps(report, indent=1) + "\n")
    for n in names:
        print(n, "defined in", report[n]["defined_in"], "outside references:", len(report[n]["references"]))


if __name__ == "__main__":
    main()
