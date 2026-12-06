# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Inventory the pinned RAIL archives or stage a verified module archive."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from .accessors import ACCESSORS, FIRST_CHANNEL, select_accessors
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


def stage_pa(pinned, output, *, base=None):
    output = output.resolve()
    retail = pinned[CONFIG]
    destination = output / CONFIG
    if destination.resolve() == retail.resolve():
        raise SystemExit("choose an output directory outside the vendor archive directory")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        temporary = Path(directory)
        compiled = temporary / MEMBER
        patched = temporary / CONFIG
        compile_c(SOURCE, compiled)
        expected = data_signature(read_member(retail, MEMBER))
        with compiled.open("rb") as stream:
            actual = data_signature(ELFFile(stream))
        if actual != expected:
            raise SystemExit("PA object differs in allocated bytes, relocations, or exports")
        shutil.copyfile(retail if base is None else base, patched)
        subprocess.run(["arm-none-eabi-ar", "r", patched, compiled], check=True)
        if members(patched) != members(retail):
            raise SystemExit("PA replacement changed archive membership or order")
        patched.replace(destination)
    contents, relocations, _ = actual
    size = sum(len(s[-1]) for s in contents.values() if s[-1] is not None)
    print(f"{size} matching data bytes, {sum(map(len, relocations.values()))} matching relocations")
    return destination


def relink_options(parser):
    parser.add_argument("--firmware-dir", type=Path, required=True)
    parser.add_argument("--link-recipe", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)


def grade_accessors(pinned, symbols, survivors_dir, jobs):
    from .pilot import timed_report

    if survivors_dir is not None:
        survivors_dir.mkdir(parents=True, exist_ok=True)
    paths = [None if survivors_dir is None else survivors_dir / f"{symbol}.json" for symbol in symbols]
    workers = min(jobs, len(symbols))
    if workers == 1:
        reports = (timed_report(pinned, symbol, path) for symbol, path in zip(symbols, paths))
        return dict(zip(symbols, reports))
    with ProcessPoolExecutor(max_workers=workers) as executor:
        reports = executor.map(timed_report, repeat(pinned), symbols, paths)
        return dict(zip(symbols, reports))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", default=os.environ.get("SIMPLICITY_SDK_PATH"),
                        help="pinned Simplicity SDK checkout (or SIMPLICITY_SDK_PATH)")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("inventory", help="emit the archive and body inventory as JSON")
    subparsers.add_parser("channel-config", help="describe the coherent 2.4 GHz descriptor graph")
    pa = subparsers.add_parser("stage-pa", help="replace the PA object in a private archive copy")
    pa.add_argument("output", type=Path)
    descriptor = subparsers.add_parser("stage-channel-config", help="replace the coherent channel config in a private archive copy")
    descriptor.add_argument("output", type=Path)
    for command, component in (("relink-pa", "PA"), ("relink-channel-config", "coherent channel config")):
        relink = subparsers.add_parser(command, help=f"audit the {component} in a private cat-server relink")
        relink.add_argument("output", type=Path)
        relink_options(relink)

    driver_commands = {"accessors": None}
    driver_commands.update((spec.command, spec.symbol) for spec in ACCESSORS.values() if spec.command)
    for name, symbol in driver_commands.items():
        for action in ("stage", "relink"):
            command = subparsers.add_parser(f"{action}-{name}", help=f"{action} {symbol or 'a batch of driver accessors'}")
            command.add_argument("output", type=Path)
            command.set_defaults(driver_action=action)
            if symbol is None:
                command.add_argument("symbols", nargs="+", choices=tuple(ACCESSORS), metavar="SYMBOL")
            else:
                command.set_defaults(symbols=(symbol,))
            if action == "relink":
                relink_options(command)
                if symbol is None:
                    command.add_argument("--with-pa", action="store_true", help="include the PA data in the replacement link")
                    command.add_argument("--with-channel-config", action="store_true",
                                         help="include the coherent channel config in the replacement link")

    pilot = subparsers.add_parser("pilot", help="run an accessor differential fixture")
    pilot.add_argument("--symbol", default=FIRST_CHANNEL, choices=tuple(ACCESSORS), help="exact ELF symbol to grade")
    pilot.add_argument("--survivors", type=Path, help="write private mutation locations to this path")
    grade = subparsers.add_parser("grade-accessors", help="run differential fixtures for a batch of driver accessors")
    grade.add_argument("symbols", nargs="+", choices=tuple(ACCESSORS), metavar="SYMBOL")
    grade.add_argument("--survivors-dir", type=Path, help="write private mutation locations per symbol")
    grade.add_argument("--jobs", type=int, default=1, help="maximum number of body grades to run concurrently")
    args = parser.parse_args()
    if not args.sdk:
        parser.error("provide --sdk or set SIMPLICITY_SDK_PATH")
    if args.command == "grade-accessors" and args.jobs < 1:
        parser.error("--jobs must be positive")
    if hasattr(args, "symbols"):
        try:
            select_accessors(args.symbols)
        except ValueError as error:
            parser.error(str(error))
    pinned = archives(args.sdk)
    if args.command == "inventory":
        print(json.dumps(list(inventory(pinned)), indent=2))
    elif args.command == "channel-config":
        from .channel_config import graph
        print(json.dumps(graph(pinned), indent=2))
    elif args.command == "stage-pa":
        print(stage_pa(pinned, args.output))
    elif getattr(args, "driver_action", None) == "stage":
        from .get_channel import stage
        print(stage(pinned, args.output, args.symbols))
    elif args.command == "stage-channel-config":
        from .coherent_descriptor import stage
        print(stage(pinned, args.sdk, args.output))
    elif args.command == "relink-pa":
        from .relink import verify_image
        staged = stage_pa(pinned, args.output / "staged")
        print(staged)
        verify_image(pinned[CONFIG], staged, args.output, args.firmware_dir,
                     args.link_recipe, args.reference)
    elif getattr(args, "driver_action", None) == "relink":
        from .get_channel import stage, verify_image
        staging = args.output / "staged"
        staged = stage(pinned, staging, args.symbols)
        config = None
        audits = []
        if getattr(args, "with_channel_config", False):
            from .coherent_descriptor import audit_image_map, stage as stage_config
            config = stage_config(pinned, args.sdk, staging)
            audits.append(audit_image_map)
        if getattr(args, "with_pa", False):
            from .relink import audit_map
            config = stage_pa(pinned, staging, base=config)
            audits.append(audit_map)
        verify_image(pinned[DRIVER], staged, args.output, args.firmware_dir,
                     args.link_recipe, args.reference, args.symbols,
                     config=None if config is None else (pinned[CONFIG], config), config_audits=audits)
    elif args.command == "relink-channel-config":
        from .coherent_descriptor import audit_image_map, stage
        from .relink import verify_image
        staged = stage(pinned, args.sdk, args.output / "staged")
        verify_image(pinned[CONFIG], staged, args.output, args.firmware_dir,
                     args.link_recipe, args.reference, audit=audit_image_map)
    elif args.command == "pilot":
        from .pilot import verify
        print(json.dumps(verify(pinned, args.symbol, args.survivors), indent=2))
    elif args.command == "grade-accessors":
        reports = grade_accessors(pinned, args.symbols, args.survivors_dir, args.jobs)
        print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
