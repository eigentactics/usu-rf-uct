# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Replace the coherent descriptor and entries in the module config layout."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .channel_config import ROOT
from .objects import CONFIG, ELFFile, TARGET, compile_c, data_signature, members, read_member

MEMBER = "rail_config.o"
SOURCE = TARGET / "src/mgm210l-coherent-channel-config.c"
ENTRIES_SOURCE = TARGET / "src/mgm210l-coherent-channel-entries.c"
SECTION = f".rodata.{ROOT}"
ENTRIES_SECTION = ".rodata.ieee802154_2p4_coherent_channels"
SECTION_SIZES = {SECTION: 24, ENTRIES_SECTION: 72}
LOCAL_DEPENDENCIES = ("channelConfigEntryAttr_1", "stackInfo_1")


def audit_origins(map_path, origins):
    _, linked = map_path.read_text().split("Linker script and memory map", maxsplit=1)
    for section, origin in origins.items():
        matches = re.findall(rf"^[ \t]+{re.escape(section)}[ \t]*\n"
                             r"[ \t]+0x[\da-f]+[ \t]+0x([\da-f]+)[ \t]+(.+?)[ \t]*$",
                             linked, re.MULTILINE)
        if len(matches) != 1 or (int(matches[0][0], 16), matches[0][1]) != (SECTION_SIZES[section], origin):
            raise ValueError(f"the map does not attribute the complete {section} to {origin}")


def audit_image_map(map_path, archive):
    audit_origins(map_path, dict.fromkeys(SECTION_SIZES, f"{archive.resolve()}({MEMBER})"))


def local_dependencies(elf):
    table = elf.get_section_by_name(".symtab")
    dependencies = {}
    for name in LOCAL_DEPENDENCIES:
        symbol, = table.get_symbol_by_name(name)
        section = elf.get_section(symbol["st_shndx"]).name
        dependencies[name] = (section, symbol["st_value"], symbol["st_size"],
                              symbol["st_info"], symbol["st_other"])
    return dependencies


def stage(pinned, sdk, output, *, source=SOURCE, entries_source=ENTRIES_SOURCE):
    retail = pinned[CONFIG]
    output = output.resolve()
    destination = output / CONFIG
    if destination.resolve() == retail.resolve():
        raise ValueError("choose an output directory outside the vendor archive directory")
    retail_member = read_member(retail, MEMBER)
    expected = data_signature(retail_member)
    expected_locals = local_dependencies(retail_member)
    sections, relocations, _ = expected
    platform = Path(sdk).resolve() / "platform"
    rail = platform / "radio/rail_lib"
    includes = (platform / "common/inc", rail / "common", rail / "chip/efr32/efr32xg2x",
                platform / "Device/SiliconLabs/EFR32MG21/Include", platform / "CMSIS/Core/Include")

    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        work = Path(directory)
        original, remainder = work / "retail.o", work / "remainder.o"
        with original.open("wb") as stream:
            subprocess.run(["arm-none-eabi-ar", "p", retail, MEMBER], stdout=stream, check=True)
        # Remove stale DWARF and expose the two local dependencies to the partial linker.
        subprocess.run(["arm-none-eabi-objcopy", "--strip-debug",
                        *(f"--remove-section={section}" for section in SECTION_SIZES),
                        *(f"--globalize-symbol={name}" for name in LOCAL_DEPENDENCIES),
                        original, remainder], check=True)

        replacements = {SECTION: (source, work / "coherent-descriptor.o"),
                        ENTRIES_SECTION: (entries_source, work / "coherent-entries.o")}
        for source_path, object_path in replacements.values():
            compile_c(source_path, object_path, "-DEFR32MG21A010F1024IM32", *(f"-I{path}" for path in includes))
        script = work / "sections.ld"
        # Keep both replacements in their original slots within the member's input section order.
        rules = "".join(f"  {name} : {{ *({name}) }}\n" for name in sections)
        script.write_text("SECTIONS\n{\n" + rules + "}\n")
        partial, member_map = work / "partial.o", work / "member.map"
        subprocess.run(["arm-none-eabi-ld", "-r", "-T", script, "-Map", member_map, "-o", partial,
                        remainder, *(obj for _, obj in replacements.values())], check=True)
        audit_origins(member_map, {section: str(obj) for section, (_, obj) in replacements.items()})

        combined = work / MEMBER
        subprocess.run(["arm-none-eabi-objcopy",
                        *(f"--localize-symbol={name}" for name in LOCAL_DEPENDENCIES),
                        partial, combined], check=True)

        with combined.open("rb") as stream:
            elf = ELFFile(stream)
            actual = data_signature(elf)
            if local_dependencies(elf) != expected_locals:
                raise ValueError("staging changed the local channel dependency symbols")
        if actual != expected or list(actual[0]) != list(sections):
            raise ValueError("staged config member differs in allocated bytes, section order, relocations, or exports")

        staged = work / CONFIG
        shutil.copyfile(retail, staged)
        subprocess.run(["arm-none-eabi-ar", "r", staged, combined], check=True)
        if members(staged) != members(retail):
            raise ValueError("staging changed the archive membership or order")
        staged.replace(destination)

    print(f"{sections[SECTION][2]} matching descriptor bytes, {len(relocations[SECTION])} matching relocations")
    print(f"{sections[ENTRIES_SECTION][2]} matching entry bytes, {len(relocations[ENTRIES_SECTION])} matching relocations")
    return destination
