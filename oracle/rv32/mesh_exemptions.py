#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shrink the libmesh entries of verify.py's assert_hangs table to what fixtures still miss.

Reads verify.py receipts (one per libmesh body, e.g. from
`verify.py NAME SOURCE --receipt local/mesh-receipts/NAME.json`). For each
accepted receipt, the branch sites whose two outcomes were not both reached are
the only ones that may stay exempt; every other libmesh exemption is removed.
Each remaining site is classified from the retail disassembly:

  (a) the missing outcome is an assert/hang exit: within a few straight-line
      instructions it reaches a jump to itself or a call to abort/__assert_func;
  (c) the branch tests the OS adapter's _log_write slot (+0x14c) for NULL; ESP-IDF's
      wifi_os_adapter always fills it, so the NULL outcome is outside the domain;
  (n) the branch never executed under any case (the block holding it is unreached);
  (u) executed one way only; the missing outcome was not reached by the case
      search (mesh_cases.py), so it is still an open fixture gap.

The line comment records the counts so the table says what each exemption is.

  python3 oracle/rv32/mesh_exemptions.py local/mesh-receipts [--apply]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from catalog import TARGETS, MEMBER_ARCHIVE  # noqa: E402

LIB = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3/libmesh.a"
ABORTS = {"abort", "__assert_func", "__assert", "esp_system_abort", "_esp_error_check_failed"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
CALL = re.compile(r"R_RISCV_CALL(?:_PLT)?\s+(\S+)")
LINE = re.compile(r'^        "([^"]+)": \{([^}]*)\},(.*)$')


def disassemble(member, name):
    data = subprocess.check_output(["ar", "p", LIB, member])
    path = Path("/tmp") / f"mesh_exempt_{member}"
    path.write_bytes(data)
    out = subprocess.check_output(["riscv32-esp-elf-objdump", "-d", "-r", f"--disassemble={name}", path], text=True)
    insns, start = [], False
    for line in out.splitlines():
        if line.endswith(f"<{name}>:"):
            start = True
            continue
        if not start:
            continue
        if re.match(r"^[0-9a-f]+ <(?!\.L)", line):
            break
        m = INSN.match(line)
        if m:
            insns.append(dict(addr=int(m.group(1), 16), size=len(m.group(2)) // 2, mn=m.group(3), ops=m.group(4), call=None))
        else:
            c = CALL.search(line)
            if c and insns:
                insns[-1]["call"] = c.group(1)
    return insns


def target_of(ins):
    m = re.search(r"([0-9a-f]+) <", ins["ops"])
    return int(m.group(1), 16) if m else None


def classify(insns, offset, seen):
    by_addr = {i["addr"]: k for k, i in enumerate(insns)}
    k = by_addr.get(offset)
    if k is None:
        return "u"
    if not seen:
        return "n"
    ins = insns[k]
    reg = ins["ops"].split(",")[0].strip()
    for prev in insns[max(0, k - 3):k]:
        if prev["mn"] in ("lw", "c.lw") and prev["ops"].startswith(reg + ",") and "332(" in prev["ops"]:
            return "c"
    taken, fall = target_of(ins), offset + ins["size"]
    missing = [t for t in (taken, fall) if t is not None and t not in seen]
    for start in missing:
        j = by_addr.get(start)
        call = None
        for step in range(16):
            if j is None or j >= len(insns):
                break
            cur = insns[j]
            if cur["call"] in ABORTS or call in ABORTS:
                return "a"
            if cur["mn"] in ("j", "c.j") and target_of(cur) == cur["addr"]:
                return "a"
            if cur["mn"].startswith("b") or cur["mn"] in ("j", "c.j", "ret", "jr", "c.jr") or cur["mn"] == "jalr" and "zero" in cur["ops"]:
                break
            if cur["call"]:
                call = cur["call"]
            j += 1
    return "u"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("receipts", type=Path)
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    verify = HERE / "verify.py"
    lines = verify.read_text().split("\n")
    mesh = {n for n, t in TARGETS.items() if MEMBER_ARCHIVE.get(t[0]) == "libmesh.a"}
    out, totals, skipped = [], dict(removed=0, kept=0, a=0, c=0, n=0, u=0, entries_dropped=0), []
    for line in lines:
        m = LINE.match(line)
        if not m or m.group(1) not in mesh:
            out.append(line)
            continue
        name = m.group(1)
        old = {int(x, 16) for x in m.group(2).replace(" ", "").split(",") if x}
        receipt = a.receipts / f"{name}.json"
        data = json.loads(receipt.read_text()) if receipt.is_file() else {}
        edges = data.get("conditional_branch_edges")
        if data.get("outcome") != "accepted" or not isinstance(edges, dict):
            skipped.append(name)
            out.append(line)
            continue
        # Sites only beyond-domain cases completed need no exemption (see case_exemptions.py).
        beyond = {int(k, 16) for k in data.get("beyond_domain_sites", {})}
        missing = {int(k, 16): {int(v, 16) for v in vs} for k, vs in edges.items()
                   if len(vs) != 2 and int(k, 16) not in beyond}
        assert set(missing) <= old, (name, sorted(set(missing) - old))
        totals["removed"] += len(old) - len(missing)
        totals["kept"] += len(missing)
        if not missing:
            totals["entries_dropped"] += 1
            continue
        insns = disassemble(TARGETS[name][0], name)
        kinds = {off: classify(insns, off, seen) for off, seen in missing.items()}
        counts = {k: sum(v == k for v in kinds.values()) for k in "acnu"}
        for k, c in counts.items():
            totals[k] += c
        sites = ", ".join(hex(x) for x in sorted(missing))
        notes = []
        if counts["a"]:
            notes.append(f"(a) assert/hang exit {', '.join(hex(o) for o in sorted(kinds) if kinds[o] == 'a')}")
        if counts["c"]:
            notes.append(f"(c) {counts['c']} NULL _log_write slot (ESP-IDF always sets it)")
        if counts["n"]:
            notes.append(f"{counts['n']} never executed")
        if counts["u"]:
            notes.append(f"{counts['u']} one-way, not reached by mesh_cases.py search")
        out.append(f'        "{name}": {{{sites}}},  # libmesh: ' + "; ".join(notes))
    print(json.dumps(totals), "skipped (no accepted receipt):", len(skipped), skipped[:40])
    if a.apply:
        verify.write_text("\n".join(out))


if __name__ == "__main__":
    main()
