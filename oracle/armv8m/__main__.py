# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Inventory the pinned RAIL archives or stage a verified module archive."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from .objects import (CONFIG, DRIVER, TARGET, ELFFile, allocated, archives, compile_c,
                      data_signature, digest, functions, members, read_member)

MEMBER = "rail_pa_curves.o"
SOURCE = TARGET / "src/mgm210l-pa-curves.c"


def inventory(pinned):
    for name, archive in pinned.items():
        records = []
        for member in members(archive):
            elf = read_member(archive, member)
            sections = allocated(elf)
            bodies = [{"section": elf.get_section(i).name, "offset": offset,
                       "symbols": sorted({s.name for s in aliases})}
                      for (i, offset), aliases in sorted(functions(elf).items())]
            records.append({
                "member": member,
                "bodies": bodies,
                "flash_payload_bytes": sum(s["sh_size"] for s in sections.values()
                                           if s["sh_type"] != "SHT_NOBITS"),
                "arm_code_bytes": sum(s["sh_size"] for s in sections.values() if s["sh_flags"] & 4),
                "zero_fill_bytes": sum(s["sh_size"] for s in sections.values()
                                       if s["sh_type"] == "SHT_NOBITS"),
                "has_dwarf": elf.has_dwarf_info(strict=True),
            })
        yield {"archive": name, "archive_sha256": digest(archive), "members": records}


def stage_pa(pinned, output):
    output = output.resolve()
    retail = pinned[CONFIG]
    destination = output / CONFIG
    if destination.resolve() == retail.resolve():
        raise SystemExit("choose an output directory outside the vendor archive directory")
    with tempfile.TemporaryDirectory() as directory:
        temporary = Path(directory)
        compiled = temporary / MEMBER
        patched = temporary / CONFIG
        compile_c(SOURCE, compiled)
        expected = data_signature(read_member(retail, MEMBER))
        with compiled.open("rb") as stream:
            actual = data_signature(ELFFile(stream))
        if actual != expected:
            raise SystemExit("PA object differs in allocated bytes, relocations, or exports")
        shutil.copyfile(retail, patched)
        subprocess.run(["arm-none-eabi-ar", "r", patched, compiled], check=True)
        if members(patched) != members(retail):
            raise SystemExit("PA replacement changed archive membership or order")
        output.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(patched, destination)
    contents, relocations, _ = actual
    size = sum(len(s[-1]) for s in contents.values() if s[-1] is not None)
    print(f"{size} matching data bytes, {sum(map(len, relocations.values()))} matching relocations")
    print(output / CONFIG)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", default=os.environ.get("SIMPLICITY_SDK_PATH"),
                        help="pinned Simplicity SDK checkout (or SIMPLICITY_SDK_PATH)")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("inventory", help="emit the archive and body inventory as JSON")
    subparsers.add_parser("channel-config", help="describe the coherent 2.4 GHz descriptor graph")
    pa = subparsers.add_parser("stage-pa", help="replace the PA object in a private archive copy")
    pa.add_argument("output", type=Path)
    channel = subparsers.add_parser("stage-channel", help="replace the channel accessor in a private archive copy")
    channel.add_argument("output", type=Path)
    power = subparsers.add_parser("stage-tx-power", help="replace the raw power accessor in a private archive copy")
    power.add_argument("output", type=Path)
    rate = subparsers.add_parser("stage-symbol-rate", help="replace the symbol-rate accessor in a private archive copy")
    rate.add_argument("output", type=Path)
    descriptor = subparsers.add_parser("stage-channel-config", help="replace the coherent channel config in a private archive copy")
    descriptor.add_argument("output", type=Path)
    for command, component in (("relink-pa", "PA"), ("relink-channel", "channel accessor"),
                               ("relink-tx-power", "raw power accessor"),
                               ("relink-symbol-rate", "symbol-rate accessor"),
                               ("relink-channel-config", "coherent channel config")):
        relink = subparsers.add_parser(command, help=f"audit the {component} in a private cat-server relink")
        relink.add_argument("output", type=Path)
        relink.add_argument("--firmware-dir", type=Path, required=True)
        relink.add_argument("--link-recipe", type=Path, required=True)
        relink.add_argument("--reference", type=Path, required=True)
    pilot = subparsers.add_parser("pilot", help="run an accessor differential fixture")
    pilot.add_argument("--symbol", default="sl_rail_get_first_channel", help="exact ELF symbol to grade")
    pilot.add_argument("--survivors", type=Path, help="write private mutation locations to this path")
    args = parser.parse_args()
    if not args.sdk:
        parser.error("provide --sdk or set SIMPLICITY_SDK_PATH")
    pinned = archives(args.sdk)
    if args.command == "inventory":
        print(json.dumps(list(inventory(pinned)), indent=2))
    elif args.command == "channel-config":
        from .channel_config import graph
        print(json.dumps(graph(pinned), indent=2))
    elif args.command == "stage-pa":
        stage_pa(pinned, args.output)
    elif args.command in ("stage-channel", "stage-tx-power", "stage-symbol-rate"):
        from .get_channel import GET_CHANNEL, SYMBOL_RATE, TX_POWER, stage
        symbol = {"stage-channel": GET_CHANNEL, "stage-tx-power": TX_POWER, "stage-symbol-rate": SYMBOL_RATE}[args.command]
        print(stage(pinned, args.output, symbol))
    elif args.command == "stage-channel-config":
        from .coherent_descriptor import stage
        print(stage(pinned, args.sdk, args.output))
    elif args.command == "relink-pa":
        from .relink import verify_image
        staged = args.output / "staged"
        stage_pa(pinned, staged)
        verify_image(pinned[CONFIG], staged / CONFIG, args.output, args.firmware_dir,
                     args.link_recipe, args.reference)
    elif args.command in ("relink-channel", "relink-tx-power", "relink-symbol-rate"):
        from .get_channel import GET_CHANNEL, SYMBOL_RATE, TX_POWER, stage, verify_image
        symbol = {"relink-channel": GET_CHANNEL, "relink-tx-power": TX_POWER,
                  "relink-symbol-rate": SYMBOL_RATE}[args.command]
        staged = stage(pinned, args.output / "staged", symbol)
        verify_image(pinned[DRIVER], staged, args.output, args.firmware_dir,
                     args.link_recipe, args.reference, symbol)
    elif args.command == "relink-channel-config":
        from .coherent_descriptor import audit_image_map, stage
        from .relink import verify_image
        staged = stage(pinned, args.sdk, args.output / "staged")
        verify_image(pinned[CONFIG], staged, args.output, args.firmware_dir,
                     args.link_recipe, args.reference, audit=audit_image_map)
    else:
        from .pilot import ACCESSOR_NAMES, verify
        if args.symbol not in ACCESSOR_NAMES:
            parser.error(f"--symbol must be one of {', '.join(ACCESSOR_NAMES)}")
        print(json.dumps(verify(pinned, args.symbol, args.survivors), indent=2))


if __name__ == "__main__":
    main()
