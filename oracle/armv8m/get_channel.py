# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Stage and audit the RAIL channel and power accessor replacements."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .objects import DRIVER, ELFFile, TARGET, compile_c, data_signature, digest, members, read_member
from .pilot import GET_CHANNEL, MEMBER, TX_POWER, TX_POWER_MEMBER, code_for
from .relink import replay_images

ALIAS = "RAIL_GetChannel"
REPLACEMENT = "get-channel.o"
TX_POWER_REPLACEMENT = "get-tx-power.o"
ACCESSORS = {GET_CHANNEL: (MEMBER, REPLACEMENT, (GET_CHANNEL, ALIAS)),
             TX_POWER: (TX_POWER_MEMBER, TX_POWER_REPLACEMENT, (TX_POWER,))}


def accessor(elf, symbol=GET_CHANNEL):
    symbols = elf.get_section_by_name(".symtab")
    exports = []
    for name in ACCESSORS[symbol][2]:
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


def stage(pinned, output, symbol=GET_CHANNEL):
    member, replacement_name, aliases = ACCESSORS[symbol]
    section = f".text.{symbol}"
    retail = pinned[DRIVER]
    output = output.resolve()
    destination = output / DRIVER
    if destination.resolve() == retail.resolve():
        raise ValueError("choose an output directory outside the vendor archive directory")

    contents, relocations, exports = data_signature(read_member(retail, member))
    del contents[section]
    if section in relocations or {entry[0] for entry in exports if entry[4] == section} != set(aliases):
        raise ValueError("unexpected relocations or exports in the retail accessor section")
    exports = {entry for entry in exports if entry[4] != section}
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        temporary = Path(directory)
        replacement = temporary / replacement_name
        compile_c(TARGET / "src" / replacement.with_suffix(".c").name, replacement)
        with replacement.open("rb") as stream:
            elf = ELFFile(stream)
            if accessor(elf, symbol) != (0, code_for(elf, symbol)):
                raise ValueError("the replacement must occupy its independent Thumb section")

        trimmed = temporary / member
        with trimmed.open("wb") as stream:
            subprocess.run(["arm-none-eabi-ar", "p", retail, member], stdout=stream, check=True)
        subprocess.run(["arm-none-eabi-objcopy", f"--remove-section={section}", trimmed], check=True)
        with trimmed.open("rb") as stream:
            if data_signature(ELFFile(stream)) != (contents, relocations, exports):
                raise ValueError("removal changed allocated content outside the retail accessor")

        staged = temporary / DRIVER
        shutil.copyfile(retail, staged)
        subprocess.run(["arm-none-eabi-ar", "r", staged, trimmed, replacement], check=True)
        if members(staged) != [*members(retail), replacement_name]:
            raise ValueError("staging changed the order of the existing archive members")
        staged.replace(destination)
    return destination


def verify_image(retail, staged, output, firmware_dir, recipe, reference, symbol=GET_CHANNEL):
    retail_member, replacement, names = ACCESSORS[symbol]
    section = f".text.{symbol}"
    for label, image, archive in replay_images(retail, staged, output, firmware_dir, recipe):
        member = retail_member if label == "control" else replacement
        _, expected = accessor(read_member(archive, member), symbol)
        with image.with_suffix(".out").open("rb") as stream:
            address, actual = accessor(ELFFile(stream), symbol)
        if actual != expected:
            raise ValueError(f"{label} accessor does not match {member}")

        _, linked = image.with_suffix(".map").read_text().split("Linker script and memory map", maxsplit=1)
        owner = re.search(rf"^\s*{re.escape(section)}\s+0x([\da-f]+)\s+0x([\da-f]+)\s+(.+)\({re.escape(member)}\)$",
                          linked, re.MULTILINE)
        if (not owner or (int(owner[1], 16), int(owner[2], 16)) != (address, len(actual))
                or (firmware_dir / owner[3]).resolve() != archive.resolve()):
            raise ValueError(f"{label} map does not attribute the accessor to {member}")

        binary = image.with_suffix(".bin")
        if label == "control" and binary.read_bytes() != reference.read_bytes():
            raise ValueError("control image disagrees with the supplied reference")
        print(f"{label}: {member} owns {', '.join(names)}; firmware SHA-256 {digest(binary)}")
