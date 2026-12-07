#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""One relinked image with any combination of our libphy, our libcoexist and our pure-C MAC.

A thin layer over build_phy.py and build_coex.py: each library is prepared exactly as its own script prepares it
(the same sources, compile flags, weakened retail archive, static bindings and retail placement), and the app's
link command is then rewritten once for all of them:
  --phy                 our libphy: the libphy.a ledger entries of --phy-set, compiled as build_phy.py does
  --phy-set strong      (default) strong entries only
  --phy-set all-accepted  also the survivors-pending, provisional, partial, single-engine and fixture-held entries:
                        every libphy entry the ledger holds was recorded from an accepted (held: accepted_held)
                        grade of its source; revoked entries stay out.  FOR AN EXPERIMENTAL A/B IMAGE ONLY: the
                        image then holds code whose evidence is not strong, and the audit says so at its top
                        (INCLUDES_NON_STRONG_CODE, with the functions by strength).
  --coex [TRIAL]        our libcoexist: every body's strong ledger entry, or a c3-source-trial.json first (build_coex.py)
  --mac-libs DIR        our libnet80211/libpp/libcore (build_libs.py output), as build_coex.py and relink_app.py
                        link them: libmain after libpp, the no-ROM-Wi-Fi ROM script, retail-matched MAC IRAM
                        placement (sections_ours.ld), -u wifi_assert

Audit (audit-STEM.json; exit 1 on any failure):
  libphy      build_phy.audit: no replaced function resolving to retail code, no retail section holding only
              replaced functions, none misplaced, every g_phyFuns override that has C resolves to ours
  libcoexist  build_coex.audit: no retail libcoexist code section, none misplaced
  MAC         no retail libnet80211/libpp/libcore archive in the map, and audit_rom_shadow.py clean (no ROM
              script assignment shadows our MAC, none of our MAC symbols resolves to ROM in the ELF)
Per library it reports how many functions are ours (linked from C), retail, and bound to ROM.

Usage:
  build_radio.py --relink BUILD_DIR --target coex_station --out DIR --stem NAME
                 [--phy] [--phy-set strong|all-accepted] [--phy-only FILE] [--coex TRIAL.json] [--mac-libs DIR]
The image is BUILD_DIR/<target>_<stem>.elf/.bin; it is refused unless at least one library is chosen.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PORT = Path(__file__).resolve().parent
sys.path.insert(0, str(PORT))
sys.path.insert(0, str(PORT.parent.parent / "oracle" / "xtensa"))      # the oracle package (oracle/xtensa/oracle)
import build_coex  # noqa: E402
import build_phy  # noqa: E402
import linkcmd  # noqa: E402

NM = "xtensa-esp32s3-elf-nm"
ROM = (0x40000000, 0x40060000)
SETS = {"strong": build_phy.STRONG, "all-accepted": build_phy.ALL_ACCEPTED}


MAC_ARCHIVES = ("libnet80211.a", "libpp.a", "libcore.a")


def partial_rom_script(out, ldir, archives):
    """esp32s3.rom.ld with exactly the ROM assignments of symbols our chosen MAC ARCHIVES define commented out, for a
    partial MAC relink (anomaly bisection): the retail archives left in keep their ROM bindings as retail does."""
    idf = Path(os.environ.get("IDF_PATH", os.path.expanduser("~/esp/esp-idf")))
    stock = (idf / "components/esp_rom/esp32s3/ld/esp32s3.rom.ld").read_text()
    defined = set()
    for name in archives:
        text = subprocess.check_output([NM, "--defined-only", "-g", str(Path(ldir) / name)], text=True)
        defined |= {line.split()[-1] for line in text.splitlines() if len(line.split()) == 3}
    lines = []
    for line in stock.splitlines():
        found = re.match(r"\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=", line)
        lines.append(f"/* {line} */" if found and found.group(1) in defined else line)
    path = Path(out) / "esp32s3.rom.partialmac.ld"
    path.write_text("\n".join(lines) + "\n")
    return path


