#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-function self time from http-station-prof's PC sampler (CONFIG_APP_PROF_SAMPLE).

    python3 -B bench/app-ab/samp_report.py SESSION --elf retail=OUT/retail/c3_diagnostic.elf \
        --elf ours=OUT/ours/c3_diagnostic.elf [--json OUT.json] [--top 40]

Reads every run directory of a run_ab.py session (serial.log, run.json), symbolizes the
`APP samp pc:count` lines with that image's ELF (nm: code symbols, ROM symbols included),
and ranks functions by (ours - retail) mean sampled cycles per run. One sample stands for
period_us * 160 cycles. Throughput per run comes from run.json's blob results.
"""
import argparse
import bisect
import collections
import json
import re
import statistics
import subprocess
from pathlib import Path

CPU_HZ = 160_000_000


def symbols(elf):
    """Sorted (address, name, size) of code symbols, ROM included."""
    out = subprocess.run(["riscv32-esp-elf-nm", "-n", "-S", "--defined-only", str(elf)],
                         capture_output=True, text=True, check=True).stdout
    syms = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 4:
            addr, size, kind, name = parts
        elif len(parts) == 3:
            addr, kind, name = parts
            size = "0"
        else:
            continue
        a = int(addr, 16)
        if not (0x40000000 <= a < 0x40060000 or 0x40380000 <= a < 0x403E0000 or 0x42000000 <= a < 0x43000000):
            continue
        if kind not in "tTwWaA" or name.startswith(("$", ".L")):
            continue
        # prefer a sized symbol; keep the first name at an address
        if a not in syms or (syms[a][1] == 0 and int(size, 16)):
            syms[a] = (name, int(size, 16))
    addrs = sorted(syms)
    return addrs, [syms[a] for a in addrs]


def region(pc):
    if pc < 0x40060000:
        return "rom"
    if pc < 0x42000000:
        return "iram"
    return "flash"


def symbolize(table, pc):
    """Name for a sampled PC. A PC 2 bytes before a sized function's start is credited to that
    function: on the C3, many samples taken at a function entry report mepc = entry - 2
    (13,675 flash samples at entry - 2 against 12,118 at the entry itself in ours, but only
    1,701 at entry - 4; retail alike), and the halfword there is usually the previous
    function's final `ret` or `j`. Flash only (measured there): in IRAM the hot PC after a
    critical section's threshold write is the last halfword of vPortClearInterruptMaskFromISR."""
    addrs, entries = table
    j = bisect.bisect_left(addrs, pc + 2)
    if pc >= 0x42000000 and j < len(addrs) and addrs[j] == pc + 2 and entries[j][1]:
        return entries[j][0]
    i = bisect.bisect_right(addrs, pc) - 1
    if i < 0:
        return f"?{pc:x}"
    name, size = entries[i]
    if size and pc >= addrs[i] + size:
        return f"{name}+gap"
    return name


def parse_run(run_dir):
    text = (run_dir / "serial.log").read_text(errors="replace")
    samples, meta = collections.Counter(), {}
    for line in text.splitlines():
        m = re.search(r"APP samp total=(\d+) dropped=(\d+) period_us=(\d+)", line)
        if m:
            samples.clear()
            meta = {"total": int(m[1]), "dropped": int(m[2]), "period_us": int(m[3])}
            continue
        if "APP samp " in line and "start" not in line and "end" not in line:
            for pc, n in re.findall(r" ([0-9a-f]+):(\d+)", line):
                samples[int(pc, 16)] += int(n)
    run = json.loads((run_dir / "run.json").read_text())
    blob = run.get("load", {}).get("blob", {})
    return samples, meta, run, blob


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", type=Path)
    parser.add_argument("--elf", action="append", required=True, help="IMAGE=path")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--top", type=int, default=40)
    parser.add_argument("--base", default="retail")
    parser.add_argument("--other", default="ours")
    args = parser.parse_args()
    tables = {k: symbols(v) for k, v in (e.split("=", 1) for e in args.elf)}

    per_image = collections.defaultdict(list)   # image -> [ {func: cycles} ]
    regions = collections.defaultdict(dict)
    runs = []
    for run_dir in sorted(p for p in args.session.iterdir() if (p / "serial.log").exists()):
        samples, meta, run, blob = parse_run(run_dir)
        image = run.get("image") or run_dir.name.rsplit("-", 1)[-1]
        if not meta or image not in tables:
            continue
        per = collections.Counter()
        cyc = meta["period_us"] * CPU_HZ // 1_000_000
        for pc, n in samples.items():
            name = symbolize(tables[image], pc)
            per[name] += n * cyc
            regions[image].setdefault(name, region(pc))
        per_image[image].append(per)
        runs.append({"run": run_dir.name, "image": image, **meta,
                     "seconds": round(meta["total"] * meta["period_us"] / 1e6, 2),
                     "blob_kib_s": blob.get("throughput_kib_s", {}).get("median")})
    mean = {}
    for image, lst in per_image.items():
        names = set().union(*lst)
        mean[image] = {n: statistics.fmean(p.get(n, 0) for p in lst) for n in names}
    base, other = mean.get(args.base, {}), mean.get(args.other, {})
    names = set(base) | set(other)
    rows = sorted(({"function": n, args.base: round(base.get(n, 0)), args.other: round(other.get(n, 0)),
                    "delta": round(other.get(n, 0) - base.get(n, 0)),
                    "region_" + args.base: regions[args.base].get(n), "region_" + args.other: regions[args.other].get(n)}
                   for n in names), key=lambda r: -r["delta"])
    totals = {img: round(sum(m.values())) for img, m in mean.items()}
    print("runs:")
    for r in runs:
        print(f"  {r['run']:24} {r['image']:8} samples={r['total']} dropped={r['dropped']} "
              f"window={r['seconds']} s blob={r['blob_kib_s']}")
    print(f"mean sampled cycles per run: {totals}")
    print(f"\n{'function':40} {args.base:>12} {args.other:>12} {'delta':>12}  regions")
    for r in rows[:args.top]:
        print(f"{r['function'][:40]:40} {r[args.base]:12,} {r[args.other]:12,} {r['delta']:12,}  "
              f"{r['region_' + args.base]}/{r['region_' + args.other]}")
    print("...\nmost negative:")
    for r in rows[-10:]:
        print(f"{r['function'][:40]:40} {r[args.base]:12,} {r[args.other]:12,} {r['delta']:12,}")
    if args.json:
        args.json.write_text(json.dumps({"runs": runs, "totals": totals, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
