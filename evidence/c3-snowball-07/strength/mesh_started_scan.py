#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Lemma evidence: g_mesh_is_started is never written in ESP-IDF v6.1.1 for the ESP32-C3.

SUPERSEDED for mask ROM (2026-12-18, infeasible-review-09): the ROM check below follows straight-line
code from objdump-annotated slot loads only, so it undercounts loads and misses control-flow paths. The
ROM evidence of record is infeasible-review-09/reviewer/romflow.py. The archive, definition and ESP-IDF
checks here remain as written.

Four checks, each with a known-positive control, written to a JSON report:

1. Archives: every relocation naming the symbol (or its ROM pointer) in every pinned ESP32-C3 archive,
   classified by the instruction it relocates: load, store, address formation (addi/mv), or upper
   half (lui). Control: g_mesh_is_root, which libmesh stores (mesh_set_type and others).
2. Mask ROM, rev0/rev3/rev101: every load of the ROM pointer g_mesh_is_started_ptr (0x3fcdf8d8). The
   register it is loaded into is followed until it is redefined or the window (24 instructions)
   ends, and each use is classified as a load through it, a store through it, a copy (mv), or an
   escape (passed in a0-a7 at a call or jump). Controls: g_pm_ptr (0x3fcdf8f8) and s_fragment_ptr
   (0x3fcdf93c), which ROM pm and fragment code store through.
3. ESP-IDF: every file under components/ and examples/ that names the symbol (sources, headers,
   linker scripts and fragments).
4. Initial value: the defining object's section bytes.

    . $IDF_PATH/export.sh; python3 -B mesh_started_scan.py --json OUT
