# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Stage and audit the replacement for both names of the RAIL channel accessor."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .objects import DRIVER, ELFFile, TARGET, compile_c, data_signature, digest, members, read_member
from .pilot import GET_CHANNEL, MEMBER, code_for
from .relink import replay_images

SECTION = f".text.{GET_CHANNEL}"
ALIAS = "RAIL_GetChannel"
REPLACEMENT = "get-channel.o"


def accessor(elf):
    symbols = elf.get_section_by_name(".symtab")
    exports = []
    for name in (GET_CHANNEL, ALIAS):
        matches = symbols.get_symbol_by_name(name)
        if not matches or len(matches) != 1:
            raise ValueError(f"expected one definition of {name}")
        symbol, = matches
        if symbol["st_info"]["bind"] != "STB_GLOBAL" or symbol["st_info"]["type"] != "STT_FUNC":
            raise ValueError(f"{name} must be a global function")
        exports.append((symbol["st_shndx"], symbol["st_value"], symbol["st_size"]))
    if exports[0] != exports[1]:
        raise ValueError("the two channel accessor symbols must name the same body")
    index, value, size = exports[0]
    if not isinstance(index, int) or not value & 1 or not size:
        raise ValueError("the channel accessor must be a defined Thumb function")
    section = elf.get_section(index)
    address = value & ~1
    offset = address - section["sh_addr"]
    if offset < 0 or offset + size > section["sh_size"]:
        raise ValueError("the channel accessor falls outside its section")
    return address, section.data()[offset:offset + size]


def stage(pinned, output):
    retail = pinned[DRIVER]
    output = output.resolve()
    destination = output / DRIVER
    if destination.resolve() == retail.resolve():
        raise ValueError("choose an output directory outside the vendor archive directory")

    contents, relocations, exports = data_signature(read_member(retail, MEMBER))
    del contents[SECTION]
    if SECTION in relocations or {entry[0] for entry in exports if entry[4] == SECTION} != {GET_CHANNEL, ALIAS}:
        raise ValueError("unexpected relocations or exports in the retail accessor section")
    exports = {entry for entry in exports if entry[4] != SECTION}
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        temporary = Path(directory)
        replacement = temporary / REPLACEMENT
        compile_c(TARGET / "src/get-channel.c", replacement)
        with replacement.open("rb") as stream:
            elf = ELFFile(stream)
            if accessor(elf) != (0, code_for(elf, GET_CHANNEL)):
                raise ValueError("the replacement must occupy its independent Thumb section")

        trimmed = temporary / MEMBER
        with trimmed.open("wb") as stream:
            subprocess.run(["arm-none-eabi-ar", "p", retail, MEMBER], stdout=stream, check=True)
        subprocess.run(["arm-none-eabi-objcopy", f"--remove-section={SECTION}", trimmed], check=True)
        with trimmed.open("rb") as stream:
            if data_signature(ELFFile(stream)) != (contents, relocations, exports):
                raise ValueError("removal changed allocated content outside the retail accessor")

        staged = temporary / DRIVER
        shutil.copyfile(retail, staged)
        subprocess.run(["arm-none-eabi-ar", "r", staged, trimmed, replacement], check=True)
        if members(staged) != [*members(retail), REPLACEMENT]:
            raise ValueError("staging changed the order of the existing archive members")
        staged.replace(destination)
    return destination


def verify_image(retail, staged, output, firmware_dir, recipe, reference):
    for label, image, archive in replay_images(retail, staged, output, firmware_dir, recipe):
        member = MEMBER if label == "control" else REPLACEMENT
        _, expected = accessor(read_member(archive, member))
        with image.with_suffix(".out").open("rb") as stream:
            address, actual = accessor(ELFFile(stream))
        if actual != expected:
            raise ValueError(f"{label} accessor does not match {member}")

        _, linked = image.with_suffix(".map").read_text().split("Linker script and memory map", maxsplit=1)
        owner = re.search(rf"^\s*{re.escape(SECTION)}\s+0x([\da-f]+)\s+0x([\da-f]+)\s+(.+)\({re.escape(member)}\)$",
                          linked, re.MULTILINE)
        if (not owner or (int(owner[1], 16), int(owner[2], 16)) != (address, len(actual))
                or (firmware_dir / owner[3]).resolve() != archive.resolve()):
            raise ValueError(f"{label} map does not attribute the accessor to {member}")

        binary = image.with_suffix(".bin")
        if label == "control" and binary.read_bytes() != reference.read_bytes():
            raise ValueError("control image disagrees with the supplied reference")
        print(f"{label}: {member} owns both accessor names; firmware SHA-256 {digest(binary)}")
