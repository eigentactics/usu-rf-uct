#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The pinned ESP32-S3 archives and their function bodies.

A body is identified by (archive SHA-256, member, executable section, start offset).  The start is
the offset of the function's first instruction; on Xtensa the section's literal pool precedes it,
so it is rarely 0.  Symbols at the same start are aliases of one entry.  Retail archives are
stripped of local symbols, so a static function has no symbol at all: its body is found by its
`entry` instruction in the section's instruction ranges (.xt.prop) and named after its section.

Usage: catalog.py [--rebuild]      rebuild (or check) s3-catalog.json against the pinned archives
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import functools
import hashlib
import json
import re
import sys

from . import insn, layout, objfile

TARGET = "ESP32-S3 ESP-IDF v6.1.1"
CATALOG = layout.HERE / "s3-catalog.json"
PINS = layout.PROTO / "inputs.sha256"
ROM_ELF_DIR = "~/.espressif/tools/esp-rom-elfs/20260528"


def _pins():
    archives, rom = {}, {}
    for line in PINS.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, rel = line.split()
        if rel.startswith("rom:"):
            rom[rel[4:]] = digest
        else:
            archives[rel.rsplit("/", 1)[-1]] = (rel, digest)
    return archives, rom


PINNED_ARCHIVES, PINNED_ROM = _pins()       # {"libcoexist.a": (path under $IDF_PATH, sha256)}, {rom elf: sha256}


def archive_path(name):
    return layout.idf_path() / PINNED_ARCHIVES[name][0]


@functools.lru_cache(maxsize=None)
def archive_blob(name):
    """The archive's bytes, held to the pin."""
    path = archive_path(name)
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != PINNED_ARCHIVES[name][1]:
        raise ValueError(f"wrong retail digest for {path}: {digest} is not the pinned {PINNED_ARCHIVES[name][1]}")
    return blob


@functools.lru_cache(maxsize=None)
def members(name):
    """{member: Obj} of a pinned archive."""
    out = {}
    for member, data in objfile.ar_members(archive_blob(name)):
        if member in out:
            raise ValueError(f"{name} has two members named {member}")
        out[member] = objfile.Obj(data)
    return out


def member_bytes(name, member):
    for label, data in objfile.ar_members(archive_blob(name)):
        if label == member:
            return data
    raise KeyError(f"{name} has no member {member}")


def c_name(name):
    return re.sub(r"[^0-9A-Za-z_]", "_", name)


def section_alias(member, section):
    """The C name under which a packet may refer to a retail section that has no symbol."""
    return c_name(section.lstrip("."))


def _bodies_of(archive, member, obj):
    properties = obj.property_ranges()
    out = []
    for section in obj.sections:
        if not section.executable or not section.size:
            continue
        symbols = {}
        for symbol in obj.symbols:
            if symbol.shndx == section.index and symbol.type == objfile.STT_FUNC and symbol.name:
                symbols.setdefault(symbol.value, []).append(symbol)
        ranges = insn.code_ranges(properties.get(section.index), section.size)
        code_end = max((hi for _, hi in ranges), default=section.size)
        covered = [(start, start + max(s.size for s in group)) for start, group in symbols.items()]
        starts = dict.fromkeys(symbols, True)
        for lo, hi in ranges:
            for instruction in insn.sweep(section.data, 0, lo, hi):
                if instruction.name == "entry" and not any(a <= instruction.pc < b for a, b in covered):
                    starts.setdefault(instruction.pc, False)
        ordered = sorted(starts)
        for position, start in enumerate(ordered):
            group = sorted(symbols.get(start, ()), key=lambda s: (s.bind != 1, s.name))
            if group:
                names, size = [s.name for s in group], max(s.size for s in group)
            else:
                stem = section.name[6:] if section.name.startswith(".text.") else f"{member[:-2]}{section.name}+{start:#x}"
                names = [stem]
                limit = ordered[position + 1] if position + 1 < len(ordered) else code_end
                last = [hi for lo, hi in ranges if start < hi <= limit]
                size = (max(last) if last else limit) - start
            out.append(dict(archive=archive, member=member, section=section.name, offset=start, size=size,
                            names=names, named=bool(group),
                            sha256=hashlib.sha256(section.data[start:start + size]).hexdigest()[:16]))
    return out


def scan(archive):
    """Every body of a pinned archive, in member and section order."""
    out = []
    for member, obj in members(archive).items():
        out.extend(_bodies_of(archive, member, obj))
    return out


def build_catalog(archives=None):
    names = list(archives or PINNED_ARCHIVES)
    bodies = [body for name in names for body in scan(name)]
    return dict(target=TARGET,
                archives={name: dict(path=PINNED_ARCHIVES[name][0], sha256=PINNED_ARCHIVES[name][1],
                                     members=len(members(name)), bodies=sum(b["archive"] == name for b in bodies))
                          for name in names},
                bodies=bodies)


def dumps(catalog):
    """One body per line, so the file diffs and greps well."""
    lines = ["{", f' "target": {json.dumps(catalog["target"])},', ' "archives": {']
    lines += [f'  {json.dumps(name)}: {json.dumps(row, sort_keys=True)}' + ("," if i + 1 < len(catalog["archives"]) else "")
              for i, (name, row) in enumerate(catalog["archives"].items())]
    lines += [" },", ' "bodies": [']
    lines += ["  " + json.dumps(body, sort_keys=True) + ("," if i + 1 < len(catalog["bodies"]) else "")
              for i, body in enumerate(catalog["bodies"])]
    lines += [" ]", "}"]
    return "\n".join(lines) + "\n"


