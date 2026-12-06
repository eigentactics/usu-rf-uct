#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build our ESP32-S3 libcoexist from the oracle-verified C and relink an app against it.

Every libcoexist.a body is compiled exactly as the S3 oracle graded it (oracle/layout.CFLAGS,
the same source text and #define renames, the source directory's header folders beside it), so the
linked code is the verified code:
  - by default, the source of each body's strong ledger entry (ledger/esp32s3.json; all 97 have one);
  - with --trial: c3-source-trial.json rows with outcome "accepted" use the C3 source, unchanged except its
    renames, and every other row the source of the body's strong ledger entry.

The retail archive is kept for its data: every function symbol our objects define is weakened in
it, our objects go on the link line ahead of the archives, and --gc-sections drops the retail
bodies nothing references.  The audit then fails on any retail libcoexist code in the map, and lists
our functions that the S3 ROM linker script still binds to ROM (as retail does).

Usage:
  build_coex.py [--trial EVIDENCE/c3-source-trial.json] --out DIR
  build_coex.py ... --relink BUILD_DIR --target coex_station [--mac-libs DIR]   # also relink and audit
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PORT = Path(__file__).resolve().parent
REPO = PORT.parent.parent
sys.path.insert(0, str(PORT))
sys.path.insert(0, str(PORT.parent.parent / "oracle" / "xtensa"))      # the oracle package (oracle/xtensa/oracle)
from oracle import layout  # noqa: E402
import linkcmd  # noqa: E402

GCC, OBJCOPY, NM, AR = "xtensa-esp32s3-elf-gcc", "xtensa-esp32s3-elf-objcopy", "xtensa-esp32s3-elf-nm", "xtensa-esp32s3-elf-ar"
# build_radio.py --coverage sets ["-finstrument-functions"]: a coverage image, never a replacement image
EXTRA_CFLAGS = []
# Retail statics (stripped names) that the verified sources reference: member -> (symbol, section, kind).
# The sections are the ones the oracle binds the same names to (families/coexist*.py).
STATICS = {
    "coexist_core.o": [("coex_enabled_ref", ".bss.coex_enabled_ref", "object"),
                       ("rodata_CSWTCH_26", ".rodata.CSWTCH$26", "object")],          # coex_core_timer_idx_get's table
    "coexist_param.o": [("bss_s_coex_rom_data_init", ".bss.s_coex_rom_data_init", "object")],
    "coexist_api.o": [("s_set_lpclk_source_cb", ".bss.s_set_lpclk_source_cb", "object"),       # the C3 sources' name
                      ("bss_s_set_lpclk_source_cb", ".bss.s_set_lpclk_source_cb", "object")],  # the S3 sources' name
    "coexist_dbg.o": [("dram1_2", ".dram1.2", "object")],          # s_coex_gpio_debug_cb (4 bytes)
}
RETAIL = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/esp_coex/lib/esp32s3/libcoexist.a"
# GCC's clone name in the C3 sources -> the verified S3 body (coex_core_unlock$isra$0).
DEFSYMS = {"coex_core_unlock.isra.0": "coex_core_unlock_isra_0"}
EXEC = re.compile(r"^\s*(\.text|\.literal|\.iram1|\.iram|\.wifi0iram|\.wifirxiram|\.wifislpiram)")



def c3_path(source):
    """A c3trial row names the C3 source as the development tree did (baseline/...); here it is targets/esp32c3/baseline/."""
    return "targets/esp32c3/" + source if source.startswith("baseline/") else source


def sources(trial=None):
    """(name, source, renames, origin) for every libcoexist.a body.  Without a trial: the source of each body's strong
    ledger entry (all 97 bodies have one since 2026-12-06), refused if any body has none."""
    ledger = json.loads((PORT.parent.parent / "ledger/esp32s3.json").read_text())["entries"]
    if trial is None:
        from oracle import catalog
        bodies = [body for body in json.loads(catalog.CATALOG.read_text())["bodies"] if body["archive"] == "libcoexist.a"]
        out = []
        for body in bodies:
            name = next((n for n in body["names"] if n in ledger), None)
            entry = ledger.get(name)
            if not entry or entry["evidence_strength"] != "strong":
                sys.exit(f"libcoexist body {body['names'] or body['section']}: no strong ledger entry")
            out.append((name, REPO / entry["source"].split(":", 1)[-1], {}, "s3"))
        return out
    out = []
    for row in json.loads(Path(trial).read_text()):
        name = row["function"]
        if row["outcome"] == "accepted":
            renames = {}
            for item in row.get("substitutions") or []:
                old, rest = item.split(" -> ", 1)
                renames[old] = rest.split(" (", 1)[0]
            out.append((name, REPO / c3_path(row["c3_source"]), renames, "c3"))
            continue
        entry = ledger.get(name)
        if not entry or entry.get("evidence_strength") != "strong" or "libcoexist" not in entry["archive"]:
            sys.exit(f"{name}: C3 source not accepted and no strong S3 ledger entry")
        out.append((name, REPO / entry["source"].split(":", 1)[-1], {}, "s3"))
    return out


def compile_all(rows, out):
    objs = []
    for name, path, renames, origin in rows:
        obj = out / "objs" / (name.replace("$", "_") + ".o")
        obj.parent.mkdir(exist_ok=True)
        if origin == "s3":              # graded in place (its includes are relative to the repo)
            subprocess.run([GCC, *layout.CFLAGS, *EXTRA_CFLAGS, "-c", str(path), "-o", str(obj)], check=True)
            objs.append(obj)
            continue
        work = out / "src" / name.replace("$", "_")
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        defines = "".join(f"#define {old} {new}\n" for old, new in sorted(renames.items()))
        (work / "candidate.c").write_text(defines + path.read_text())
        for item in path.parent.iterdir():
            if item.is_dir():
                shutil.copytree(item, work / item.name)
        subprocess.run([GCC, *layout.CFLAGS, *EXTRA_CFLAGS, "-c", str(work / "candidate.c"), "-o", str(obj)], check=True)
        objs.append(obj)
    return objs


def defined_functions(objs):
    names = set()
    for obj in objs:
        for line in subprocess.check_output([NM, "--defined-only", str(obj)], text=True).splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[1] in "T":
                names.add(parts[2])
    return names


def retail_iram():
    """Functions the retail archive puts in IRAM (.iram1.N / .coexiram.N sections)."""
    out = subprocess.check_output(["xtensa-esp32s3-elf-objdump", "-t", str(RETAIL)], text=True)
    found = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 6 and parts[-3].startswith((".iram1", ".coexiram")) and "F" in parts[2:4]:
            found.add(parts[-1])
    return found


def place_like_retail(objs, iram):
    """Put each verified function where retail puts it: IRAM functions in .iram1.<name> (with their
    .literal), everything else in .text.<name>; returns {function: (old section, new section)}."""
    moved = {}
    for obj in objs:
        table = subprocess.check_output(["xtensa-esp32s3-elf-objdump", "-t", str(obj)], text=True).splitlines()
        renames = []
        for line in table:
            parts = line.split()
            if len(parts) < 6 or "F" not in parts[2:4] or parts[1] != "g":
                continue
            name, section = parts[-1], parts[-3]
            want = f".iram1.{name}" if name in iram else f".text.{name}"
            if section != want:
                renames.append((section, want))
                moved[name] = (section, want)
        flags = []
        for old, new in renames:
            flags.append(f"--rename-section={old}={new}")
            lit_old = old.replace(".text.", ".literal.", 1) if old.startswith(".text.") else old + ".literal"
            lit_new = new + ".literal" if new.startswith(".iram1.") else new.replace(".text.", ".literal.", 1)
            flags.append(f"--rename-section={lit_old}={lit_new}")
        if flags:
            subprocess.run([OBJCOPY, *flags, str(obj)], check=True)
    return moved


def weakened_archive(names, out):
    retail = RETAIL
    archive = out / "libcoexist.a"
    shutil.copy(retail, archive)
    args = [f"--weaken-symbol={n}" for n in sorted(names)]
    subprocess.run([OBJCOPY, *args, str(archive)], check=True)
    # Name the stripped statics the verified C reaches, at the very sections the oracle bound them to.
    work = out / "members"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    for member, adds in sorted(STATICS.items()):
        subprocess.run([AR, "x", str(archive), member], cwd=work, check=True)
        flags = [f"--add-symbol={sym}={section}:0,global,{kind}" for sym, section, kind in adds]
        subprocess.run([OBJCOPY, *flags, member], cwd=work, check=True)
        subprocess.run([AR, "r", str(archive), member], cwd=work, check=True)
    return retail, archive


def relink_argv(bdir, target, stem, objs, archive, mac_libs=None):
    """The app's link command as argv: our objects and the weakened archive in place of libcoexist.a,
    with MAC_LIBS also relink_app.py's MAC swap, and the DEFSYMS aliases."""
    text = subprocess.check_output(["ninja", "-C", str(bdir), "-t", "commands", f"{target}.elf"], text=True)
    argv = linkcmd.link_argv(text, target)
    argv, n = linkcmd.replace_archive(argv, "libcoexist.a", [*objs, archive], count=1)
    assert n == 1, "libcoexist.a not on the link line"
    argv, _ = linkcmd.replace_archive(argv, "libcoexist.a", [archive])
    extra = []
    if mac_libs:
        ldir = Path(mac_libs).resolve()
        argv, _ = linkcmd.replace_archive(argv, "libnet80211.a", [ldir / "libnet80211.a"])
        argv, _ = linkcmd.replace_archive(argv, "libcore.a", [ldir / "libcore.a"])
        argv, _ = linkcmd.replace_archive(argv, "libpp.a", [ldir / "libpp.a", "esp-idf/main/libmain.a"])
        argv = linkcmd.replace_script(argv, "esp32s3.rom.ld", PORT / "esp32s3.rom.noromwifi.ld")
        argv = linkcmd.replace_script(argv, "sections.ld", "sections_ours.ld")
        extra += ["-u", "wifi_assert"]
    extra += [f"-Wl,--defsym={linkcmd.symbol(a)}={linkcmd.defsym_value(b)}" for a, b in DEFSYMS.items()]
    return linkcmd.retarget(argv, target, stem, extra)


def relink(build, target, objs, archive, mac_libs, out):
    bdir = Path(build).resolve()
    stem = linkcmd.stem(f"{linkcmd.stem(target)}_ours_coex" if not mac_libs else f"{target}_ours")
    if mac_libs:
        # exactly relink_app.py's MAC relink: our archives, libmain after libpp, the no-ROM-Wi-Fi script,
        # retail-matched MAC IRAM placement, and -u wifi_assert
        import relink_app
        relink_app.build_sections_ours(bdir, os.environ.get("IDF_PATH", os.path.expanduser("~/esp/esp-idf")))
    argv = relink_argv(bdir, target, stem, objs, archive, mac_libs)
    subprocess.run(argv, cwd=bdir, check=True)
    subprocess.run(["esptool", "--chip", "esp32s3", "elf2image", "--flash-mode", "dio", "--flash-freq", "80m",
                    "--flash-size", "4MB", "-o", str(bdir / f"{stem}.bin"), str(bdir / f"{stem}.elf")],
                   check=True, stdout=subprocess.DEVNULL)
    return bdir / f"{stem}.elf", bdir / f"{stem}.map"


def audit(elf, mapfile, names, objs, iram):
    text = mapfile.read_text(errors="replace")
    text = text[text.index("Linker script and memory map"):]     # not the "Discarded input sections" list
    retail_code = []
    # input-section lines: " .text.foo  0xADDR  0xSIZE  path/libcoexist.a(member.o)"
    for m in re.finditer(r"^ (\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S*libcoexist\.a\((\S+)\))", text, re.M):
        section, addr, size, _, member = m.groups()
        if int(size, 16) and int(addr, 16) and EXEC.match(section):
            retail_code.append((member, section, int(size, 16)))
    symbols = {}
    for line in subprocess.check_output([NM, str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3:
            symbols.setdefault(parts[2], int(parts[0], 16))
    rom = sorted(n for n in names if n in symbols and 0x40000000 <= symbols[n] < 0x40060000)
    linked = sorted(n for n in names if n in symbols and not (0x40000000 <= symbols[n] < 0x40060000))
    ours_in_map = sum(text.count(str(o)) > 0 for o in objs)
    retail_mac = sorted(set(re.findall(r"esp_wifi/lib/esp32s3/lib(?:net80211|pp|core)\.a", text)))
    in_iram = lambda a: 0x40370000 <= a < 0x403E0000
    misplaced = sorted(n for n in linked if in_iram(symbols[n]) != (n in iram))
    return dict(retail_code_sections=retail_code, ours_defined=len(names), ours_linked_from_c=len(linked),
                ours_linked_from_c_names=sorted(linked),
                ours_bound_to_rom=rom, objects_referenced_in_map=ours_in_map,
                linked_in_iram=sorted(n for n in linked if in_iram(symbols[n])), misplaced=misplaced,
                retail_mac_archives_in_map=retail_mac)


def prepare(rows, out):
    """Compile, place like retail and weaken retail: (objs, archive, names, iram, sections moved).  (build_radio.py too.)"""
    objs = compile_all(rows, out)
    names = defined_functions(objs)
    iram = retail_iram()
    moved = place_like_retail(objs, iram)
    _, archive = weakened_archive(names, out)
    return objs, archive, names, iram, moved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trial", help="a c3-source-trial.json (default: the strong ledger entries of every body)")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--relink")
    ap.add_argument("--target", type=linkcmd.arg_type(linkcmd.stem))
    ap.add_argument("--mac-libs")
    args = ap.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = sources(args.trial)
    objs, archive, names, iram, moved = prepare(rows, args.out)
    print(f"{len(rows)} bodies ({sum(r[3] == 'c3' for r in rows)} C3 source, {sum(r[3] == 's3' for r in rows)} S3 source); "
          f"{len(names)} global functions; retail archive weakened: {archive}")
    if not args.relink:
        return
    elf, mapfile = relink(args.relink, args.target, objs, archive, args.mac_libs, args.out)
    result = audit(elf, mapfile, names, objs, iram)
    result["sections_moved"] = moved
    (args.out / f"audit-{elf.stem}.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 20 else f"{len(v)} items") for k, v in result.items()}, indent=1))
    sys.exit(1 if result["retail_code_sections"] or result["misplaced"] or (args.mac_libs and result["retail_mac_archives_in_map"]) else 0)


if __name__ == "__main__":
    main()
