#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Board reach of naked ROM-bound bodies from JTAG hardware-breakpoint hits (coordinator ruling
2026-12-18: the standard method for naked shims, which C3_COVERAGE cannot instrument).

    jtag_reach.py --run NAME=ELF:GDBLOG [--run ...] [--bt] --output reached.json

GDBLOG is the gdb transcript of one board run of a C3_ROM_OVERRIDE image (ELF) with hardware
breakpoints at each naked trampoline and at the C body it tail-jumps to. tools/rom-override/
jtag_breakpoints.py writes the gdb script; each breakpoint prints, on its first hit,

    C3HIT sym=<symbol> pc=0x<pc> ra=0x<ra>

then deletes itself and continues. The script prints "C3JTAG target sym=<symbol> impl=<body>" for each
breakpointed pair and "C3JTAG armed" once every breakpoint is set; the targets come from those lines,
so a pair that never hits is reported unreached, not dropped.

A body counts as reached in a run only when, in that run:
- the log has "C3JTAG armed";
- the trampoline SYMBOL hit with pc equal to SYMBOL's address in ELF;
- and its C body (the IMPL its target line names) hit with pc equal to IMPL's address.
The caller is the function containing ra - 2 (romov_reach.py's method; a tail jump keeps ra, so the
body reports the trampoline's caller too). The output has romov_reach.py's shape:
{symbol: {caller_NAME: caller}} under "reached", plus "unreached" and per-run details.
Targets are the armed pairs whose symbol is in bodies.json (Wi-Fi) or, with --bt, bodies-bt.json.

With --plain the targets are instead the armed pairs SYMBOL=SYMBOL: an ordinary linked C body that
C3_COVERAGE cannot instrument (left out of the coverage sources because instrumenting it hangs
startup). Its one breakpoint is at its own entry, so the single hit counts as both, and the caller
is the function containing ra - 2.
"""
import argparse
import bisect
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from coverage_report import symbols  # noqa: E402

HIT = re.compile(rb"C3HIT sym=(\S+) pc=0x([0-9a-fA-F]+) ra=0x([0-9a-fA-F]+)")
ARMED = re.compile(rb"C3JTAG armed")
TARGET = re.compile(rb"C3JTAG target sym=(\S+) impl=(\S+)")
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")


def table_lookup(table):
    starts = [start for start, _, _ in table]
    by_name = {}
    for start, _, name in table:
        by_name.setdefault(name, start)

    def name_at(address):
        i = bisect.bisect_right(starts, address) - 1
        if i >= 0 and address < table[i][0] + max(table[i][1], 2):
            return SUFFIX.sub("", table[i][2])
        return f"0x{address:08x}"
    return by_name, name_at


def hits(log):
    """first hit per symbol: {symbol: (pc, ra)}, whether the run was armed, and the armed pairs"""
    out, armed, pairs = {}, False, {}
    for line in Path(log).read_bytes().splitlines():
        if ARMED.search(line):
            armed = True
        if (m := TARGET.search(line)):
            pairs[m.group(1).decode()] = m.group(2).decode()
        if (m := HIT.search(line)):
            out.setdefault(m.group(1).decode(), (int(m.group(2), 16), int(m.group(3), 16)))
    return out, armed, pairs


def reached_in_run(table, log, pairs):
    by_name, name_at = table_lookup(table)
    seen, armed, _ = hits(log)
    found, notes = {}, {}
    if not armed:
        return found, {"armed": False}
    for symbol, impl in pairs.items():
        t, b = seen.get(symbol), seen.get(impl)
        if t is None or b is None:
            notes[symbol] = "no hit" if t is None and b is None else f"missing {'trampoline' if t is None else 'body'} hit"
            continue
        if t[0] != by_name.get(symbol) or b[0] != by_name.get(impl):
            notes[symbol] = "hit pc does not match the ELF symbol address"
            continue
        found[symbol] = name_at(t[1] - 2)
    return found, {"armed": True, "not_counted": notes}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", action="append", required=True, help="NAME=ELF:GDBLOG")
    p.add_argument("--bt", action="store_true")
    p.add_argument("--plain", action="store_true", help="targets are armed SYMBOL=SYMBOL pairs (plain linked bodies)")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    listing = "plain" if a.plain else "bodies-bt.json" if a.bt else "bodies.json"
    bodies = None if a.plain else sorted(b["symbol"] for b in json.loads((HERE / listing).read_text())["bodies"])
    reached, runs, targets = {}, {}, set()
    for spec in a.run:
        name, paths = spec.split("=", 1)
        elf, log = paths.split(":", 1)
        _, _, armed_pairs = hits(log)
        pairs = ({s: i for s, i in armed_pairs.items() if s == i} if a.plain
                 else {s: i for s, i in armed_pairs.items() if s in bodies})
        targets |= set(pairs)
        found, detail = reached_in_run(symbols(elf), log, pairs)
        runs[name] = dict(elf=elf, log=log, reached=len(found), **detail)
        for s, caller in found.items():
            reached.setdefault(s, {})[f"caller_{name}"] = caller
    report = dict(listing=listing, method="jtag-hardware-breakpoints", bodies=len(targets),
                  reached_count=len(reached), runs=runs, reached=dict(sorted(reached.items())),
                  unreached=sorted(t for t in targets if t not in reached))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(reached)} of {len(targets)} breakpointed bodies reached over {len(runs)} runs -> {a.output}")


if __name__ == "__main__":
    main()
