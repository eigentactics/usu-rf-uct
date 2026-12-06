#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Relink an ESP-IDF v6.1.1 esp32s3 app against our pure-C Wi-Fi MAC archives,
esp32s3.rom.noromwifi.ld, and retail-matched IRAM placement (sections_ours.ld),
then audit the map for 0 retail MAC objects."""
import argparse, os, pathlib, re, subprocess, sys

import linkcmd

PORT = pathlib.Path(__file__).resolve().parent

def build_sections_ours(bdir, idf_path):
    objdump = "xtensa-esp32s3-elf-objdump"
    retail_iram = {"libpp.a": set(), "libnet80211.a": set()}
    for lib in retail_iram:
        p = pathlib.Path(idf_path) / "components/esp_wifi/lib/esp32s3" / lib
        out = subprocess.check_output([objdump, "-t", str(p)], text=True)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 6 and "F" in parts[2:4] and "iram" in parts[3].lower():
                retail_iram[lib].add(parts[-1])

    sec_in = (bdir / "esp-idf/esp_system/ld/sections.ld").read_text()
    iram_rules = [f"    *{lib}:(.literal.{fn} .text.{fn})"
                  for lib, fns in retail_iram.items() for fn in sorted(fns)]
    iram_block = "\n    /* Pure-C S3 Wi-Fi MAC IRAM placement (matches retail IRAM set) */\n" + "\n".join(iram_rules) + "\n"
    anchor = "*libpp.a:(.wifislprxiram .wifislprxiram.*)"
    assert anchor in sec_in, "anchor not found in sections.ld"
    (bdir / "esp-idf/esp_system/ld/sections_ours.ld").write_text(sec_in.replace(anchor, anchor + iram_block, 1))
    return retail_iram["libpp.a"] | retail_iram["libnet80211.a"]

def relink_argv(bdir, ldir, norom, target, out, extra_u=()):
    """The app's own link command, edited as argv: our MAC archives, libmain after libpp, the
    no-ROM-Wi-Fi script, sections_ours.ld, -u wifi_assert (+ EXTRA_U), output OUT.elf/OUT.map."""
    target, out = linkcmd.stem(target), linkcmd.stem(out)
    extra_u = [linkcmd.symbol(u) for u in extra_u]
    if (bdir / "build.ninja").exists():
        text = subprocess.check_output(["ninja", "-C", str(bdir), "-t", "commands", f"{target}.elf"], text=True)
    else:
        text = (bdir / f"CMakeFiles/{target}.elf.dir/link.txt").read_text()
    argv = linkcmd.link_argv(text, target)
    argv, _ = linkcmd.replace_archive(argv, "libnet80211.a", [ldir / "libnet80211.a"])
    argv, _ = linkcmd.replace_archive(argv, "libcore.a", [ldir / "libcore.a"])
    argv, _ = linkcmd.replace_archive(argv, "libpp.a", [ldir / "libpp.a", "esp-idf/main/libmain.a"])
    argv = linkcmd.replace_script(argv, "esp32s3.rom.ld", norom)
    argv = linkcmd.replace_script(argv, "sections.ld", "sections_ours.ld")
    u_flags = [f for u in ["wifi_assert", *extra_u] for f in ("-u", u)]
    return linkcmd.retarget(argv, target, out, u_flags)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-dir", required=True)
    ap.add_argument("--target", required=True, type=linkcmd.arg_type(linkcmd.stem), help="ELF stem, e.g. s3_mesh11s")
    ap.add_argument("--libs-dir", required=True, help="Directory with libnet80211.a, libpp.a, libcore.a")
    ap.add_argument("--out", required=True, type=linkcmd.arg_type(linkcmd.stem), help="Output stem, e.g. s3_mesh11s_ours")
    ap.add_argument("--flash-size", default="4MB")
    ap.add_argument("--extra-u", action="append", default=[], type=linkcmd.arg_type(linkcmd.symbol), help="Extra -u symbols")
    args = ap.parse_args()

    bdir = pathlib.Path(args.build_dir).resolve()
    ldir = pathlib.Path(args.libs_dir).resolve()
    norom = PORT / "esp32s3.rom.noromwifi.ld"
    idf_path = os.environ.get("IDF_PATH", os.path.expanduser("~/esp/esp-idf"))
    all_retail_iram = build_sections_ours(bdir, idf_path)

    argv = relink_argv(bdir, ldir, norom, args.target, args.out, args.extra_u)
    subprocess.check_call(argv, cwd=str(bdir))
    subprocess.check_call([
        "esptool", "--chip", "esp32s3", "elf2image",
        "--flash-mode", "dio", "--flash-freq", "80m", "--flash-size", args.flash_size,
        "-o", str(bdir / f"{args.out}.bin"), str(bdir / f"{args.out}.elf"),
    ])

    map_text = (bdir / f"{args.out}.map").read_text(errors="replace")
    retail = re.findall(r"esp_wifi/lib/esp32s3/lib(?:net80211|pp|core)\.a\S*", map_text)
    if retail:
        print("FAIL: retail Wi-Fi MAC references found:", retail[:10], file=sys.stderr)
        sys.exit(1)

    nm_out = subprocess.check_output(["xtensa-esp32s3-elf-nm", str(bdir / f"{args.out}.elf")], text=True)
    in_iram = sum(1 for l in nm_out.splitlines() if len(l.split()) >= 3 and l.split()[2] in all_retail_iram and 0x40370000 <= int(l.split()[0], 16) < 0x40400000)
    print(f"CLEAN: {args.out}.bin built with 0 retail libnet80211/libpp/libcore ({in_iram} retail-IRAM Wi-Fi funcs in IRAM)")

if __name__ == "__main__":
    main()
