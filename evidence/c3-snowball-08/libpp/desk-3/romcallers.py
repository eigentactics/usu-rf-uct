# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Who can enter a mask-ROM function? (libpp desk 3, 2026-12-21)

usage: romcallers.py OUT_JSON NAME [NAME ...]
       (ROM ELFs under ~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev{0,3,101}_rom.elf;
        riscv32-esp-elf-objdump and -nm on PATH)

For each NAME and each ROM revision it resolves the ROM body's address and, when present, the
`__call_NAME` jump stub's address (the address esp32c3.rom*.ld binds). It then reports:
- direct: every `jal`/`j` in the ROM text whose target is the body or the stub, with the enclosing
  function (the stub's own jump to the body is listed under `stub_jump`, not here);
- data_words: every 32-bit little-endian word equal to either address in any PROGBITS section of
  the ROM ELF (a function-pointer table entry, at any alignment).
A ROM body with no direct caller other than its stub, no data word, and a rom.ld entry that is
commented out in every linker script the chip's configuration can select is never entered on that
revision. The control `ppTask` (bound active in esp32c3.rom.ld) is expected to show no ROM caller
either: it is entered only through the flash image's task creation, which this tool does not see.
"""
import glob, json, os, re, struct, subprocess, sys
from pathlib import Path

REVS = ("rev0", "rev3", "rev101")


def rom_elf(rev):
    return sorted(glob.glob(os.path.expanduser(f"~/.espressif/tools/esp-rom-elfs/*/esp32c3_{rev}_rom.elf")))[-1]


def symtab(elf):
    out = subprocess.run(["riscv32-esp-elf-nm", elf], capture_output=True, text=True, check=True).stdout
    syms = {}
    for l in out.splitlines():
        f = l.split()
        if len(f) == 3:
            syms.setdefault(f[2], int(f[0], 16))
    return syms


def progbits(elf):
    data = Path(elf).read_bytes()
    shoff = struct.unpack_from("<I", data, 0x20)[0]
    shentsize, shnum = struct.unpack_from("<HH", data, 0x2E)
    out = []
    for i in range(shnum):
        sh = struct.unpack_from("<IIIIIIIIII", data, shoff + i * shentsize)
        if sh[1] == 1 and sh[5]:  # SHT_PROGBITS
            out.append((sh[3], data[sh[4]:sh[4] + sh[5]]))
    return out


def main():
    out, names = sys.argv[1], sys.argv[2:]
    report = {"schema": "libpp-desk3-romcallers/1", "rom_elfs": {}, "names": {}}
    for rev in REVS:
        elf = rom_elf(rev)
        report["rom_elfs"][rev] = os.path.basename(os.path.dirname(elf)) + "/" + os.path.basename(elf)
        syms = symtab(elf)
        dis = subprocess.run(["riscv32-esp-elf-objdump", "-d", elf], capture_output=True, text=True,
                             check=True).stdout
        secs = progbits(elf)
        for n in names:
            body, stub = syms.get(n), syms.get("__call_" + n)
            entry = {"body": hex(body) if body is not None else None,
                     "stub": hex(stub) if stub is not None else None,
                     "direct": [], "stub_jump": [], "data_words": []}
            targets = {a for a in (body, stub) if a is not None}
            fn = "?"
            for l in dis.splitlines():
                m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", l)
                if m:
                    fn = m.group(2)
                    continue
                m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(jal|j)\s+(?:\w+,)?([0-9a-f]+)\b", l)
                if m and int(m.group(3), 16) in targets:
                    row = {"at": m.group(1), "in": fn, "op": m.group(2)}
                    (entry["stub_jump"] if fn == "__call_" + n else entry["direct"]).append(row)
            for t in targets:
                w = struct.pack("<I", t)
                for addr, blob in secs:
                    i = blob.find(w)
                    while i != -1:
                        entry["data_words"].append({"word": hex(t), "at": hex(addr + i)})
                        i = blob.find(w, i + 1)
            report["names"].setdefault(n, {})[rev] = entry
    Path(out).write_text(json.dumps(report, indent=1) + "\n")
    for n, per in report["names"].items():
        print(n, {r: (len(e["direct"]), len(e["data_words"])) for r, e in per.items()})


if __name__ == "__main__":
    main()
