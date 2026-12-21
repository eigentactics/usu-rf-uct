# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Desk-2 re-check of libpp.a hal_pwr.o: can any C3 image call one of its bodies?

usage: desk2_hal_pwr_check.py OUT_JSON   (needs IDF_PATH for ESP-IDF v6.1.1; riscv32-esp-elf-* on
       PATH; ROM ELFs under ~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev{0,3,101}_rom.elf)

Independent of refscan.py. It records:
- member: the pinned libpp.a sha256, hal_pwr.o's defined, undefined and relocation counts. With no
  relocation in the member, no body calls another and none takes an address, and since every body
  is a global in its own .text.<name> section, a reference from any other object must name the
  global symbol (section symbols and .LANCHORn labels are local to their object);
- archives: nm over every .a in the ESP-IDF tree whose path names no suffixed chip other than esp32c3
  (a superset of what a C3 build can link: it also takes the plain esp32 and esp32_host libraries), for any object other than hal_pwr.o naming one of the
  55 globals, undefined or defined. Other chips' archives are scanned too and counted apart;
- control: the same filter on the esp32c6 libpp.a, whose pm.o calls these names (must be > 0);
- rom: esp32c3 ROM linker-script lines and rev0/rev3/rev101 ROM symbols naming them (control
  ppTxPkt must be found in every ROM ELF);
- idf: ESP-IDF source files (.c .h .S .ld .lf) naming them, split into the C3-relevant ones and
  other chips' esp_rom linker scripts."""
import glob, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

PIN = "cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333"
OTHER_CHIP = re.compile(r"esp32(?!c3(?![0-9a-z]))[a-z][0-9a-z]*")


def run(*a, cwd=None):
    return subprocess.run(a, capture_output=True, text=True, cwd=cwd).stdout


def nm_names(path, names):
    hits = []
    for line in run("riscv32-esp-elf-nm", "-A", path).splitlines():
        f = line.split()
        if f and f[-1] in names:
            hits.append(line.replace(str(Path(os.environ["IDF_PATH"])), "$IDF_PATH"))
    return hits


def main():
    out = sys.argv[1]
    idf = Path(os.environ["IDF_PATH"])
    lib = idf / "components/esp_wifi/lib/esp32c3/libpp.a"
    sha = hashlib.sha256(lib.read_bytes()).hexdigest()
    assert sha == PIN, f"libpp.a is not the pinned archive: {sha}"
    with tempfile.TemporaryDirectory() as td:
        run("riscv32-esp-elf-ar", "x", str(lib), "hal_pwr.o", cwd=td)
        obj = os.path.join(td, "hal_pwr.o")
        syms = [l.split() for l in run("riscv32-esp-elf-nm", obj).splitlines() if l.strip()]
        relocs = [l for l in run("riscv32-esp-elf-readelf", "-r", obj).splitlines() if "R_RISCV" in l]
    names = sorted(s[-1] for s in syms if s[-2] == "T")
    member = {"libpp_sha256": sha, "defined_text": len(names),
              "undefined": sorted(s[-1] for s in syms if s[-2] == "U"),
              "other_symbols": sorted(" ".join(s[-2:]) for s in syms if s[-2] not in ("T", "U")),
              "relocations": len(relocs)}
    nameset = set(names)

    allarch = sorted(idf.rglob("*.a"))
    archives = [p for p in allarch if not OTHER_CHIP.search(str(p.relative_to(idf)))]
    hits, other_chip_hits = [], 0
    for a in allarch:
        h = [x for x in nm_names(a, nameset) if "esp32c3/libpp.a:hal_pwr.o:" not in x]
        if a in archives:
            hits += h
        else:
            other_chip_hits += len(h)
    control = [h for h in nm_names(idf / "components/esp_wifi/lib/esp32c6/libpp.a", nameset) if " U " in h]
    assert control, "positive control failed: the esp32c6 libpp.a filter found no reference"

    ld = {}
    for p in sorted((idf / "components/esp_rom/esp32c3/ld").glob("*.ld")):
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if any(re.search(rf"\b{n}\b", line) for n in names):
                ld.setdefault(p.name, []).append(i)
    rom = {}
    for r in ("rev0", "rev3", "rev101"):
        elf = sorted(glob.glob(os.path.expanduser(f"~/.espressif/tools/esp-rom-elfs/*/esp32c3_{r}_rom.elf")))[-1]
        rsyms = {l.split()[-1] for l in run("riscv32-esp-elf-nm", elf).splitlines() if l.split()}
        assert "ppTxPkt" in rsyms, f"ROM control ppTxPkt missing from {r}"
        rom[r] = sorted(nameset & rsyms)

    pat = "|".join(map(re.escape, names))
    files = sorted(set(run("grep", "-r", "-l", "-w", "-E", pat, "--include=*.c", "--include=*.h",
                           "--include=*.S", "--include=*.ld", "--include=*.lf", ".",
                           cwd=idf / "components").split()))
    other = [f for f in files if re.match(r"\./esp_rom/esp32(?!c3/)[a-z0-9]*/", f)]
    relevant = [f for f in files if f not in other]

    res = {"schema": "desk2-hal_pwr-check/1", "names": names, "member": member,
           "archives_scanned": [str(a.relative_to(idf)) for a in archives],
           "archive_references": hits,
           "archives_other_chips_scanned": len(allarch) - len(archives),
           "other_chip_archive_references": other_chip_hits,
           "control_esp32c6_libpp_undefined_refs": len(control),
           "rom_ld_lines": ld, "rom_elf_symbols": rom,
           "idf_files_c3_relevant": relevant, "idf_files_other_chip_rom_ld": other}
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(f"{len(names)} bodies; {member['relocations']} relocations; {len(hits)} archive references in "
          f"{len(archives)} archives (control c6: {len(control)}); rom ld {len(ld)}; "
          f"rom elf {sum(map(len, rom.values()))}; idf C3-relevant files {len(relevant)}, other-chip ROM ld {len(other)}")


if __name__ == "__main__":
    main()
