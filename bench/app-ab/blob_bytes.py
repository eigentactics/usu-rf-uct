#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count the bytes each prebuilt (retail) radio archive still contributes to a linked image.

link_owners.py proves that every *ledger* function in the image comes from libmain. This is
the complementary whole-image view: it walks every input section in the linker map and sums,
per retail archive, the bytes it contributes by kind (code, rodata, data, bss). An image whose
Wi-Fi stack is fully reconstructed has zero code bytes from the Wi-Fi archives.

    python3 -B bench/app-ab/blob_bytes.py BUILD_DIR [--json OUT] [--require-no-wifi-code]
        [--inventory] [--sections] [--require-out ARCHIVE ...]

--inventory adds the archive-level view (fixtures/archive-out-01) for every pinned archive in
sdk/c3-radio-archives.sha256, at three levels: on the link line (a LOAD of the stock archive
or of a build-wifi-archive.py copy under wifi-abi/), members the linker pulled in (the map's
"Archive member included" table), and bytes still allocated after --gc-sections (the existing
per-kind totals). --sections also lists every allocated input section of each pinned archive, so
a caller can attribute the remaining bytes to symbols. --require-out ARCHIVE... (an archive-out
build, tools/archive-out/archive_out.cmake) exits 1 unless each named archive is absent at all
three levels: not LOADed (stock or copy), no member pulled, and no input section, allocated or
discarded.