def link_argv(bdir, target, stem, phy=None, coex=None, mac_libs=None, mac_archives=None):
    """The app's link command with each chosen library swapped in, retargeted to TARGET_STEM.elf."""
    text = subprocess.check_output(["ninja", "-C", str(bdir), "-t", "commands", f"{target}.elf"], text=True)
    argv = linkcmd.link_argv(text, target)
    extra = []
    if phy:
        objs, archive = phy
        argv, n = linkcmd.replace_archive(argv, "libphy.a", [*objs, archive], count=1)
        if n != 1:
            raise SystemExit("libphy.a not on the link line")
        argv, _ = linkcmd.replace_archive(argv, "libphy.a", [archive])
    if coex:
        objs, archive = coex
        argv, n = linkcmd.replace_archive(argv, "libcoexist.a", [*objs, archive], count=1)
        if n != 1:
            raise SystemExit("libcoexist.a not on the link line")
        argv, _ = linkcmd.replace_archive(argv, "libcoexist.a", [archive])
        extra += [f"-Wl,--defsym={linkcmd.symbol(a)}={linkcmd.defsym_value(b)}" for a, b in build_coex.DEFSYMS.items()]
    if mac_libs:
        ldir = Path(mac_libs).resolve()
        chosen = mac_archives or MAC_ARCHIVES
        if "libnet80211.a" in chosen:
            argv, _ = linkcmd.replace_archive(argv, "libnet80211.a", [ldir / "libnet80211.a"])
        if "libcore.a" in chosen:
            argv, _ = linkcmd.replace_archive(argv, "libcore.a", [ldir / "libcore.a"])
        if "libpp.a" in chosen:
            argv, _ = linkcmd.replace_archive(argv, "libpp.a", [ldir / "libpp.a", "esp-idf/main/libmain.a"])
        rom = (PORT / "esp32s3.rom.noromwifi.ld" if set(chosen) == set(MAC_ARCHIVES)
               else partial_rom_script(bdir, ldir, chosen))
        argv = linkcmd.replace_script(argv, "esp32s3.rom.ld", rom)
        argv = linkcmd.replace_script(argv, "sections.ld", "sections_ours.ld")
        extra += ["-u", "wifi_assert"]
    return linkcmd.retarget(argv, target, stem, extra)


