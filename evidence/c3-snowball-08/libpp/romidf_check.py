# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM and ESP-IDF source check for function names (companion to refscan.py).

usage: romidf_check.py OUT_JSON NAME [NAME ...]   (needs IDF_PATH; ROM ELFs under
       ~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev{0,3,101}_rom.elf; riscv32-esp-elf-nm on PATH)

For each NAME it reports:
- rom_ld: an esp32c3 ROM linker-script line naming it, active or commented out;
- rom_elf: the ROM revisions whose symbol table has it;
- idf: ESP-IDF files that mention it as a whole word (.c .h .S .ld .lf). Other chips' ROM linker
  scripts (components/esp_rom/<chip>/ for chip != esp32c3) are listed apart, as not relevant.
A name with no rom_ld, rom_elf or relevant idf entry is neither ROM-provided nor declared or used
anywhere in ESP-IDF for the C3."""
import glob, json, os, re, subprocess, sys
from pathlib import Path


def main():
    out, names = sys.argv[1], sys.argv[2:]
    idf = Path(os.environ["IDF_PATH"]) / "components"
    ld_text = {p: p.read_text() for p in sorted((idf / "esp_rom/esp32c3/ld").glob("*.ld"))}
    roms = {}
    for r in ("rev0", "rev3", "rev101"):
        elf = sorted(glob.glob(os.path.expanduser(f"~/.espressif/tools/esp-rom-elfs/*/esp32c3_{r}_rom.elf")))[-1]
        syms = subprocess.run(["riscv32-esp-elf-nm", elf], capture_output=True, text=True).stdout
        roms[r] = {l.split()[-1] for l in syms.splitlines() if l.split()}
    pat = "|".join(map(re.escape, names))
    grep = subprocess.run(["grep", "-r", "-o", "-w", "-E", pat, "--include=*.c", "--include=*.h", "--include=*.S",
                           "--include=*.ld", "--include=*.lf", "."], cwd=idf, capture_output=True, text=True).stdout
    mentions = {}
    for line in grep.splitlines():
        f, n = line.rsplit(":", 1)
        mentions.setdefault(n, set()).add(f[2:])
    report = {}
    for n in names:
        rom_ld = []
        for p, t in ld_text.items():
            for m in re.finditer(rf"^.*\b{re.escape(n)}\s*=.*$", t, re.M):
                rom_ld.append({"file": p.name, "line": m.group(0).strip(),
                               "active": not re.match(r"\s*(/\*|//)", m.group(0))})
        fs = sorted(mentions.get(n, ()))
        other = [f for f in fs if f.startswith("esp_rom/") and not f.startswith("esp_rom/esp32c3/")]
        report[n] = {"rom_ld": rom_ld, "rom_elf": [r for r in roms if n in roms[r]],
                     "idf": [f for f in fs if f not in other], "idf_other_chips_rom_ld": other}
    Path(out).write_text(json.dumps(report, indent=1) + "\n")
    clean = [n for n, v in report.items() if not (v["rom_ld"] or v["rom_elf"] or v["idf"])]
    print(f"{len(clean)} of {len(names)} names: no C3 ROM entry and no relevant ESP-IDF mention")


if __name__ == "__main__":
    main()