Merged strings (fixtures/archive-out-01, integrator ruling #866). ld merges every SHF_MERGE|
SHF_STRINGS input section (.rodata.*.str1.4) into one output block, and the map lists that block
under its *first* contributor with the whole merged size, and every later contributor with size
0. So the per-input-section totals can neither see a retail string that our C reaches nor
attribute a merged block to the right archive. Map sizes of .str* merge sections are therefore
never counted. Instead, for every retail member the map shows as pulled, the symbols defined in
that member's merge-string sections are read from the LOADed archive (readelf), and each one the
final ELF defines is reported as merged rodata of that archive, sized from the retail bytes up to
and including the NUL. (Retail code reaches its own strings through section-relative relocations
without symbols; that code is already counted as code bytes. C can reach a retail string only
through a symbol, such as the w59_<member>_LCn anchors remove-getter-bodies.py globalizes.)
--require-no-code, --require-no-wifi-code (Wi-Fi archives) and --require-out fail on any merged
retail string, and the check fails closed: with retail members pulled and no ELF or toolchain,
the run errors (exit 2) instead of skipping it.
"""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

# Archives shipped prebuilt in components/esp_wifi/lib, esp_phy/lib and esp_coex/lib for the C3.
WIFI = ("libnet80211.a", "libpp.a", "libcore.a", "libespnow.a", "libmesh.a", "libsmartconfig.a",
        "libwapi.a", "libphy.a", "libcoexist.a", "libbtbb.a")
OTHER = ("libbtdm_app.a",)
ROOT = Path(__file__).resolve().parent.parent.parent
PINNED_LIST = ROOT / "tools" / "c3-radio-archives.sha256"
OBJECT = re.compile(r"(?:^|/)(lib[A-Za-z0-9_]+\.a)\((.+)\)$")
LINE = re.compile(r"^ (\S+)?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*)$")
# A merge-string input section (.rodata.foo.str1.4, .rodata.str1.1, .srodata.str1.4 ...).
MERGE_STRINGS = re.compile(r"\.str\d+\.\d+$")


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def kind(section):
    if section.startswith((".rodata", ".srodata")):
        return "rodata"
    if section.startswith((".data", ".sdata", ".dram")):
        return "data"
    if section.startswith((".bss", ".sbss", "COMMON", ".noinit")):
        return "bss"
    return "code"


def retail(source):
    """The archive name when the object comes from a pinned prebuilt archive, else None."""
    match = OBJECT.search(source)
    if not match:
        return None
    if "/lib/esp32c3/" in source or "/lib_esp32c3_family/" in source or source.startswith("wifi-abi/") \
            or "/wifi-abi/" in source:
        return match[1]
    return None


def pinned(path=PINNED_LIST):
    """Pinned archive keys in list order: the basename, or log_compressed/<basename> for the
    second BLE mesh archive (the same key link_owners.py uses)."""
    keys = []
    for line in path.read_text().splitlines():
        if line.strip():
            keys.append(archive_key(line.split()[1]))
    return keys


def archive_key(path):
    """The pinned-archive key for an archive path (stock, wifi-abi/ copy or IDF lib path)."""
    name = path.rstrip("/").split("/")[-1]
    return "log_compressed/" + name if "log_compressed" in path else name


def archive_view(map_text, keys):
    """Per pinned archive: LOADed paths, members pulled in, and discarded input sections."""
    head, _, rest = map_text.partition("Discarded input sections\n")
    included = head.split("Archive member included to satisfy reference by file (symbol)\n", 1)[-1]
    discarded, _, after = rest.partition("Memory Configuration\n")
    view = {k: {"loaded": [], "pulled": set(), "discarded_sections": 0, "discarded_bytes": 0} for k in keys}

    def owner(source):
        match = OBJECT.search(source)
        if not match or retail(source) is None:
            return None, None
        key = archive_key(source[:match.end(1)])
        return (key, match[2]) if key in view else (None, None)

    for line in included.splitlines():
        if line and not line.startswith(" "):
            key, member = owner(line.strip())
            if key:
                view[key]["pulled"].add(member)
    pending = None
    for line in discarded.splitlines():
        alone = re.match(r"^ (\.\S+|COMMON)$", line)
        if alone:
            pending = alone[1]
            continue
        match = LINE.match(line)
        if match and match[4].strip().endswith(")"):
            key, _ = owner(match[4].strip())
            if key:
                view[key]["discarded_sections"] += 1
                view[key]["discarded_bytes"] += int(match[3], 16)
        pending = None
    for line in after.splitlines():
        if line.startswith("LOAD "):
            path = line[5:].strip()
            loaded = view.get(archive_key(path), {}).get("loaded")
            # Inside --start-group/--end-group the same archive is LOADed once per pass; count it once.
            if path.endswith(".a") and retail(path + "(x)") is not None and loaded is not None \
                    and path not in loaded:
                loaded.append(path)
    return view


def pulled_members(map_text):
    """Sorted [(archive path as the map spells it, member)] of pinned retail members the map's
    "Archive member included" table shows as pulled."""
    head = map_text.partition("Discarded input sections\n")[0]
    included = head.split("Archive member included to satisfy reference by file (symbol)\n", 1)[-1]
    out = set()
    for line in included.splitlines():
        if line and not line.startswith(" "):
            source = line.strip()
            match = OBJECT.search(source)
            if match and retail(source) is not None:
                out.add((source[:match.end(1)], match[2]))
    return sorted(out)


def merge_string_symbols(archive):
    """{member: {symbol: (section index, value)}} for symbols defined in SHF_MERGE|SHF_STRINGS
    sections of every member of a static archive, plus {member: {index: file offset}}."""
    text = subprocess.check_output([tool("readelf"), "-S", "-s", "-W", str(archive)], text=True,
                                   stderr=subprocess.DEVNULL)
    symbols, offsets, member, merge = {}, {}, None, set()
    section_row = re.compile(r"^\s*\[\s*(\d+)\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+([0-9a-f]+)\s+[0-9a-f]+\s+"
                             r"[0-9a-f]+\s+([A-Za-z]*)\s+\d+\s+\d+\s+\d+$")
    for line in text.splitlines():
        head = re.match(r"^File: .*\((.+)\)$", line)
        if head:
            member, merge = head[1], set()
            symbols.setdefault(member, {})
            offsets.setdefault(member, {})
            continue
        if member is None:
            continue
        row = section_row.match(line)
        if row:
            if "M" in row[4] and "S" in row[4] and "A" in row[4]:
                merge.add(int(row[1]))
                offsets[member][int(row[1])] = int(row[3], 16)
            continue
        parts = line.split()
        # Num: Value Size Type Bind Vis Ndx Name
        if (len(parts) == 8 and parts[0][:-1].isdigit() and parts[6].isdigit()
                and int(parts[6]) in merge and parts[3] not in ("SECTION", "FILE")):
            symbols[member][parts[7]] = (int(parts[6]), int(parts[1], 16))
    return symbols, offsets


def string_size(data, offset):
    """Bytes of the NUL-terminated string at offset, NUL included."""
    end = data.find(b"\0", offset)
    return (end if end >= 0 else len(data)) + 1 - offset


def merged_retail(pulled, elf_symbols):
    """Pure core of the merged-string check. pulled maps (archive key, member) to {symbol: size}
    for the symbols in that retail member's merge-string sections; elf_symbols is the set of
    symbols the final ELF defines. Returns sorted [(archive key, member, symbol, size)] of the
    retail strings the image links, attributed to their own archive."""
    return sorted((archive, member, name, size) for (archive, member), table in pulled.items()
                  for name, size in table.items() if name in elf_symbols)


def find_merged_retail(build, map_text, elf):
    """merged_retail() on a real build: read each pulled member's merge-string symbols from the
    archive the map LOADs (relative to the build directory) and the final ELF's symbols."""
    pulled = pulled_members(map_text)
    if not pulled:
        return []
    by_archive = collections.defaultdict(set)
    for path, member in pulled:
        by_archive[path].add(member)
    elf_symbols = {line.split()[-1] for line in subprocess.check_output(
        [tool("nm"), "--defined-only", str(elf)], text=True).splitlines() if len(line.split()) == 3}
    table = {}
    for path, members in by_archive.items():
        archive = Path(path) if os.path.isabs(path) else Path(build) / path
        if not archive.is_file():
            raise SystemExit(f"blob_bytes: pulled retail archive {path} is missing under {build}")
        symbols, offsets = merge_string_symbols(archive)
        for member in members:
            wanted = {n: v for n, v in symbols.get(member, {}).items() if n in elf_symbols}
            if not wanted:
                continue
            data = subprocess.check_output([tool("ar"), "p", str(archive), member])
            table[(archive_key(path), member)] = {
                n: string_size(data, offsets[member][index] + value) for n, (index, value) in wanted.items()}
    return merged_retail(table, elf_symbols)


def scan(map_text, sections=None):
    body = map_text.split("Linker script and memory map\n", 1)[1].split("Cross Reference Table\n", 1)[0]
    totals = collections.defaultdict(collections.Counter)
    code_sections = collections.defaultdict(list)
    members = collections.defaultdict(collections.Counter)  # (archive, member) -> kind bytes and section counts
    pending = None
    for line in body.splitlines():
        # An input section name too long for its column sits alone on the line above.
        alone = re.match(r"^ (\.\S+|COMMON)$", line)
        if alone:
            pending = alone[1]
            continue
        match = LINE.match(line)
        if match and match[4].strip().endswith(")"):
            section = match[1] or pending
            pending = None
            size = int(match[3], 16)
            archive = retail(match[4].strip())
            # Address 0: non-allocated sections (.riscv.attributes, .comment, debug info).
            if (not size or not archive or not section or not int(match[2], 16)
                    or section.startswith((".riscv.attributes", ".comment", ".debug", ".note"))):
                continue
            if MERGE_STRINGS.search(section):
                # The listed size is the whole merged block (first contributor) or 0; merged
                # retail strings are counted by symbol instead (merged_retail()).
                continue
            totals[archive][kind(section)] += size
            member = (archive, OBJECT.search(match[4].strip())[2])
            if sections is not None:
                sections.append({"archive": archive_key(match[4].strip()[:OBJECT.search(match[4].strip()).end(1)]),
                                 "member": member[1], "section": section, "kind": kind(section),
                                 "address": int(match[2], 16), "size": size})
            members[member][kind(section)] += size
            members[member]["sections"] += 1
            if kind(section) == "code":
                code_sections[archive].append((section, size, match[4].strip()))
        elif not line.startswith("  "):
            pending = None
    return totals, code_sections, members


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--name", default="c3_diagnostic", help="project (ELF/map) name")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--require-no-code", action="store_true",
                        help="exit 1 if any retail radio archive (Wi-Fi, Bluetooth or mesh) contributes code bytes")
    parser.add_argument("--members", action="store_true", help="also print every retail member that contributes")
    parser.add_argument("--require-no-wifi-code", action="store_true",
                        help="exit 1 if any Wi-Fi/PHY/coex archive contributes code bytes")
    parser.add_argument("--inventory", action="store_true",
                        help="add the per-pinned-archive link-line / pulled-member / byte view")
    parser.add_argument("--require-out", nargs="+", default=[], metavar="ARCHIVE",
                        help="exit 1 unless these pinned archives are wholly absent from the link")
    parser.add_argument("--sections", action="store_true",
                        help="with --json, list every allocated retail input section")
    args = parser.parse_args()
    map_text = (args.build / f"{args.name}.map").read_text()
    sections = [] if args.sections else None
    totals, code_sections, members = scan(map_text, sections)
    # Merged retail strings (see the module doc). Fail closed when they cannot be checked.
    elf = args.build / f"{args.name}.elf"
    merged = []
    if pulled_members(map_text):
        if not elf.is_file() or not all(shutil.which(tool(t)) for t in ("readelf", "nm", "ar")):
            print(f"FAIL merged-string check unavailable: retail members are pulled but "
                  f"{'the ELF is missing' if not elf.is_file() else 'the toolchain is not on PATH'}")
            return 2
        merged = find_merged_retail(args.build, map_text, elf)
    for archive, member, name, size in merged:
        base = archive.split("/")[-1]
        totals[base]["rodata"] += size
        totals[base]["merged"] += size
        members[(base, member)]["rodata"] += size
        members[(base, member)]["merged_strings"] += 1
    report = {"archives": {a: dict(totals[a]) for a in sorted(totals)},
              "wifi_code_bytes": sum(totals[a]["code"] for a in totals if a in WIFI),
              "wifi_code_sections": {a: [list(s) for s in code_sections[a]] for a in sorted(code_sections)
                                     if a in WIFI},
              "sections": sum(m["sections"] for m in members.values()),
              "members": {f"{a}({m})": dict(c) for (a, m), c in sorted(members.items())},
              "merged_strings": [{"archive": a, "member": m, "symbol": n, "size": z} for a, m, n, z in merged]}
    for archive in sorted(totals):
        counts = totals[archive]
        print(f"{archive:20} code {counts['code']:7}  rodata {counts['rodata']:6}  data {counts['data']:6}  "
              f"bss {counts['bss']:6}")
    print(f"retail Wi-Fi/PHY/coex code bytes: {report['wifi_code_bytes']}; retail input sections: "
          f"{report['sections']} from {len(members)} members")
    print(f"retail merged strings linked: {len(merged)} ({sum(m[3] for m in merged)} bytes)")
    for archive, member, name, size in merged[:40]:
        print(f"  MERGED {archive}({member}) {name} {size}")
    if args.members:
        for name, counts in report["members"].items():
            print(f"  MEMBER {name} sections {counts['sections']} " +
                  " ".join(f"{k} {counts[k]}" for k in ("code", "rodata", "data", "bss") if counts.get(k)))
    for archive, sections in report["wifi_code_sections"].items():
        for section, size, source in sections[:20]:
            print(f"  CODE {archive} {section} {size} {source.split('/')[-1]}")
    if args.inventory:
        keys = pinned()
        view = archive_view(map_text, keys)
        report["inventory"] = {}
        print("ARCHIVE                         loaded pulled linked  code    rodata  data    bss     discarded")
        for key in keys:
            name = key.split("/")[-1]
            linked = sorted(m for (a, m) in members if a == name and
                            ("log_compressed/" in key) == any("log_compressed" in x for x in view[key]["loaded"]))
            counts = totals.get(name, {}) if view[key]["loaded"] or linked else {}
            entry = {"loaded": view[key]["loaded"], "pulled": sorted(view[key]["pulled"]),
                     "linked_members": linked, **{k: counts.get(k, 0) for k in ("code", "rodata", "data", "bss")},
                     "discarded_sections": view[key]["discarded_sections"],
                     "discarded_bytes": view[key]["discarded_bytes"]}
            report["inventory"][key] = entry
            print(f"{key:31} {len(entry['loaded']):6} {len(entry['pulled']):6} {len(linked):6}  "
                  f"{entry['code']:7} {entry['rodata']:7} {entry['data']:7} {entry['bss']:7} "
                  f"{entry['discarded_bytes']}")
    out_failures = []
    if args.require_out:
        keys = pinned()
        unknown = [a for a in args.require_out if a not in keys]
        if unknown:
            parser.error(f"--require-out: not pinned archives: {unknown}")
        view = archive_view(map_text, keys)
        for archive in args.require_out:
            v = view[archive]
            linked = {m: c for (a, m), c in members.items() if a == archive.split("/")[-1]}
            problems = ([f"LOADed as {p}" for p in v["loaded"]] +
                        [f"member {m} pulled" for m in sorted(v["pulled"])] +
                        ([f"{v['discarded_sections']} discarded input section(s)"] if v["discarded_sections"] else []) +
                        [f"member {m} links {c['sections']} section(s)" for m, c in sorted(linked.items())
                         if c.get("sections")] +
                        [f"merged string {n} ({m}) linked" for a, m, n, _ in merged if a == archive])
            print(f"archive-out {archive}: " + ("OUT" if not problems else "FAIL " + "; ".join(problems[:8])))
            out_failures += problems
        report["require_out"] = {"archives": args.require_out, "failures": out_failures}
    if sections is not None:
        report["section_list"] = sections
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    code = sum(totals[a]["code"] for a in totals)
    if args.require_no_code and code:
        print(f"FAIL {code} retail code bytes linked")
    merged_wifi = [m for m in merged if m[0] in WIFI]
    if (args.require_no_code and merged) or (args.require_no_wifi_code and merged_wifi):
        print(f"FAIL {len(merged if args.require_no_code else merged_wifi)} retail merged string(s) linked")
    return 1 if ((args.require_no_wifi_code and (report["wifi_code_bytes"] or merged_wifi))
                 or (args.require_no_code and (code or merged)) or out_failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