@functools.lru_cache(maxsize=None)
def load():
    catalog = json.loads(CATALOG.read_text())
    if catalog["target"] != TARGET:
        raise ValueError(f"{CATALOG} is not the {TARGET} catalog")
    for name, row in catalog["archives"].items():
        if PINNED_ARCHIVES.get(name, (None, None))[1] != row["sha256"]:
            raise ValueError(f"{CATALOG}: {name} is not at the pinned digest; rebuild the catalog")
    return catalog


@functools.lru_cache(maxsize=None)
def _index():
    by_identity, by_name = {}, {}
    for body in load()["bodies"]:
        by_identity[(body["archive"], body["member"], body["section"], body["offset"])] = body
        for name in body["names"]:
            by_name.setdefault(name, []).append(body)
    return by_identity, by_name


def body(archive, member, section, offset):
    try:
        return _index()[0][(archive, member, section, offset)]
    except KeyError:
        raise KeyError(f"no body at {archive}:{member}:{section}+{offset:#x} in the S3 catalog") from None


def find(name, archive=None, member=None):
    """The one body with this name (optionally within an archive or member)."""
    found = [b for b in _index()[1].get(name, ()) if archive in (None, b["archive"]) and member in (None, b["member"])]
    if len(found) != 1:
        raise KeyError(f"{len(found)} bodies named {name!r}" + (f" in {archive}" if archive else ""))
    return found[0]


def identity(body):
    """[archive_sha256, member, section, offset]: the ledger and ready.json `body` field."""
    return [PINNED_ARCHIVES[body["archive"]][1], body["member"], body["section"], body["offset"]]


def instructions(body):
    """The body's instructions, decoded from the pinned bytes (addresses are section offsets)."""
    obj = members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    lo, hi = body["offset"], body["offset"] + body["size"]
    ranges = insn.code_ranges(obj.property_ranges().get(section.index), section.size)
    out = []
    for a, b in ranges:
        if a < hi and b > lo:
            out.extend(insn.sweep(section.data, 0, max(a, lo), min(b, hi)))
    return out


def branch_targets(body):
    """Offsets inside the body where an indirect jump may land: the code addresses that the
    member's data sections hold (jump tables are words in .rodata relocated against the text
    section), and the assembler's branch-target marks in .xt.prop."""
    obj = members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    lo, hi = body["offset"], body["offset"] + body["size"]
    out = {start for start, size, flags in obj.property_ranges().get(section.index, ())
           if flags & objfile.PROP_INSN and flags & objfile.PROP_BRANCH_TARGET and size and lo <= start < hi}
    for other in obj.sections:
        if other.kind in ("rodata", "data"):
            for reloc in obj.relocs(other):
                if reloc.type == objfile.R_XTENSA_32 and reloc.symbol.type == objfile.STT_SECTION and reloc.symbol.shndx == section.index:
                    target = int.from_bytes(other.data[reloc.offset:reloc.offset + 4], "little") + reloc.addend
                    if lo <= target < hi:
                        out.add(target)
    return sorted(out)


def args_read(body):
    """(argument registers the body reads before writing, analysis complete)."""
    return insn.args_read(instructions(body), body["offset"], branch_targets(body))


@functools.lru_cache(maxsize=None)
def global_symbols():
    """{name: (kind, size, archive, member)} for every global FUNC/OBJECT the pinned archives
    define; kind is "func" or "data".  Used to classify a member's undefined symbols."""
    out = {}
    for archive in PINNED_ARCHIVES:
        try:
            table = members(archive)
        except (OSError, ValueError):
            continue
        for member, obj in table.items():
            for symbol in obj.defined((objfile.STT_FUNC, objfile.STT_OBJECT)):
                if symbol.bind:
                    kind = "func" if symbol.type == objfile.STT_FUNC else "data"
                    out.setdefault(symbol.name, (kind, symbol.size, archive, member))
            for symbol in obj.symbols:            # tentative definitions (COMMON): data, sized by the symbol
                if symbol.shndx == 0xFFF2 and symbol.name and symbol.type == objfile.STT_OBJECT:
                    out.setdefault(symbol.name, ("data", symbol.size, archive, member))
    return out


@functools.lru_cache(maxsize=None)
def rom_symbols():
    """{name: address} from the ESP32-S3 ROM linker scripts of the pinned ESP-IDF."""
    out = {}
    pattern = re.compile(r"^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_][\w$]*)\s*=\s*(0x[0-9a-fA-F]+)\s*\)?\s*;")
    for path in sorted((layout.idf_path() / "components/esp_rom/esp32s3/ld").glob("*.ld")):
        for line in path.read_text().splitlines():
            match = pattern.match(line)
            if match:
                out.setdefault(match[1], int(match[2], 16))
    return out


def main():
    rebuild = "--rebuild" in sys.argv[1:]
    text = dumps(build_catalog())
    if rebuild:
        CATALOG.write_text(text)
    elif not CATALOG.is_file() or CATALOG.read_text() != text:
        raise SystemExit(f"{CATALOG.name} is stale; run catalog.py --rebuild")
    catalog = json.loads(text)
    for name, row in catalog["archives"].items():
        print(f"{name}: {row['members']} members, {row['bodies']} bodies, sha256 {row['sha256'][:12]}")
    print(f"{len(catalog['bodies'])} bodies, {sum(not b['named'] for b in catalog['bodies'])} without a symbol")


if __name__ == "__main__":
    main()
