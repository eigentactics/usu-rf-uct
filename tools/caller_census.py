#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Static caller census for one pinned ESP32-C3 archive's ledger bodies (C3 snowball lane).

For every ledger entry of --archive it records, as evidence for a reach plan or for a proposed
"no caller on C3" disposition (evidence/c3-snowball-01):

  callers     every relocation that names the body, in any section of any pinned C3 archive
              (esp_phy, the BT controller IRAM and flash archives, coexist, the Wi-Fi archives,
              openthread), attributed to the function (or data section) whose section holds it;
              section-relative relocations against the body's own section count too
  roots       the transitive callers that nothing in the archives calls (HCI handlers and the like
              are dispatched through tables in ROM or rodata, so they appear here as roots)
  idf_refs    word matches in ESP-IDF's components/ and examples/ C, C++, header, ld and lf files
              (outside the prebuilt lib directories) for the body and for each of its roots
  rom_ld      lines of the C3 ROM linker scripts (and bt/esp_phy ld files) naming the body
  rom_elf     the body's address in each esp32c3 ROM ELF, if it has one

It reads only the SDK; nothing is linked or run. The Kconfig/CMake gates that decide whether a
caller is built for the C3 are not machine-checked here: the evidence README states them.

    . $IDF_PATH/export.sh
    python3 -B tools/caller_census.py --archive libbtbb.a --json evidence/c3-snowball-01/census.json
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_SUFFIXES = (".c", ".h", ".cpp", ".cc", ".ld", ".lf")


def archives(idf):
    found = set(glob.glob(f"{idf}/components/*/lib/esp32c3/*.a"))
    found |= set(glob.glob(f"{idf}/components/bt/controller/lib_esp32c3_family/esp32c3/*.a"))
    found |= set(glob.glob(f"{idf}/components/bt/esp_ble_mesh/lib/esp32c3/**/*.a", recursive=True))
    return sorted(found)


def tool(name):
    hits = sorted(Path.home().glob(f".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-{name}"))
    if not hits:
        sys.exit(f"riscv32-esp-elf-{name} not found under ~/.espressif (source export.sh)")
    return str(hits[-1])


def section_owners(objdump, archive):
    """{(member, section): [function or object symbols defined in it]}."""
    out = subprocess.run([objdump, "-t", archive], capture_output=True, text=True, errors="replace").stdout
    owners = collections.defaultdict(list)
    member = None
    for line in out.splitlines():
        m = re.match(r"^(\S+\.o):\s+file format", line)
        if m:
            member = m.group(1)
            continue
        # 00000000 g     F .text.foo	00000020 foo
        m = re.match(r"^[0-9a-f]+\s+([lgw! ]{1,2})\s*([FO]?)\s+(\S+)\s+[0-9a-f]+\s+(\S+)$", line)
        if m and m.group(2) in ("F", "O"):
            owners[(member, m.group(3))].append(m.group(4))
    return owners


