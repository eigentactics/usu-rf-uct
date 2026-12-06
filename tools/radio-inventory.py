#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""List archive code bodies and unattributed executable bytes as TSV.

Pass original ESP32-C3 radio .a files as positional arguments. A reviewed
coverage label is attached only for an exact archive digest and body identity.
"""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


MANIFEST = Path(__file__).with_name("replacements.json")
ARCHIVE_MEMBER = re.compile(r"^File: .*\(([^()]+)\)$")
SECTION = re.compile(
    r"^\s*\[\s*(\d+)\]\s+(\S+)\s+\S+\s+[\da-f]+\s+[\da-f]+\s+([\da-f]+)\s+\S+\s+(\S+)"
)
FUNCTION = re.compile(
    r"^\s*\d+:\s+([\da-f]+)\s+(\S+)\s+FUNC\s+\S+\s+\S+\s+(\d+)\s+(\S+)$"
)


def members(archive):
    description = subprocess.check_output(
        ["readelf", "-WSs", archive], text=True, env={**os.environ, "LC_ALL": "C"}
    )
    member = None
    seen = set()
    for line in description.splitlines():
        match = ARCHIVE_MEMBER.match(line)
        if match:
            if member is not None:
                yield member, sections, functions
            member = match[1]
            if member in seen:
                raise ValueError(f"ambiguous duplicate member {member} in {archive}")
            seen.add(member)
            sections = {}
            functions = defaultdict(lambda: defaultdict(list))
        elif member is None:
            continue
        elif match := SECTION.match(line):
            index, name, size, flags = match.groups()
            if "X" in flags and int(size, 16):
                sections[index] = name, int(size, 16)
        elif match := FUNCTION.match(line):
            offset, size, index, name = match.groups()
            functions[index][int(offset, 16)].append((name, int(size, 0)))
    if member is None:
        raise ValueError(f"no ELF archive members in {archive}")
    yield member, sections, functions


def rows(archive, manifest):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    remaining = {
        k: v for k, v in manifest["entries"].items()
        if v.get("archive_sha256", manifest["archive"]["sha256"]) == digest
    }
    for member, sections, functions in members(archive):
        if len({name for name, _ in sections.values()}) != len(sections):
            raise ValueError(f"ambiguous executable section name in {member}")
        for index, (section, section_size) in sections.items():
            prefix = (archive.name, digest, member, section)
            covered_end = 0
            for offset, aliases in sorted(functions[index].items()):
                if covered_end < offset:
                    yield (*prefix, covered_end, offset - covered_end, "unattributed", "", "")
                size = max(length for _, length in aliases)
                if offset + size > section_size:
                    raise ValueError(f"symbol extends outside {member} {section}")
                names = sorted(name for name, _ in aliases)
                states = set()
                for name in names:
                    key = next((k for k in (f"{archive.name}::{name}@{member}", f"{archive.name}::{name}", f"btdm_flash::{name}", f"ble_mesh_lc::{name}@{member}", f"ble_mesh_lc::{name}", f"{name}@{member}", name) if k in remaining), name)
                    entry = remaining.get(key)
                    if entry and (member, section, offset) == (
                            entry["member"], entry["section"], entry["offset"]):
                        states.add(entry["coverage"])
                        del remaining[key]
                yield (*prefix, offset, size, "function", ",".join(names), ",".join(sorted(states)))
                covered_end = max(covered_end, offset + size)
            if covered_end < section_size:
                yield (*prefix, covered_end, section_size - covered_end, "unattributed", "", "")
    if remaining:
        raise ValueError(f"missing identities in pinned archive: {sorted(remaining)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("archive", "sha256", "member", "section", "offset", "bytes",
                     "kind", "aliases", "reviewed_coverage"))
    try:
        for archive in args.archives:
            writer.writerows(rows(archive, manifest))
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.exit(1, f"inventory failed: {err}\n")


if __name__ == "__main__":
    main()
