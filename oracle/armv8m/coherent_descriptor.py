# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Replace the coherent descriptor while preserving the module config layout."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .channel_config import ROOT
from .objects import CONFIG, ELFFile, TARGET, compile_c, data_signature, members, read_member

MEMBER = "rail_config.o"
SOURCE = TARGET / "src/mgm210l-coherent-channel-config.c"
SECTION = f".rodata.{ROOT}"
DESCRIPTOR_SIZE = 24
INPUT_SECTION = re.compile(rf"^[ \t]+{re.escape(SECTION)}[ \t]*\n"
                           r"[ \t]+0x[\da-f]+[ \t]+0x([\da-f]+)[ \t]+(.+?)[ \t]*$", re.MULTILINE)


def audit_origin(map_path, origin):
    _, linked = map_path.read_text().split("Linker script and memory map", maxsplit=1)
    matches = INPUT_SECTION.findall(linked)
    if len(matches) != 1 or (int(matches[0][0], 16), matches[0][1]) != (DESCRIPTOR_SIZE, origin):
        raise ValueError(f"the map does not attribute the complete coherent descriptor to {origin}")


def audit_image_map(map_path, archive):
    audit_origin(map_path, f"{archive.resolve()}({MEMBER})")


def stage(pinned, sdk, output, *, source=SOURCE):
    retail = pinned[CONFIG]
    output = output.resolve()
    destination = output / CONFIG
    if destination.resolve() == retail.resolve():
        raise ValueError("choose an output directory outside the vendor archive directory")
    expected = data_signature(read_member(retail, MEMBER))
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
        # DWARF refers to the removed vendor definition. Drop it from the staging copy.
        subprocess.run(["arm-none-eabi-objcopy", "--strip-debug", f"--remove-section={SECTION}",
                        original, remainder], check=True)

        descriptor = work / "coherent-descriptor.o"
        compile_c(source, descriptor, "-DEFR32MG21A010F1024IM32", *(f"-I{path}" for path in includes))
        script = work / "sections.ld"
        # Keep the descriptor in the original slot within the member's input section order.
        rules = "".join(f"  {name} : {{ *({name}) }}\n" for name in sections)
        script.write_text("SECTIONS\n{\n" + rules + "}\n")
        combined, member_map = work / MEMBER, work / "member.map"
        subprocess.run(["arm-none-eabi-ld", "-r", "-T", script, "-Map", member_map, "-o", combined,
                        remainder, descriptor], check=True)
        audit_origin(member_map, str(descriptor))

        with combined.open("rb") as stream:
            actual = data_signature(ELFFile(stream))
        if actual != expected or list(actual[0]) != list(sections):
            raise ValueError("staged config member differs in allocated bytes, section order, relocations, or exports")

        staged = work / CONFIG
        shutil.copyfile(retail, staged)
        subprocess.run(["arm-none-eabi-ar", "r", staged, combined], check=True)
        if members(staged) != members(retail):
            raise ValueError("staging changed the archive membership or order")
        staged.replace(destination)

    print(f"{sections[SECTION][2]} matching descriptor bytes, {len(relocations[SECTION])} matching relocations")
    return destination
