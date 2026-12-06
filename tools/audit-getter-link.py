#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit a getter pilot build against the pinned original bodies and linked callers."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


MANIFEST = Path(__file__).with_name("replacements.json")
GETTER = "wifi_get_ap_record_process"
CONVERTER = "wifi_copy_ap_record"
PUBLIC = "esp_wifi_scan_get_ap_record"


def output(*args):
    return subprocess.check_output(args, text=True, env={**os.environ, "LC_ALL": "C"})


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def object_sections(archive, member, allow_missing=False):
    count = output("ar", "t", archive).splitlines().count(member)
    if count == 0 and allow_missing:
        return {}  # the removal build dropped the whole member (its data is C: data_verify.py)
    require(count == 1, f"expected exactly one {member} in {archive}")
    data = subprocess.check_output(["ar", "p", archive, member])
    with tempfile.NamedTemporaryFile() as obj:
        obj.write(data)
        obj.flush()
        headers = output("readelf", "-WS", obj.name)
    sections = {}
    for name, offset, size in re.findall(
            r"^\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+\S+\s+([\da-f]+)\s+([\da-f]+)",
            headers, re.M):
        start = int(offset, 16)
        sections[name] = data[start:start + int(size, 16)]
    return sections


def linked_owner(map_body, section, address):
    matches = re.findall(r"^ " + re.escape(section) + r"\s+0x([\da-f]+)\s+0x[\da-f]+ (.+)$",
                         map_body, re.M)
    owners = [owner for start, owner in matches if int(start, 16) == address]
    require(len(owners) == 1, f"cannot identify owner of {section} at 0x{address:x}: {owners}")
    return owners[0]


def linked_owner_by_address(map_body, address):
    """Find an input owner when ld merged its named input section into a different output section."""
    owners = re.findall(
        rf"^\s+0x{address:x}\s+0x[\da-f]+\s+(.+\.(?:o|obj)\))$", map_body, re.M
    )
    owners = list(dict.fromkeys(owners))
    require(len(owners) == 1, f"cannot identify owner at 0x{address:x}: {owners}")
    return owners[0]


