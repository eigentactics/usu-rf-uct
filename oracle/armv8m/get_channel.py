# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Stage and audit the RAIL accessor replacements."""

from collections import defaultdict
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

from .accessors import ACCESSORS, GET_CHANNEL, select_accessors
from .objects import DRIVER, ELFFile, TARGET, compile_c, data_signature, digest, members, read_member
from .pilot import R_ARM_ABS32, R_ARM_THM_CALL, R_ARM_THM_JUMP24, bind, code_for
from .relink import replay_images


def accessor(elf, symbol=GET_CHANNEL, *, retail=False, symbols=None):
    if symbols is None:
        symbols = elf.get_section_by_name(".symtab")
    exports = []
    binding = "STB_LOCAL" if retail and ACCESSORS[symbol].local else "STB_GLOBAL"
    for name in ACCESSORS[symbol].exports:
        matches = symbols.get_symbol_by_name(name)
        if not matches or len(matches) != 1:
            raise ValueError(f"expected one definition of {name}")
        definition, = matches
        if definition["st_info"]["bind"] != binding or definition["st_info"]["type"] != "STT_FUNC":
            raise ValueError(f"{name} must be a {binding} function")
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


def detach_functions(path, names):
    """Make retained intra-member calls resolve to the separate replacement objects."""
    with path.open("r+b") as stream:
        elf = ELFFile(stream)
        symbols = elf.get_section_by_name(".symtab")
        if not elf.little_endian or elf.elfclass != 32 or symbols["sh_entsize"] != 16:
            raise ValueError("expected an ELF32 little-endian symbol table")
        for index, symbol in enumerate(symbols.iter_symbols()):
            if symbol.name in names:
                if (not isinstance(symbol["st_shndx"], int) or symbol["st_info"]["bind"] != "STB_GLOBAL"
                        or symbol["st_info"]["type"] != "STT_FUNC"):
                    raise ValueError(f"expected a defined global function for {symbol.name}")
                stream.seek(symbols["sh_offset"] + 16 * index + 4)
                # Keep st_name and set the remaining fields to an undefined global function.
                stream.write(struct.pack("<IIBBH", 0, 0, 0x12, 0, 0))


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
            retained_locals = {}
            anchors = {}
            removed = {spec.section: spec for spec in group}
            for spec in group:
                code_for(retail_member, spec.symbol)
                del contents[spec.section]
                relocations.pop(spec.section, None)
                expected_exports = set() if spec.local else set(spec.exports)
                if {entry[0] for entry in exports if entry[4] == spec.section} != expected_exports:
                    raise ValueError(f"unexpected exports in {member}({spec.section})")
                exports = {entry for entry in exports if entry[4] != spec.section}
                for global_ in spec.globals:
                    if global_.section_anchor:
                        section = global_.local_section
                        info = contents.get(section)
                        if (not info or info[0] != 2 or info[3] != "SHT_PROGBITS"
                                or section in relocations
                                or retail_member.get_section_by_name(".symtab").get_symbol_by_name(global_.symbol)):
                            raise ValueError(f"invalid read-only section anchor {global_.symbol}")
                        anchors[global_.symbol] = section
                        exports.add((global_.symbol, 0, "STT_OBJECT", "STB_GLOBAL", section, 0))
                    elif global_.local_section is not None:
                        kind, value = ("STT_FUNC", 1) if global_.thumb_function else ("STT_OBJECT", 0)
                        retained_locals[global_.symbol] = (global_.local_section, kind, value)
                for call in spec.calls:
                    if call.local:
                        section = f".text.{call.symbol}"
                        if section not in removed:
                            retained_locals[call.symbol] = (section, "STT_FUNC", 1)

            for name, (section, kind, value) in retained_locals.items():
                definition, = retail_member.get_section_by_name(".symtab").get_symbol_by_name(name)
                if (definition["st_info"]["bind"] != "STB_LOCAL" or definition["st_value"] != value
                        or definition["st_info"]["type"] != kind
                        or definition["st_shndx"] != retail_member.get_section_index(section)):
                    raise ValueError(f"unexpected retained local definition for {name}")
                exports.add((name, definition["st_size"], kind, "STB_GLOBAL", section, value))

            detached = {}
            for section, entries in relocations.items():
                for index, (offset, kind, target, addend) in enumerate(entries):
                    if not isinstance(target, tuple) or target[0] not in removed:
                        continue
                    spec = removed[target[0]]
                    data = contents[section][4]
                    direct = kind in (R_ARM_THM_CALL, R_ARM_THM_JUMP24)
                    pointer = (kind == R_ARM_ABS32 and offset % 4 == 0 and data is not None
                               and data[offset:offset + 4] == bytes(4))
                    if not (direct or pointer) or target[1] != 1 or addend is not None or spec.aliases:
                        raise ValueError(f"unsupported retained relocation from {section} to {spec.symbol}")
                    detached[spec.symbol] = spec
                    entries[index] = (offset, kind, spec.symbol, addend)

            trimmed = temporary / member
            with trimmed.open("wb") as stream:
                subprocess.run(["arm-none-eabi-ar", "p", retail, member], stdout=stream, check=True)
            promoted = [*retained_locals, *(name for name, spec in detached.items() if spec.local)]
            if promoted:
                subprocess.run(["arm-none-eabi-objcopy", *(f"--globalize-symbol={name}" for name in promoted),
                                trimmed], check=True)
            if detached:
                detach_functions(trimmed, detached)
            subprocess.run(["arm-none-eabi-objcopy", *(f"--remove-section={spec.section}" for spec in group),
                            *(f"--add-symbol={name}={section}:0,global,object" for name, section in anchors.items()),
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


def section_anchor_address(elf, symtab, linked, archive, firmware_dir, spec, anchor, data, control):
    owners = re.findall(rf"^\s*{re.escape(anchor.local_section)}\s+0x([\da-f]+)\s+0x([\da-f]+)\s+(.+)\({re.escape(spec.member)}\)$",
                        linked, re.MULTILINE)
    contributions = [(int(address, 16), int(size, 16)) for address, size, path in owners
                     if (firmware_dir / path).resolve() == archive.resolve()]
    if len(contributions) != 1 or contributions[0][1] != len(data):
        raise ValueError(f"expected one retained contribution for {anchor.symbol}")
    address = contributions[0][0]
    if not control:
        definition, = symtab.get_symbol_by_name(anchor.symbol)
        if (definition["st_value"] != address or definition["st_size"] != 0
                or definition["st_info"]["type"] != "STT_OBJECT"
                or definition["st_info"]["bind"] != "STB_GLOBAL"):
            raise ValueError(f"linked symbol {anchor.symbol} does not anchor its section")
    for section in elf.iter_sections():
        offset = address - section["sh_addr"]
        if section["sh_flags"] & 2 and 0 <= offset <= section["sh_size"] - len(data):
            if not section["sh_flags"] & 1 and section.data()[offset:offset + len(data)] == data:
                return address
            break
    raise ValueError(f"retained read-only bytes differ for {anchor.symbol}")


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
            symtab = elf.get_section_by_name(".symtab")
            for spec in specs:
                member = spec.member if label == "control" else spec.replacement
                if member not in members_seen:
                    members_seen[member] = read_member(archive, member)
                expected, relocations = code_for(members_seen[member], spec.symbol)
                address, actual = accessor(elf, spec.symbol, retail=label == "control", symbols=symtab)
                targets = {}
                anchors = {global_.symbol: global_ for global_ in spec.globals if global_.section_anchor}
                for _, kind, name in relocations:
                    if name in anchors:
                        anchor = anchors[name]
                        data = read_member(retail, spec.member).get_section_by_name(anchor.local_section).data()
                        targets[name] = section_anchor_address(elf, symtab, linked, archive, firmware_dir,
                                                               spec, anchor, data, label == "control")
                        continue
                    definition, = symtab.get_symbol_by_name(name)
                    if not isinstance(definition["st_shndx"], int):
                        raise ValueError(f"expected a linked definition for {name}")
                    value = definition["st_value"]
                    if kind != R_ARM_ABS32:
                        if definition["st_info"]["type"] != "STT_FUNC" or not value & 1:
                            raise ValueError(f"linked callee {name} must name a Thumb function")
                        value &= ~1
                    targets[name] = value
                expected = bind(expected, relocations, address, targets)
                if actual != expected:
                    raise ValueError(f"{label} accessor {spec.symbol} does not match {member}")

                owner = re.search(rf"^\s*{re.escape(spec.section)}\s+0x([\da-f]+)\s+0x([\da-f]+)\s+(.+)\({re.escape(member)}\)$",
                                  linked, re.MULTILINE)
                section_size = members_seen[member].get_section_by_name(spec.section)["sh_size"]
                if (not owner or (int(owner[1], 16), int(owner[2], 16)) != (address, section_size)
                        or (firmware_dir / owner[3]).resolve() != archive.resolve()):
                    raise ValueError(f"{label} map does not attribute {spec.symbol} to {member}")
                print(f"{label}: {member} owns {', '.join(spec.exports)}")

        for audit in config_audits:
            audit(map_path, config[0] if label == "control" else config[1])

        binary = image.with_suffix(".bin")
        if label == "control" and binary.read_bytes() != reference.read_bytes():
            raise ValueError("control image disagrees with the supplied reference")
        print(f"{label}: firmware SHA-256 {digest(binary)}")