def mac_audit(elf, mapfile, mac_libs, archives=None):
    """Our MAC in the ELF: functions ours (linked from our archives), retail MAC archives in the map, ROM-shadowed
    symbols (audit_rom_shadow.py), and the shadow audit's own exit status."""
    text = mapfile.read_text(errors="replace")
    text = text[text.index("Linker script and memory map"):]
    retail = sorted(set(re.findall(r"esp_wifi/lib/esp32s3/lib(?:net80211|pp|core)\.a", text)))
    ldir = Path(mac_libs).resolve()
    ours = set()
    for lib in (archives or MAC_ARCHIVES):
        out = subprocess.check_output([NM, "--defined-only", str(ldir / lib)], text=True)
        ours |= {l.split()[2] for l in out.splitlines() if len(l.split()) == 3 and l.split()[1] in "Tt"}
    symbols = {}
    for line in subprocess.check_output([NM, str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3:
            symbols.setdefault(parts[2], int(parts[0], 16))
    linked = {n for n in ours if n in symbols}
    in_rom = sorted(n for n in linked if ROM[0] <= symbols[n] < ROM[1])
    shadow = subprocess.run([sys.executable, "-B", str(PORT / "audit_rom_shadow.py"), "--libs-dir", str(ldir), str(elf)],
                            capture_output=True, text=True)
    return dict(counts=dict(ours_functions_defined=len(ours), linked_from_c=len(linked) - len(in_rom),
                            bound_to_rom=len(in_rom), retail_mac_archives_in_map=len(retail)),
                retail_mac_archives_in_map=retail, ours_bound_to_rom=in_rom,
                rom_shadow_audit=dict(exit=shadow.returncode, output=shadow.stdout.strip()[-2000:]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--relink", required=True, help="IDF build directory of the app")
    ap.add_argument("--target", required=True, type=linkcmd.arg_type(linkcmd.stem), help="the app's ELF stem (coex_station)")
    ap.add_argument("--out", required=True, type=Path, help="work directory (objects, weakened archives, audit)")
    ap.add_argument("--stem", required=True, type=linkcmd.arg_type(linkcmd.stem), help="image name: TARGET_STEM.elf")
    ap.add_argument("--phy", action="store_true", help="our libphy")
    ap.add_argument("--phy-set", choices=sorted(SETS), default="strong")
    ap.add_argument("--phy-only", type=Path, metavar="FILE",
                    help="investigation subset: only the --phy-set functions named in FILE (one per line, # comments) "
                         "are linked from C; the rest of libphy stays retail (the audit records the subset)")
    ap.add_argument("--phy-source", action="append", default=[], metavar="NAME=FILE",
                    help="investigation: compile FILE instead of the ledger source of NAME (recorded in the audit)")
    ap.add_argument("--coex", nargs="?", const="ledger", metavar="TRIAL",
                    help="our libcoexist: the strong ledger entries (no value), or a c3-source-trial.json (build_coex.py)")
    ap.add_argument("--mac-libs", help="our MAC archives (build_libs.py output)")
    ap.add_argument("--mac-archives", help="with --mac-libs: only these of libnet80211.a,libpp.a,libcore.a (comma list); the "
                                           "others stay retail (anomaly bisection; the audit then expects them in the map)")
    ap.add_argument("--coverage", action="store_true",
                    help="compile our libphy/libcoexist with -finstrument-functions for board reach (the app must link "
                         "targets/esp32s3/coverage/s3_coverage.c and --wrap=app_main: phy_ab/build.sh COVERAGE=1)")
    args = ap.parse_args()
    if not (args.phy or args.coex or args.mac_libs):
        ap.error("choose at least one of --phy, --coex, --mac-libs")
    mac_archives = tuple(a.strip() for a in args.mac_archives.split(",")) if args.mac_archives else None
    if mac_archives and not set(mac_archives) <= set(MAC_ARCHIVES):
        ap.error(f"--mac-archives: choose from {', '.join(MAC_ARCHIVES)}")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bdir = Path(args.relink).resolve()
    stem = linkcmd.stem(f"{args.target}_{args.stem}")
    report = dict(image=stem, libraries=[k for k, v in (("libphy", args.phy), ("libcoexist", args.coex), ("mac", args.mac_libs)) if v])
    phy = coex = None
    if args.coverage:
        build_phy.EXTRA_CFLAGS[:] = build_coex.EXTRA_CFLAGS[:] = ["-finstrument-functions"]
        report["coverage"] = "instrumented: -finstrument-functions on our libphy/libcoexist (reach evidence image)"
    if args.phy:
        rows = build_phy.sources(strengths=SETS[args.phy_set])
        if args.phy_only:
            only = {l.split("#", 1)[0].strip() for l in args.phy_only.read_text().splitlines()} - {""}
            unknown = sorted(only - {name for name, *_ in rows})
            if unknown:
                sys.exit(f"--phy-only names outside --phy-set {args.phy_set}: {unknown}")
            rows = [row for row in rows if row[0] in only]
            report["phy_only"] = sorted(only)
        if args.phy_source:
            swap = dict(item.split("=", 1) for item in args.phy_source)
            missing = sorted(set(swap) - {name for name, *_ in rows})
            if missing:
                sys.exit(f"--phy-source names not in the libphy set: {missing}")
            rows = [(name, Path(swap[name]).resolve(), renames, origin) if name in swap else (name, path, renames, origin)
                    for name, path, renames, origin in rows]
            report["phy_source_overrides"] = {name: str(Path(path).resolve()) for name, path in sorted(swap.items())}
        ledger = json.loads((PORT.parent.parent / "ledger/esp32s3.json").read_text())["entries"]
        by_strength = {}
        for name, *_ in rows:
            by_strength.setdefault(ledger[name]["evidence_strength"], []).append(name)
        report["phy_set"] = args.phy_set
        report["phy_sources_by_strength"] = {k: len(v) for k, v in sorted(by_strength.items())}
        non_strong = {k: sorted(v) for k, v in sorted(by_strength.items()) if k != "strong"}
        report["INCLUDES_NON_STRONG_CODE"] = bool(non_strong)
        if non_strong:
            report["WARNING"] = ("EXPERIMENTAL A/B IMAGE: this image links libphy C whose evidence is NOT strong ("
                                 + ", ".join(f"{len(v)} {k}" for k, v in non_strong.items()) + "). Not a replacement claim.")
            report["non_strong_functions"] = non_strong
        phy_dir = out / "phy"
        phy_dir.mkdir(exist_ok=True)
        objs, archive, names, where, sizes, iram, moved, summary = build_phy.prepare(rows, phy_dir)
        if summary["compile_failed"] or summary["duplicate_definitions"] or summary["own_data_definitions"] or summary["defined_but_not_retail_libphy"]:
            sys.exit(f"refusing to relink: libphy compile failures or unexpected definitions (see {phy_dir / 'build.json'})")
        phy = (objs, archive, names, where, sizes, iram, moved)
    if args.coex:
        coex_dir = out / "coex"
        coex_dir.mkdir(exist_ok=True)
        rows = build_coex.sources(None if args.coex == "ledger" else args.coex)
        coex = build_coex.prepare(rows, coex_dir)
    if args.mac_libs:
        import relink_app
        relink_app.build_sections_ours(bdir, os.environ.get("IDF_PATH", os.path.expanduser("~/esp/esp-idf")))
    argv = link_argv(bdir, args.target, stem, phy=(list(phy[0].values()), phy[1]) if phy else None,
                     coex=(coex[0], coex[1]) if coex else None, mac_libs=args.mac_libs, mac_archives=mac_archives)
    subprocess.run(argv, cwd=bdir, check=True)
    subprocess.run(["esptool", "--chip", "esp32s3", "elf2image", "--flash-mode", "dio", "--flash-freq", "80m",
                    "--flash-size", "4MB", "-o", str(bdir / f"{stem}.bin"), str(bdir / f"{stem}.elf")],
                   check=True, stdout=subprocess.DEVNULL)
    elf, mapfile = bdir / f"{stem}.elf", bdir / f"{stem}.map"
    report["elf"], report["bin"] = str(elf), str(bdir / f"{stem}.bin")
    failures = []
    if phy:
        objs, archive, names, where, sizes, iram, moved = phy
        result = build_phy.audit(elf, mapfile, names, objs, where, sizes, iram, build_phy.installed_overrides())
        result["sections_moved"] = moved
        report["libphy"] = result
        if build_phy.failed_audit(result):
            failures.append("libphy")
    if coex:
        objs, archive, names, iram, moved = coex
        result = build_coex.audit(elf, mapfile, names, objs, iram)
        result["sections_moved"] = moved
        result["counts"] = dict(ours_defined=result["ours_defined"], linked_from_c=result["ours_linked_from_c"],
                                bound_to_rom=len(result["ours_bound_to_rom"]), retail_code_sections=len(result["retail_code_sections"]))
        result.pop("retail_mac_archives_in_map", None)        # the MAC is audited on its own below
        report["libcoexist"] = result
        if result["retail_code_sections"] or result["misplaced"]:
            failures.append("libcoexist")
    if args.mac_libs:
        result = mac_audit(elf, mapfile, args.mac_libs, mac_archives)
        report["mac"] = result
        if mac_archives and set(mac_archives) != set(MAC_ARCHIVES):
            # partial (bisection): exactly the unchosen archives stay retail, and none of our chosen functions is ROM-bound
            report["mac_archives"] = sorted(mac_archives)
            expect = sorted(f"esp_wifi/lib/esp32s3/{a}" for a in MAC_ARCHIVES if a not in mac_archives)
            if result["retail_mac_archives_in_map"] != expect or result["ours_bound_to_rom"]:
                failures.append("mac")
        elif result["retail_mac_archives_in_map"] or result["rom_shadow_audit"]["exit"]:
            failures.append("mac")
    report["audit"] = "FAIL: " + ", ".join(failures) if failures else "clean"
    (out / f"audit-{stem}.json").write_text(json.dumps(report, indent=1) + "\n")
    brief = {k: v for k, v in report.items() if k not in ("libphy", "libcoexist", "mac", "non_strong_functions")}
    brief.update({lib: report[lib]["counts"] for lib in ("libphy", "libcoexist", "mac") if lib in report})
    print(json.dumps(brief, indent=1))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