def audit(mode, build, free_bss=False, clear_bss=False, queue_wrappers=False, bulk_api=False):
    manifest = json.loads(MANIFEST.read_text())
    symbols = manifest["getter_pilot_retire"]
    require(set(symbols) == {GETTER, CONVERTER}, "unexpected getter pilot symbol set")
    entries = {symbol: manifest["entries"][symbol] for symbol in symbols}
    if free_bss:
        require(mode in ("retail", "removed"), "--free-bss expects retail or removed mode")
        # Candidate paths vary. CMake copies the selected translation unit to this build name.
        entries["free_bss_info"] = dict(manifest["entries"]["free_bss_info"], source="free_bss_candidate.c")
    if clear_bss:
        require(mode in ("retail", "removed"), "--clear-bss expects retail or removed mode")
        entries["clear_bss_queue"] = dict(member="ieee80211_scan.o", section=".text.clear_bss_queue",
                                         offset=0, source="clear_bss_candidate.c")
    if queue_wrappers:
        require(mode in ("retail", "removed"), "queue wrapper audit expects retail or removed mode")
        wrappers = ("wifi_get_ap_list_process", "wifi_clear_ap_list_process")
        entries.update({name: manifest["entries"][name] for name in wrappers})
    if bulk_api:
        require(queue_wrappers, "--bulk-api requires --queue-wrappers")
        name = "esp_wifi_scan_get_ap_records"
        entries[name] = manifest["entries"][name]
    build_info = json.loads((build / "project_description.json").read_text())
    reference = (Path(build_info["idf_path"]) / "components/esp_wifi/lib/esp32c3" /
                 manifest["archive"]["name"])
    require(hashlib.sha256(reference.read_bytes()).hexdigest() == manifest["archive"]["sha256"],
            f"reference archive changed: {reference}")

    elf = build / "c3_diagnostic.elf"
    map_body = (build / "c3_diagnostic.map").read_text().split(
        "Linker script and memory map\n", 1)[1].split("Cross Reference Table\n", 1)[0]
    archive_paths = {str((build / path).resolve()) for path in
                     re.findall(r"^LOAD (.*[/\\]libnet80211\.a)$", map_body, re.M)}
    if mode == "removed" and not archive_paths:
        # Archive-out (tools/archive-out/archive_out.cmake): libnet80211.a is not on the link line
        # at all, so no original body can survive in it. blob_bytes.py --require-out proves the
        # absence from the map; here every member reads as removed.
        print("libnet80211.a not linked (archive-out): every original body is absent")
        selected, selected_bytes = None, b""
    else:
        require(len(archive_paths) == 1, f"expected one linked libnet80211.a, found {archive_paths}")
        selected = Path(archive_paths.pop())
        selected_bytes = selected.read_bytes()
    if mode == "retail":
        require(hashlib.sha256(selected_bytes).hexdigest() == manifest["archive"]["sha256"],
                "retail build did not use the pinned archive")

    addresses = {name: int(addr, 16) for addr, name in re.findall(
        r"^([0-9a-f]+)\s+[TtWw]\s+(\S+)$", output("nm", "--defined-only", elf), re.M)}
    members = {entry["member"] for entry in entries.values()}
    inputs = {name: (object_sections(reference, name),
                     object_sections(selected, name, mode == "removed") if selected else {})
              for name in members}
    for symbol, entry in entries.items():
        member = entry["member"]
        original, linked = inputs[member]
        section = entry["section"]
        require(entry["offset"] == 0, f"unexpected location for {symbol}")
        require(symbol in addresses, f"{symbol} missing in the linked ELF")
        require(original.get(section), f"empty original section {section}")
        alias = symbol + "_retail"
        if mode == "removed":
            require(section not in linked and original[section] not in selected_bytes,
                    f"{symbol} original body survives in build's linked archive")
        else:
            require(linked.get(section) == original[section],
                    f"{symbol} original bytes differ from pinned archive")

        source_selected = mode == "removed" or (mode == "mixed" and symbol == CONVERTER)
        source_owner = "libmain.a(" + Path(entry["source"]).name + ".obj)"
        stock_owner = f"{selected.name if selected else 'libnet80211.a'}({member})"
        owner = linked_owner(map_body, section, addresses[symbol])
        require(owner.endswith("/" + (source_owner if source_selected else stock_owner)),
                f"unexpected {symbol} owner {owner}")
        if mode == "mixed" and symbol == CONVERTER:
            require(alias in addresses and addresses[alias] != addresses[symbol],
                    f"missing separate retail oracle for {symbol}")
            retail_owner = linked_owner(map_body, section, addresses[alias])
            require(retail_owner.endswith("/" + stock_owner), f"unexpected alias owner {retail_owner}")
        else:
            require(alias not in addresses, f"unexpected live retail alias {alias}")
        print(f"{symbol} 0x{addresses[symbol]:08x} {owner}")

    cache = (build / "CMakeCache.txt").read_text()
    objdump_path = re.search(r"^CMAKE_OBJDUMP:FILEPATH=(.+)$", cache, re.M)
    require(objdump_path, "CMake cache lacks the target objdump path")
    objdump = objdump_path[1]
    edges = [
        (PUBLIC, GETTER, r"#\s+"),
        (GETTER, CONVERTER, r"\b(?:jal|j)\s+"),
        ("esp_wifi_scan_get_ap_records", "wifi_get_ap_list_process", r"#\s+"),
        ("wifi_get_ap_list_process", CONVERTER, r"\b(?:jal|j)\s+"),
    ]
    if bulk_api:
        edges.append(("run_step", "esp_wifi_scan_get_ap_records", r"\bjal\s+"))
    if mode == "mixed":
        edges.append((CONVERTER, CONVERTER + "_retail", r"\b(?:jal|j)\s+"))
    if free_bss:
        edges.append((GETTER, "free_bss_info", r"\b(?:jal|j)\s+"))
        edges.append(("free_bss_info", "wifi_log", r"\b(?:jal|j)\s+"))
    if clear_bss:
        edges.extend([
            ("esp_wifi_clear_ap_list", "wifi_clear_ap_list_process", r"#\s+"),
            ("wifi_clear_ap_list_process", "clear_bss_queue", r"\b(?:jal|j)\s+"),
            ("clear_bss_queue", "free_bss_info", r"\b(?:jal|j)\s+"),
            ("clear_bss_queue", "wifi_log", r"\b(?:jal|j)\s+"),
        ])
    for caller, callee, instruction in edges:
        disassembly = output(objdump, "-d", "--disassemble=" + caller, elf)
        destination = f"{addresses[callee]:x} <{callee}>"
        require(re.search(instruction + re.escape(destination), disassembly),
                f"missing linked edge {caller} -> {destination}")
        print(f"{caller} -> {destination}")
    print(f"PASS {mode} {elf.name} sha256={hashlib.sha256(elf.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("retail", "mixed", "removed"))
    parser.add_argument("build", type=Path, help="ESP-IDF diagnostic build directory")
    parser.add_argument("--free-bss", action="store_true", help="also audit the AP-node destructor")
    parser.add_argument("--clear-bss", action="store_true", help="also audit the queue clearing routine")
    parser.add_argument("--queue-wrappers", action="store_true", help="audit both ioctl callback bodies")
    parser.add_argument("--bulk-api", action="store_true", help="audit the public bulk scan record entry point")
    args = parser.parse_args()
    try:
        audit(args.mode, args.build, args.free_bss, args.clear_bss, args.queue_wrappers, args.bulk_api)
    except (ValueError, OSError, subprocess.CalledProcessError, IndexError, KeyError) as err:
        parser.exit(1, f"FAIL {args.mode}: {err}\n")


if __name__ == "__main__":
    main()