def relocations(objdump, archive):
    """Yield (member, section, reloc type, target) for every relocation in the archive."""
    out = subprocess.run([objdump, "-r", archive], capture_output=True, text=True, errors="replace").stdout
    member = section = None
    for line in out.splitlines():
        m = re.match(r"^(\S+\.o):\s+file format", line)
        if m:
            member = m.group(1)
            continue
        m = re.match(r"^RELOCATION RECORDS FOR \[(.+)\]:", line)
        if m:
            section = m.group(1)
            continue
        f = line.split()
        if len(f) >= 3 and f[1].startswith("R_RISCV"):
            yield member, section, f[1], re.sub(r"[+-]0x[0-9a-f]+$", "", f[2])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", required=True, help="ledger archive name, e.g. libbtbb.a")
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--idf", default=os.environ.get("IDF_PATH"))
    args = ap.parse_args()
    if not args.idf:
        sys.exit("IDF_PATH not set (source export.sh) and no --idf")
    idf = Path(args.idf)
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    bodies = sorted({key.split("::")[-1].split("@")[0] for key, entry in ledger.items()
                     if Path(entry.get("archive", "libnet80211.a")).name == args.archive})  # no archive field: libnet80211 (rom_override.py)
    if not bodies:
        sys.exit(f"no ledger entries for {args.archive}")
    objdump = tool("objdump")
    nm = tool("nm")

    # Reverse call graph over every pinned archive (all symbols, so roots can be walked).
    rev = collections.defaultdict(set)
    section_of = {}
    for path in archives(idf):
        name = os.path.relpath(path, idf / "components")
        owners = section_owners(objdump, path)
        for (member, section), syms in owners.items():
            for sym in syms:
                section_of.setdefault(sym, section)
        for member, section, rtype, target in relocations(objdump, path):
            callers = owners.get((member, section)) or [f"{member}:{section}"]
            for caller in callers:
                if caller != target:
                    rev[target].add((name, member, caller, section, rtype))
    # Section-relative references (.text.<body> + offset) count as references to the body.
    for body in bodies:
        sect = section_of.get(body)
        if sect and sect in rev:
            rev[body] |= {r for r in rev[sect] if r[2] != body}

    def roots_of(body):
        seen, roots, frontier = {body}, set(), [body]
        while frontier:
            node = frontier.pop()
            callers = {r[2] for r in rev.get(node, ())}
            if not callers and node != body:
                roots.add(node)
            for caller in callers - seen:
                seen.add(caller)
                frontier.append(caller)
        return sorted(roots)

    # ESP-IDF sources outside the prebuilt libs.
    texts = []
    for base in ("components", "examples"):
        for dirpath, dirnames, filenames in os.walk(idf / base):
            dirnames[:] = [d for d in dirnames if d not in ("lib", ".git")]
            for fn in filenames:
                if fn.endswith(SOURCE_SUFFIXES):
                    p = Path(dirpath) / fn
                    try:
                        texts.append((str(p.relative_to(idf)), p.read_text(errors="replace")))
                    except OSError:
                        pass

    # An index from each identifier-like token to the files holding it, so a name is searched only
    # in files that contain every part of it, and a cache, since many bodies share roots (libphy:
    # hundreds of bodies, each with many roots). Results are the same as searching every file.
    index = collections.defaultdict(set)
    for i, (_, text) in enumerate(texts):
        for token in set(re.findall(r"[A-Za-z0-9_]+", text)):
            index[token].add(i)
    cache = {}

    def idf_refs(name):
        if name in cache:
            return cache[name]
        parts = re.findall(r"[A-Za-z0-9_]+", name)
        candidates = set.intersection(*(index.get(part, set()) for part in parts)) if parts else set()
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])")
        hits = []
        for i in sorted(candidates):
            rel, text = texts[i]
            if pattern.search(text):
                for number, line in enumerate(text.splitlines(), 1):
                    if pattern.search(line):
                        hits.append(f"{rel}:{number}: {line.strip()[:160]}")
        cache[name] = hits
        return hits

    rom_ld = collections.defaultdict(list)
    ld_files = sorted(glob.glob(f"{idf}/components/esp_rom/esp32c3/ld/*.ld"))
    ld_files += sorted(glob.glob(f"{idf}/components/bt/**/*.ld", recursive=True))
    ld_files += sorted(glob.glob(f"{idf}/components/esp_phy/**/*.ld", recursive=True))
    for ld in ld_files:
        for number, line in enumerate(Path(ld).read_text(errors="replace").splitlines(), 1):
            for body in bodies:
                if re.search(rf"\b{re.escape(body)}\b", line):
                    rom_ld[body].append(f"{os.path.relpath(ld, idf)}:{number}: {line.strip()}")
    rom_elf = {}
    elves = sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/esp32c3_rev*_rom.elf"))
    for elf in elves:
        out = subprocess.run([nm, str(elf)], capture_output=True, text=True).stdout
        names = {parts[-1]: parts[0] for parts in (l.split() for l in out.splitlines()) if len(parts) >= 2}
        rom_elf[elf.name] = {b: names[b] for b in bodies if b in names}

    # No local paths in the output (it is committed evidence): the SDK is the pinned one.
    result = {"archive": args.archive, "idf": "ESP-IDF v6.1.1 as pinned by sdk/esp-idf.lock (sdk/fetch-and-verify.sh)",
              "bodies": {},
              "archives_searched": [os.path.relpath(a, idf) for a in archives(idf)],
              "idf_trees_searched": ["components", "examples"], "idf_suffixes": list(SOURCE_SUFFIXES),
              "rom_ld_searched": [os.path.relpath(l, idf) for l in ld_files],
              "rom_elfs_searched": [e.name for e in elves]}
    for body in bodies:
        callers = sorted({f"{a}:{m}:{c}" for a, m, c, s, t in rev.get(body, ())})
        roots = roots_of(body)
        result["bodies"][body] = {
            "callers": callers,
            "roots": roots,
            "idf_refs": idf_refs(body),
            "root_idf_refs": {r: idf_refs(r) for r in roots},
            "rom_ld": rom_ld.get(body, []),
            "rom_elf": {e: a[body] for e, a in rom_elf.items() if body in a},
        }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(f"caller_census: {len(bodies)} bodies of {args.archive}; "
          f"{sum(1 for b in result['bodies'].values() if not b['callers'] and not b['idf_refs'])} with no caller "
          f"in the archives or ESP-IDF sources", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
