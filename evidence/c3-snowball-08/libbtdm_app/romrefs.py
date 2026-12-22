# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Does any mask-ROM code or data reach a ROM-bound BT body? (rev0, rev3, rev101)

usage: romrefs.py OUT_JSON NAME [NAME ...]   (riscv32-esp-elf-objdump on PATH; ROM ELFs under
       ~/.espressif/tools/esp-rom-elfs; IDF_PATH for esp32c3.rom.bt_funcs.ld)

For each NAME, the targets are its ROM body (the ROM ELF symbol) and the jump-table entry
esp32c3.rom.bt_funcs.ld binds the name to. In each ROM revision it lists:
  calls   jal/j/branch instructions whose target is either address, other than the entry's own jump
          to the body;
  pairs   lui/auipc + addi/jalr/lw pairs (12 instructions apart at most) that materialise either address;
  words   aligned 32-bit words equal to either address in any ROM section (function-pointer tables).
Control: the same pair scan over every ROM text symbol finds the addresses ROM does materialise
(the count is reported as "control_pairs_any_symbol")."""
import json, os, re, subprocess, sys
from pathlib import Path


def main():
    out_path, names = sys.argv[1], sys.argv[2:]
    elfdir = sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/"))[-1]
    ld = (Path(os.environ["IDF_PATH"]) / "components/esp_rom/esp32c3/ld/esp32c3.rom.bt_funcs.ld").read_text()
    report = {"rom_elfs": elfdir.name, "bodies": {n: {} for n in names}, "control_pairs_any_symbol": {}}
    for rev in ("rev0", "rev3", "rev101"):
        elf = str(elfdir / f"esp32c3_{rev}_rom.elf")
        syms = {}
        for line in subprocess.run(["riscv32-esp-elf-nm", elf], capture_output=True, text=True).stdout.splitlines():
            f = line.split()
            if len(f) == 3:
                syms.setdefault(f[2], (int(f[0], 16), f[1]))
        text_at = {a: n for n, (a, t) in syms.items() if t in "Tt"}
        ins = []
        dis = subprocess.run(["riscv32-esp-elf-objdump", "-d", elf], capture_output=True, text=True).stdout
        for line in dis.splitlines():
            m = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)", line)
            if m:
                ins.append((int(m.group(1), 16), m.group(2), m.group(3)))
        words = []
        dump = subprocess.run(["riscv32-esp-elf-objdump", "-s", elf], capture_output=True, text=True).stdout
        for line in dump.splitlines():
            m = re.match(r"\s([0-9a-f]{8}) ((?:[0-9a-f]{8} ?){1,4})", line)
            if m:
                base = int(m.group(1), 16)
                for i, w in enumerate(m.group(2).split()):
                    words.append((base + 4 * i, int.from_bytes(bytes.fromhex(w), "little")))
        pairs = []                                   # (instruction address, materialised value)
        for i, (a, op, args) in enumerate(ins):
            if op not in ("lui", "c.lui", "auipc"):
                continue
            m = re.match(r"(\w+),\s*(0x[0-9a-f]+|\d+)", args)
            if not m:
                continue
            reg, hi = m.group(1), int(m.group(2), 0)
            base = (hi << 12) if op != "auipc" else a + (hi << 12)
            for _, op2, args2 in ins[i + 1:i + 13]:
                m2 = re.match(rf"(\w+),\s*{reg},\s*(-?\d+)", args2) or re.match(rf"(\w+),\s*(-?\d+)\({reg}\)", args2)
                if op2 in ("addi", "c.addi", "jalr", "lw") and m2:
                    pairs.append((a, (base + int(m2.group(2))) & 0xffffffff))
        report["control_pairs_any_symbol"][rev] = len({v for _, v in pairs if v in text_at})
        for n in names:
            entry = re.search(rf"\b{n}\s*=\s*(0x[0-9a-f]+)", ld)
            body = syms.get(n, (None,))[0]
            targets = {t for t in (body, int(entry.group(1), 16) if entry else None) if t}
            calls = []
            for a, op, args in ins:
                m = re.search(r"\b([0-9a-f]{8})\b", args)
                if op in ("jal", "j", "c.j", "c.jal") or op.startswith(("b", "c.b")):
                    if m and int(m.group(1), 16) in targets and not (entry and a == int(entry.group(1), 16)):
                        calls.append(hex(a))
            report["bodies"][n][rev] = {
                "body": hex(body) if body else None, "entry": entry.group(1) if entry else None,
                "calls": calls, "pairs": [hex(a) for a, v in pairs if v in targets],
                "words": [hex(o) for o, w in words if w in targets]}
    Path(out_path).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    for n, revs in report["bodies"].items():
        print(n, {r: sum(len(v[k]) for k in ("calls", "pairs", "words")) for r, v in revs.items()})
    print("control:", report["control_pairs_any_symbol"])


if __name__ == "__main__":
    main()