"""
import argparse
import glob
import json
import os
import re
import subprocess
import tempfile

IDF = os.environ.get("IDF_PATH") or os.path.expanduser("~/esp/esp-idf")
ROM_ELFS = sorted(glob.glob(os.path.expanduser("~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev*_rom.elf")))
LOADS = {"lb", "lbu", "lh", "lhu", "lw"}
STORES = {"sb", "sh", "sw"}
CALLS = {"jal", "jalr", "j", "jr", "tail", "call"}


def archives():
    return sorted(set(glob.glob(f"{IDF}/components/**/esp32c3*/**/*.a", recursive=True)
                      + glob.glob(f"{IDF}/components/**/lib/esp32c3/*.a", recursive=True)))


def run(*argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, check=True, **kw).stdout


def scan_archives(symbols):
    out = {s: [] for s in symbols}
    defs = {}
    for arc in archives():
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["ar", "x", arc], cwd=tmp, check=True)
            for obj in sorted(os.listdir(tmp)):
                path = os.path.join(tmp, obj)
                syms = run("riscv32-esp-elf-readelf", "-sW", path)
                for line in syms.splitlines():
                    f = line.split()
                    if len(f) >= 8 and f[7] in symbols and f[6] != "UND":
                        sec = int(f[6])
                        names = run("riscv32-esp-elf-readelf", "-SW", path)
                        m = re.search(rf"\[\s*{sec}\]\s+(\S+)", names)
                        data = None
                        if m:
                            raw = os.path.join(tmp, "sec.bin")
                            subprocess.run(["riscv32-esp-elf-objcopy", "-O", "binary", f"--only-section={m.group(1)}",
                                            path, raw], check=True)
                            data = open(raw, "rb").read()[int(f[1], 16):int(f[1], 16) + int(f[2])].hex()
                        defs[f[7]] = {"archive": os.path.basename(arc), "object": obj, "section": m and m.group(1),
                                      "size": int(f[2]), "initial_bytes": data}
                rel = run("riscv32-esp-elf-readelf", "-rW", path)
                if not any(s in rel for s in symbols):
                    continue
                dis = run("riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", path).splitlines()
                fn = sec = None
                insn = None
                for line in dis:
                    if line.startswith("Disassembly of section"):
                        sec = line.split()[-1].rstrip(":")
                    m = re.match(r"^[0-9a-f]+ <(.+)>:", line)
                    if m and not m.group(1).startswith(".L"):
                        fn = m.group(1)
                    m = re.match(r"\s+([0-9a-f]+):\t(\S+)\t?(.*)", line)
                    if m:
                        insn = (m.group(2), m.group(3).split("#")[0].strip())
                        continue
                    m = re.match(r"\s+([0-9a-f]+): (R_RISCV_\S+)\t(\S+)", line)
                    if m and m.group(3) in symbols and insn:
                        op = insn[0]
                        kind = ("store" if op in STORES else "load" if op in LOADS else
                                "upper" if op in ("lui", "auipc") else "address" if op in ("addi", "mv") else op)
                        out[m.group(3)].append({"archive": os.path.basename(arc), "object": obj, "function": fn,
                                                "section": sec, "offset": m.group(1), "reloc": m.group(2),
                                                "insn": f"{insn[0]} {insn[1]}", "kind": kind})
    return out, defs


def scan_rom(elf, pointers):
    dis = run("riscv32-esp-elf-objdump", "-d", "--no-show-raw-insn", elf).splitlines()
    res = {p: {"loads_of_pointer": 0, "uses": {}, "stores_through": [], "escapes": []} for p in pointers}
    fn = None
    parsed = []
    for line in dis:
        m = re.match(r"^([0-9a-f]+) <(.+)>:", line)
        if m:
            fn = m.group(2)
            parsed.append(("label", fn))
            continue
        m = re.match(r"\s*([0-9a-f]+):\t(\S+)\t?(.*)", line)
        if m:
            parsed.append(("insn", fn, m.group(1), m.group(2), m.group(3)))
    for i, item in enumerate(parsed):
        if item[0] != "insn" or item[3] != "lw":
            continue
        _, fn, addr, op, args = item
        for name, value in pointers.items():
            if f"# {value:x} <{name}>" not in args:
                continue
            reg = args.split(",")[0]
            r = res[name]
            r["loads_of_pointer"] += 1
            regs = {reg}
            for k in range(i + 1, min(i + 25, len(parsed))):
                it = parsed[k]
                if it[0] != "insn":
                    break
                _, _, a2, op2, args2 = it
                ops = [x.strip() for x in args2.split("#")[0].split(",")]
                base = re.search(r"\((\w+)\)", args2)
                if base and base.group(1) in regs:
                    kind = "store" if op2 in STORES else "load" if op2 in LOADS else op2
                    r["uses"][kind] = r["uses"].get(kind, 0) + 1
                    if kind == "store":
                        r["stores_through"].append(f"{fn} {a2}: {op2} {args2.split('#')[0].strip()}")
                if op2 == "mv" and len(ops) == 2 and ops[1] in regs:
                    regs.add(ops[0])
                    r["uses"]["copy"] = r["uses"].get("copy", 0) + 1
                if op2 in CALLS and any(x in regs for x in ("a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7")):
                    r["escapes"].append(f"{fn} {a2}: {op2} with {sorted(regs)} live")
                if ops and ops[0] in regs and not (base and op2 in STORES) and op2 != "mv":
                    regs.discard(ops[0])
                if not regs:
                    break
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    target, control = "g_mesh_is_started", "g_mesh_is_root"
    rels, defs = scan_archives({target, f"{target}_ptr", control})
    summary = {s: {} for s in rels}
    for s, rows in rels.items():
        for row in rows:
            summary[s][row["kind"]] = summary[s].get(row["kind"], 0) + 1
    pointers = {f"{target}_ptr": 0x3fcdf8d8, "g_pm_ptr": 0x3fcdf8f8, "s_fragment_ptr": 0x3fcdf93c}
    rom = {os.path.basename(e): scan_rom(e, pointers) for e in ROM_ELFS}
    idf_hits = subprocess.run(
        ["grep", "-rlI", "-e", target, "--include=*.c", "--include=*.h", "--include=*.ld", "--include=*.lf",
         "--include=*.S", "--include=*.cmake", "--include=*.txt", f"{IDF}/components", f"{IDF}/examples"],
        capture_output=True, text=True).stdout.split()
    report = {"archives_scanned": len(archives()), "relocations": rels, "relocation_kinds": summary,
              "definitions": defs, "rom": rom, "rom_elfs": [os.path.basename(e) for e in ROM_ELFS],
              "idf_files_naming_symbol": [os.path.relpath(p, IDF) for p in idf_hits]}
    open(a.json, "w").write(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print("relocation kinds:", json.dumps(summary, sort_keys=True))
    print("definition:", json.dumps(defs.get(target)))
    for e, r in rom.items():
        print(e, {p: (v["loads_of_pointer"], v["uses"], len(v["stores_through"]), len(v["escapes"])) for p, v in r.items()})
    print("ESP-IDF files naming it:", len(idf_hits))


if __name__ == "__main__":
    main()
