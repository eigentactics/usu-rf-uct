#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Prove two linked images identical (archive-out milestones, fixtures/archive-out-*).

An archive that contributes no input section to a removed image should leave the image unchanged
when it is taken off the link line (tools/archive-out/archive_out.cmake). Two images built
from the same tree in the same build directory path count as identical when all of these match:

- the ELF entry point;
- every allocated section's name, address, size and type, and the bytes of every section with
  contents;
- the symbol table: every defined symbol's name, value, size, type and binding (local symbols
  included, keyed by name and value).

The only allowed difference is the compile time and date esp_app_format writes into
esp_app_desc_t (`time`, offset 80, 16 bytes; `date`, offset 96, 16 bytes), which differ between
any two builds. Any other byte, size, address or symbol difference fails, and differing bytes are
attributed to the symbols covering them.

Paired board runs are not needed for an identical pair (integrator ruling, 2026-12-01): the
same bytes on the same rig run the same.

    python3 -B tools/archive-out/image_identity.py BASE.elf OUT.elf [--json REPORT.json]

Exit 0 if identical apart from the allowlist, 1 otherwise.
"""
import argparse
import bisect
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

APP_DESC = "esp_app_desc"
# esp_app_desc_t (components/esp_app_format/include/esp_app_desc.h): char time[16] at 80,
# char date[16] at 96. Nothing else in the struct may differ.
APP_DESC_ALLOWED = range(80, 112)


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def read_elf(path):
    """{entry, sections: {name: (type, address, size, bytes or None)},
    symbols: {(name, value): (size, type, bind, section index)}}."""
    path = Path(path)
    header = subprocess.check_output([tool("readelf"), "-h", str(path)], text=True)
    entry = next(int(line.split()[-1], 16) for line in header.splitlines() if "Entry point address" in line)
    data = path.read_bytes()
    sections = {}
    for line in subprocess.check_output([tool("readelf"), "-S", "-W", str(path)], text=True).splitlines():
        parts = line.replace("[ ", "[").split()
        if len(parts) < 8 or not parts[0].startswith("[") or parts[0] == "[Nr]":
            continue
        name, kind, addr, offset, size, flags = parts[1], parts[2], parts[3], parts[4], parts[5], parts[7]
        if "A" not in flags:
            continue
        size, offset = int(size, 16), int(offset, 16)
        sections[name] = (kind, int(addr, 16), size, None if kind == "NOBITS" else data[offset:offset + size])
    symbols = {}
    for line in subprocess.check_output([tool("readelf"), "-s", "-W", str(path)], text=True).splitlines():
        parts = line.split()
        # Num: Value Size Type Bind Vis Ndx Name
        if len(parts) == 8 and parts[0][:-1].isdigit() and parts[0].endswith(":") and parts[6] != "UND":
            symbols[(parts[7], int(parts[1], 16))] = (int(parts[2], 0), parts[3], parts[4], parts[6])
    return {"entry": entry, "sections": sections, "symbols": symbols}


def compare(base, out, allow_symbol_meta=()):
    """Compare two read_elf() results. Returns a report whose "identical" is True only when every
    difference lies inside esp_app_desc's time and date fields, or is an st_type/st_size difference
    of a symbol named in allow_symbol_meta (value, binding and section index still equal)."""
    problems = []
    allowed_meta = []
    allowed = 0
    if base["entry"] != out["entry"]:
        problems.append(f"entry point {base['entry']:#x} != {out['entry']:#x}")

    names_a, names_b = set(base["sections"]), set(out["sections"])
    for name in sorted(names_a - names_b):
        problems.append(f"section {name} only in base")
    for name in sorted(names_b - names_a):
        problems.append(f"section {name} only in out")

    app_desc = [(v, s[0]) for (n, v), s in out["symbols"].items() if n == APP_DESC]
    app_desc_addr = app_desc[0][0] if len(app_desc) == 1 else None
    by_address = sorted((v, s[0], n) for (n, v), s in out["symbols"].items())
    starts = [r[0] for r in by_address]

    def owner(address):
        i = bisect.bisect_right(starts, address) - 1
        while i >= 0:
            value, size, name = by_address[i]
            if value <= address < value + max(size, 1):
                return name
            i -= 1
        return f"(no symbol @{address:#x})"

    for name in sorted(names_a & names_b):
        kind_a, addr_a, size_a, bytes_a = base["sections"][name]
        kind_b, addr_b, size_b, bytes_b = out["sections"][name]
        if (kind_a, addr_a, size_a) != (kind_b, addr_b, size_b):
            problems.append(f"section {name}: {kind_a} {addr_a:#x}+{size_a} != {kind_b} {addr_b:#x}+{size_b}")
            continue
        if bytes_a == bytes_b:
            continue
        by_symbol = {}
        for i, (x, y) in enumerate(zip(bytes_a, bytes_b)):
            if x == y:
                continue
            address = addr_b + i
            if app_desc_addr is not None and address - app_desc_addr in APP_DESC_ALLOWED:
                allowed += 1
                continue
            symbol = owner(address)
            by_symbol[symbol] = by_symbol.get(symbol, 0) + 1
        for symbol, count in sorted(by_symbol.items(), key=lambda kv: -kv[1]):
            problems.append(f"section {name}: {count} byte(s) differ in {symbol}")

    syms_a, syms_b = base["symbols"], out["symbols"]
    only_a = sorted(set(syms_a) - set(syms_b))
    only_b = sorted(set(syms_b) - set(syms_a))
    for name, value in only_a[:20]:
        problems.append(f"symbol {name}@{value:#x} only in base")
    for name, value in only_b[:20]:
        problems.append(f"symbol {name}@{value:#x} only in out")
    if len(only_a) > 20 or len(only_b) > 20:
        problems.append(f"... {len(only_a)} symbol(s) only in base, {len(only_b)} only in out")
    for key in sorted(set(syms_a) & set(syms_b)):
        if syms_a[key] == syms_b[key]:
            continue
        (size_a, type_a, bind_a, ndx_a), (size_b, type_b, bind_b, ndx_b) = syms_a[key], syms_b[key]
        # A named exemption (integrator ruling #839): only st_type and st_size may differ; the name
        # and value are the key, and binding and section index must still be equal.
        if key[0] in allow_symbol_meta and (bind_a, ndx_a) == (bind_b, ndx_b):
            allowed_meta.append(f"{key[0]}@{key[1]:#x}: {syms_a[key]} -> {syms_b[key]}")
            continue
        problems.append(f"symbol {key[0]}@{key[1]:#x}: {syms_a[key]} != {syms_b[key]}")

    return {"identical": not problems, "problems": problems, "allowed_app_desc_bytes": allowed,
            "allowed_symbol_meta": allowed_meta,
            "sections": len(names_a & names_b), "symbols": len(set(syms_a) & set(syms_b))}


# ESP app image (esptool elf2image, ESP32-C3): 24-byte header (byte 1: segment count; byte 23:
# hash_appended), then segments of an 8-byte (load address, length) header and data, then padding
# to 16 bytes whose last byte is the checksum (0xEF XOR every segment data byte), then, with
# hash_appended, a 32-byte SHA-256 of everything before it.
APP_DESC_ELF_SHA = range(144, 176)  # esp_app_desc_t.app_elf_sha256: esptool writes the ELF's hash


def parse_bin(data):
    count, hash_appended = data[1], data[23] == 1
    pos, segments = 24, []
    for _ in range(count):
        address = int.from_bytes(data[pos:pos + 4], "little")
        length = int.from_bytes(data[pos + 4:pos + 8], "little")
        segments.append((address, pos + 8, length))
        pos += 8 + length
    checksum_at = (pos // 16) * 16 + 15
    checksum = 0xEF
    for _, start, length in segments:
        for byte in data[start:start + length]:
            checksum ^= byte
    digest_at = checksum_at + 1 if hash_appended else None
    return {"segments": segments, "checksum_at": checksum_at, "checksum_ok": data[checksum_at] == checksum,
            "digest_at": digest_at,
            "digest_ok": (not hash_appended or
                          hashlib.sha256(data[:digest_at]).digest() == data[digest_at:digest_at + 32]),
            "length": len(data)}


def compare_bin(base, out, app_desc_addr):
    """Compare two app images byte for byte. Differences may lie only in esp_app_desc's time/date,
    its app_elf_sha256 (the ELF files differ whenever time/date does), the checksum byte and the
    appended digest; the checksum and digest must be valid in both, i.e. derived from the rest."""
    problems = []
    a, b = parse_bin(base), parse_bin(out)
    if len(base) != len(out):
        problems.append(f"bin length {len(base)} != {len(out)}")
    if [(s[0], s[2]) for s in a["segments"]] != [(s[0], s[2]) for s in b["segments"]]:
        problems.append("bin segment layout differs")
    for name, info in (("base", a), ("out", b)):
        if not info["checksum_ok"]:
            problems.append(f"{name} bin checksum invalid")
        if not info["digest_ok"]:
            problems.append(f"{name} bin appended SHA-256 invalid")
    if problems:
        return {"identical": False, "problems": problems, "derived_bytes": 0}
    allowed = set()
    for address, start, length in b["segments"]:
        if app_desc_addr is not None and address <= app_desc_addr < address + length:
            offset = start + app_desc_addr - address
            allowed |= {offset + i for i in APP_DESC_ALLOWED} | {offset + i for i in APP_DESC_ELF_SHA}
    allowed.add(b["checksum_at"])
    if b["digest_at"] is not None:
        allowed |= set(range(b["digest_at"], b["digest_at"] + 32))
    stray = [i for i, (x, y) in enumerate(zip(base, out)) if x != y and i not in allowed]
    if stray:
        problems.append(f"bin: {len(stray)} byte(s) differ outside the derived fields, first at {stray[0]:#x}")
    derived = sum(1 for i, (x, y) in enumerate(zip(base, out)) if x != y and i in allowed)
    return {"identical": not problems, "problems": problems, "derived_bytes": derived}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--allow-symbol-meta", action="append", default=[], metavar="NAME",
                        help="per-archive, per-name exemption (ruling #839): this symbol's st_type/st_size "
                             "may differ; list it with its reason in the milestone README")
    parser.add_argument("--bin", nargs=2, type=Path, metavar=("BASE.bin", "OUT.bin"),
                        help="also compare the flashed app images (required with --allow-symbol-meta)")
    args = parser.parse_args()
    if args.allow_symbol_meta and not args.bin:
        parser.error("--allow-symbol-meta needs --bin (the flashed image cross-check, ruling #839)")
    if any(ch in name for name in args.allow_symbol_meta for ch in "*?["):
        parser.error("--allow-symbol-meta takes exact names, no wildcards")
    base_elf, out_elf = read_elf(args.base), read_elf(args.out)
    report = compare(base_elf, out_elf, set(args.allow_symbol_meta))
    if args.bin:
        app_desc = [v for (n, v) in out_elf["symbols"] if n == APP_DESC]
        report["bin"] = compare_bin(args.bin[0].read_bytes(), args.bin[1].read_bytes(),
                                    app_desc[0] if len(app_desc) == 1 else None)
        if not report["bin"]["identical"]:
            report["identical"] = False
            report["problems"] += report["bin"]["problems"]
    report.update(base=str(args.base), out=str(args.out))
    verdict = "IDENTICAL" if report["identical"] else "DIFFERENT"
    print(f"{verdict}: {report['sections']} allocated sections, {report['symbols']} symbols compared; "
          f"{report['allowed_app_desc_bytes']} allowed esp_app_desc time/date byte(s) differ")
    for item in report["allowed_symbol_meta"]:
        print(f"  allowed (--allow-symbol-meta): {item}")
    if args.bin:
        print(f"  bin: {'identical' if report['bin']['identical'] else 'DIFFERENT'} apart from "
              f"{report['bin']['derived_bytes']} derived byte(s) (app desc time/date/elf sha, checksum, digest)")
    for problem in report["problems"][:40]:
        print(f"  {problem}")
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n")
    return 0 if report["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
