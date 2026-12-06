# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Verify PA section ownership and the resulting firmware without flashing."""

import re
import shlex
import subprocess
from pathlib import Path

from .objects import digest

PA_SECTION = re.compile(r"\s*\.rodata\.RAIL_(?:TxPowerCurvesVbat|PiecewiseData[0-2]Vbat)\s*$")
MEMBER_LINE = re.compile(r"\s+0x[0-9a-f]+\s+0x([0-9a-f]+)\s+(.+)\(rail_pa_curves\.o\)\s*$")


def audit_map(path, archive):
    _, linked = path.read_text().split("Linker script and memory map", maxsplit=1)
    lines = iter(linked.splitlines())
    owners = []
    for line in lines:
        if PA_SECTION.fullmatch(line):
            match = MEMBER_LINE.fullmatch(next(lines, ""))
            if match:
                owners.append((int(match[1], 16), Path(match[2]).resolve()))
    if len(owners) != 4 or sum(amount for amount, _ in owners) != 236:
        raise ValueError("the link map does not contain the four complete PA sections")
    if any(owner != archive.resolve() for _, owner in owners):
        raise ValueError("a PA section still comes from an unexpected archive")


def replay_images(retail, staged, output, firmware_dir, recipe, *, additional=()):
    """Replay a private generated Makefile link command, with isolated outputs."""
    commands = [shlex.split(line) for line in recipe.read_text().splitlines()
                if "@build/release/linker_objs " in line]
    if len(commands) != 1 or Path(commands[0][0]).name != "arm-none-eabi-gcc":
        raise ValueError("expected one verbose Simplicity SDK GCC link command")
    link = commands[0]
    replacements = []
    for original, replacement in ((retail, staged), *additional):
        archive_index, = (i for i, arg in enumerate(link)
                          if (firmware_dir / arg).resolve() == original.resolve())
        replacements.append((archive_index, str(original.resolve()), str(replacement.resolve())))
    map_index, = (i for i, arg in enumerate(link) if arg.startswith("-Wl,-Map="))
    elf_index = link.index("-o") + 1

    for label, archive in (("control", retail), ("reconstructed", staged)):
        image = (output / label).resolve()
        args = link.copy()
        for index, original, replacement in replacements:
            args[index] = original if label == "control" else replacement
        args[map_index] = "-Wl,-Map=" + str(image.with_suffix(".map"))
        args[elf_index] = str(image.with_suffix(".out"))
        subprocess.run(args, cwd=firmware_dir, check=True)
        binary = image.with_suffix(".bin")
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", image.with_suffix(".out"), binary],
                       check=True)
        yield label, image, archive


def verify_image(retail, staged, output, firmware_dir, recipe, reference, *, audit=audit_map):
    for label, image, archive in replay_images(retail, staged, output, firmware_dir, recipe):
        audit(image.with_suffix(".map"), archive)
        binary = image.with_suffix(".bin")
        if binary.read_bytes() != reference.read_bytes():
            raise ValueError(f"{label} image disagrees with the supplied reference")
    print(f"{reference.stat().st_size} matching firmware bytes, SHA-256 {digest(reference)}")
