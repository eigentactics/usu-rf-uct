#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 snowball 07: who references each target body, by function, over every ESP32-C3 archive.

Like evidence/c3-snowball-06/reloc_search.py (lane 1's search), it reads every relocation in every
section of every pinned ESP32-C3 archive (readelf -rW). It also attributes each relocation to the
symbol that covers its offset in the relocating section (readelf -sW of the same object), so a
reference from a shared section (libpp's .wifi0iram.N, .wifislpiram.N, data tables) names the
function or data object that holds it, not just the section. On the target side, a relocation
naming `.text.<fn>` counts as a reference to <fn>; other section symbols are not resolved. In
the 17 pinned C3 archives (checked 2026-12-18) no relocation names a section symbol other than
`.L*` local labels and `.text.<fn>`, so nothing is missed by that.

    python3 -B evidence/c3-snowball-07/reloc_graph.py --targets FILE --known K1,K2,... --json OUT

Prints, per target, its referrers as ARCHIVE:OBJECT:SYMBOL (a function, or a data object such as a
callback table); OUT gets the same as JSON plus the known positives found.
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import tempfile

IDF = os.path.expanduser("~/esp/esp-idf")
BIN = glob.glob(os.path.expanduser("~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))[0]


def archives():
    return sorted(set(glob.glob(f"{IDF}/components/**/esp32c3*/**/*.a", recursive=True)
                      + glob.glob(f"{IDF}/components/**/lib/esp32c3/*.a", recursive=True)))


def symbols(obj):
    """{section index: [(value, size, name)]} and {section name: index} for one object."""
    out = subprocess.run([f"{BIN}/riscv32-esp-elf-readelf", "-SsW", obj], capture_output=True, text=True).stdout
    secidx, bysec = {}, collections.defaultdict(list)
    for line in out.splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", line)
        if m:
            secidx[m.group(2)] = m.group(1)
            continue
        f = line.split()
        if len(f) >= 8 and f[0].endswith(":") and f[6].isdigit() and f[3] in ("FUNC", "OBJECT", "NOTYPE"):
            name = f[7]
            if name.startswith(".L") or not name:
                continue
            bysec[f[6]].append((int(f[1], 16), int(f[2]), name))
    return bysec, secidx


def cover(bysec, idx, off):
    best = None
    for value, size, name in bysec.get(idx, []):
        if value <= off and (off < value + max(size, 1) or size == 0):
            if best is None or value > best[0]:
                best = (value, name)
    return best[1] if best else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--targets", required=True)
    ap.add_argument("--known", default="")
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    targets = set(open(a.targets).read().split())
    known = set(filter(None, a.known.split(",")))
    want = targets | known
    refs = collections.defaultdict(set)
    nobj = 0
    for arc in archives():
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["ar", "x", arc], cwd=tmp, check=True)
            for obj in sorted(os.listdir(tmp)):
                path = os.path.join(tmp, obj)
                nobj += 1
                rel = subprocess.run([f"{BIN}/riscv32-esp-elf-readelf", "-rW", path], capture_output=True,
                                     text=True).stdout
                if not any(w in rel for w in want):
                    continue
                bysec, secidx = symbols(path)
                sec = None
                for line in rel.splitlines():
                    m = re.match(r"Relocation section '\.rela(\S*)'", line)
                    if m:
                        sec = m.group(1)
                        continue
                    f = line.split()
                    if len(f) < 5 or not re.fullmatch(r"[0-9a-f]{8}", f[0]):
                        continue
                    sym = f[4]
                    target = sym[6:] if sym.startswith(".text.") else sym
                    if target not in want:
                        continue
                    referrer = cover(bysec, secidx.get(sec), int(f[0], 16)) or f"[{sec}]"
                    if referrer == target:
                        continue
                    refs[target].add(f"{os.path.basename(arc)}:{obj}:{referrer}")
    result = {"archives": len(archives()), "objects": nobj,
              "known_positives": {k: sorted(refs.get(k, ())) for k in sorted(known)},
              "referrers": {t: sorted(refs.get(t, ())) for t in sorted(targets)}}
    open(a.json, "w").write(json.dumps(result, indent=1) + "\n")
    print("archives", result["archives"], "objects", nobj)
    for k, v in result["known_positives"].items():
        print("known", k, len(v), v[:3])
    print("targets with referrers:", sum(1 for t in targets if refs.get(t)), "of", len(targets))


if __name__ == "__main__":
    main()
