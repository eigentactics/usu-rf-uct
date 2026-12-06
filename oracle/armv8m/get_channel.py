# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Stage and audit the RAIL accessor replacements."""

from collections import defaultdict
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .accessors import ACCESSORS, GET_CHANNEL, select_accessors
from .objects import DRIVER, ELFFile, TARGET, compile_c, data_signature, digest, members, read_member
from .pilot import bind_assert_call, code_for
from .relink import replay_images


def accessor(elf, symbol=GET_CHANNEL):
    symbols = elf.get_section_by_name(".symtab")
    exports = []
    for name in ACCESSORS[symbol].exports:
        matches = symbols.get_symbol_by_name(name)
        if not matches or len(matches) != 1:
            raise ValueError(f"expected one definition of {name}")
        definition, = matches
        if definition["st_info"]["bind"] != "STB_GLOBAL" or definition["st_info"]["type"] != "STT_FUNC":
            raise ValueError(f"{name} must be a global function")
        exports.append((definition["st_shndx"], definition["st_value"], definition["st_size"]))
    if len(set(exports)) != 1:
        raise ValueError("the accessor symbols must name the same body")
    index, value, size = exports[0]
    if not isinstance(index, int) or not value & 1 or not size:
        raise ValueError("the accessor must be a defined Thumb function")
    section = elf.get_section(index)
    address = value & ~1
    offset = address - section["sh_addr"]
    if offset < 0 or offset + size > section["sh_size"]:
        raise ValueError("the accessor falls outside its section")
    return address, section.data()[offset:offset + size]


def stage(pinned, output, symbols=GET_CHANNEL):
    specs = select_accessors(symbols)
    by_member = defaultdict(list)
    for spec in specs:
        by_member[spec.member].append(spec)
    retail = pinned[DRIVER]
    output = output.resolve()
    destination = output / DRIVER
    if destination.resolve() == retail.resolve():
        raise ValueError("choose an output directory outside the vendor archive directory")

    original_names = members(retail)
    replacement_names = [spec.replacement for spec in specs]
    if len(set(replacement_names)) != len(specs) or set(original_names) & set(replacement_names):
        raise ValueError("replacement objects must have distinct archive member names")

    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        temporary = Path(directory)
        for spec in specs:
            replacement = temporary / spec.replacement
            compile_c(TARGET / "src" / spec.source, replacement)
            with replacement.open("rb") as stream:
                elf = ELFFile(stream)
                code, _ = code_for(elf, spec.symbol)
                if accessor(elf, spec.symbol) != (0, code):
                    raise ValueError(f"{spec.replacement} must occupy its independent Thumb section")

        for member, group in by_member.items():
            retail_member = read_member(retail, member)
            contents, relocations, exports = data_signature(retail_member)
            for spec in group:
                code_for(retail_member, spec.symbol)
                del contents[spec.section]
                relocations.pop(spec.section, None)
                if {entry[0] for entry in exports if entry[4] == spec.section} != set(spec.exports):
                    raise ValueError(f"unexpected exports in {member}({spec.section})")
                exports = {entry for entry in exports if entry[4] != spec.section}

            trimmed = temporary / member
            with trimmed.open("wb") as stream:
                subprocess.run(["arm-none-eabi-ar", "p", retail, member], stdout=stream, check=True)
            subprocess.run(["arm-none-eabi-objcopy", *(f"--remove-section={spec.section}" for spec in group),
                            trimmed], check=True)
            with trimmed.open("rb") as stream:
                if data_signature(ELFFile(stream)) != (contents, relocations, exports):
                    raise ValueError(f"removal changed other allocated content in {member}")

        staged = temporary / DRIVER
        shutil.copyfile(retail, staged)
        inputs = [temporary / name for name in (*by_member, *replacement_names)]
        subprocess.run(["arm-none-eabi-ar", "r", staged, *inputs], check=True)
        if members(staged) != [*original_names, *replacement_names]:
            raise ValueError("staging changed the order of the existing archive members")
        staged.replace(destination)
    return destination


def verify_image(retail, staged, output, firmware_dir, recipe, reference, symbols=GET_CHANNEL, *,
                 config=None, config_audits=()):
    specs = select_accessors(symbols)
    additional = () if config is None else (config,)
    for label, image, archive in replay_images(retail, staged, output, firmware_dir, recipe, additional=additional):
        map_path = image.with_suffix(".map")
        _, linked = map_path.read_text().split("Linker script and memory map", maxsplit=1)
        members_seen = {}
        with image.with_suffix(".out").open("rb") as stream:
            elf = ELFFile(stream)
            for spec in specs:
                member = spec.member if label == "control" else spec.replacement
                if member not in members_seen:
                    members_seen[member] = read_member(archive, member)
                expected, call = code_for(members_seen[member], spec.symbol)
                address, actual = accessor(elf, spec.symbol)
                if call is not None:
                    helper, = elf.get_section_by_name(".symtab").get_symbol_by_name(spec.call.symbol)
                    if (not isinstance(helper["st_shndx"], int) or helper["st_info"]["type"] != "STT_FUNC"
                            or not helper["st_value"] & 1):
                        raise ValueError(f"linked callee {spec.call.symbol} must name a Thumb function")
                    expected = bind_assert_call(expected, call, address, helper["st_value"] & ~1)
                if actual != expected:
                    raise ValueError(f"{label} accessor {spec.symbol} does not match {member}")

                owner = re.search(rf"^\s*{re.escape(spec.section)}\s+0x([\da-f]+)\s+0x([\da-f]+)\s+(.+)\({re.escape(member)}\)$",
                                  linked, re.MULTILINE)
                if (not owner or (int(owner[1], 16), int(owner[2], 16)) != (address, len(actual))
                        or (firmware_dir / owner[3]).resolve() != archive.resolve()):
                    raise ValueError(f"{label} map does not attribute {spec.symbol} to {member}")
                print(f"{label}: {member} owns {', '.join(spec.exports)}")

        for audit in config_audits:
            audit(map_path, config[0] if label == "control" else config[1])

        binary = image.with_suffix(".bin")
        if label == "control" and binary.read_bytes() != reference.read_bytes():
            raise ValueError("control image disagrees with the supplied reference")
        print(f"{label}: firmware SHA-256 {digest(binary)}")
