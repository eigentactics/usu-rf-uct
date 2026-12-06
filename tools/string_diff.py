#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33"]
# ///
"""Compare the string literals each reconstructed function references with retail.

The RV32 oracles stub wifi_log and compare memory and calls, not the text of
log messages, so a reconstruction can log different words than retail. This
collects, per function, the NUL-terminated strings reached through relocations
(log formats, tags, assert file names) in the pinned retail archive and in the
compiled C objects of a firmware build, and reports functions whose sets differ.

    uv run --script tools/string_diff.py --build local/cumulative-check/removed \\
        --output local/string-diff.json
    uv run --script tools/string_diff.py --build local/cumulative-check/removed \
        --archive ~/esp/esp-idf/components/esp_phy/lib/esp32c3/libphy.a \
        --output local/string-diff-phy.json
"""
import argparse
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

STOCK = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a"
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")


def strings_by_function(data, owner=None):
    elf = ELFFile(io.BytesIO(data))
    symtab = elf.get_section_by_name(".symtab")
    if symtab is None:
        return {}
    # Function symbols per section, so a section holding several functions
    # (.iram1, .text without -ffunction-sections) attributes each relocation to
    # the function whose [value, value + size) contains it.
    funcs = defaultdict(list)
    for sym in symtab.iter_symbols():
        if sym["st_info"]["type"] == "STT_FUNC" and sym["st_shndx"] not in ("SHN_UNDEF", "SHN_ABS"):
            funcs[sym["st_shndx"]].append((sym["st_value"], sym["st_size"], SUFFIX.sub("", sym.name)))

    def function_at(index, offset):
        for value, size, name in funcs.get(index, ()):
            if value <= offset < value + max(size, 1):
                return name
        return funcs[index][0][2] if funcs.get(index) else None
    found = defaultdict(set)
    for section in elf.iter_sections():
        if not isinstance(section, RelocationSection):
            continue
        target_index = section["sh_info"]
        if owner is None and target_index not in funcs:
            continue
        for reloc in section.iter_relocations():
            function = owner or function_at(target_index, reloc["r_offset"])
            sym = symtab.get_symbol(reloc["r_info_sym"])
            if sym["st_shndx"] in ("SHN_UNDEF", "SHN_ABS", "SHN_COMMON"):
                continue
            target = elf.get_section(sym["st_shndx"])
            if not target.name.startswith(".rodata") or target["sh_type"] == "SHT_NOBITS":
                continue
            offset = sym["st_value"] + reloc["r_addend"]
            blob = target.data()
            if offset >= len(blob):
                continue
            end = blob.find(b"\0", offset)
            text = blob[offset:end if end >= 0 else len(blob)]
            # Keep printable text only: lookup tables also live in .rodata.
            if len(text) >= 3 and all(32 <= b < 127 or b in (9, 10) for b in text):
                found[function].add(text.decode())
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--objects", type=Path,
                        help="directory of compiled reconstruction objects (*.c.obj or *.o) instead of a firmware build")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=STOCK,
                        help="pinned retail archive to compare with (default libnet80211.a)")
    args = parser.parse_args()
    retail = defaultdict(set)
    members = subprocess.run(["ar", "t", str(args.archive)], capture_output=True, text=True, check=True).stdout.split()
    for member in members:
        data = subprocess.run(["ar", "p", str(args.archive), member], capture_output=True, check=True).stdout
        for fn, texts in strings_by_function(data).items():
            retail[fn] |= texts
    # Every compiled reconstruction counts, including one that references no
    # strings at all: an empty placeholder format ("") is shorter than the
    # three-character minimum and would otherwise hide the function.
    source = defaultdict(set)
    objdir = args.objects or (args.build / "esp-idf/main/CMakeFiles/__idf_main.dir/rate_helpers")
    for obj in sorted([*objdir.glob("*.c.obj"), *objdir.glob("*.o")]):
        stem = obj.name.split(".", 1)[0].replace("_part_0", "")
        source[stem] |= set()
        for texts in strings_by_function(obj.read_bytes(), owner=stem).values():
            source[stem] |= texts
    rows = []
    for fn in sorted(set(retail) & set(source)):
        if retail[fn] != source[fn]:
            rows.append(dict(function=fn, retail_only=sorted(retail[fn] - source[fn]),
                             source_only=sorted(source[fn] - retail[fn])))
    compared = len(set(retail) & set(source))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(compared=compared, differing=rows), indent=1) + "\n")
    print(f"{compared} functions compared, {len(rows)} reference different strings -> {args.output}")
    for row in rows[:15]:
        print(f"  {row['function']}: retail {row['retail_only'][:2]} / source {row['source_only'][:2]}")


if __name__ == "__main__":
    main()
