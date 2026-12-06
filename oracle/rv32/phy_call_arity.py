# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Derive the argument registers libphy.a passes at each call, from the retail disassembly.

  python3 -B oracle/rv32/phy_call_arity.py [--json OUT] [--family wave44] [--archive A]

Disassembles the pinned libphy.a (objdump -dr from the ESP-IDF toolchain on
PATH) and, for every g_phyFuns slot call and every direct call, lists the
a-registers that are live at the call: written since the previous call and
not read again before it (registers used only as temporaries drop out; an
argument carried over from the caller's own entry does not show).  It then
prints:

  - per slot, the live-register sets over all call sites in the archive;
  - for one fixture family, the calls whose live payload or recovered callee
    prototype is wider than what that family's callback module records
    (ARITY / PAYLOAD_ARITY / TARGET_ARITY, default 2).

This is the evidence behind wave43_callbacks.PAYLOAD_ARITY (used by both families).  The scan is
linear (it ignores control flow), so each count was also checked by hand at
the call sites; see the commit that introduced PAYLOAD_ARITY.
"""
import argparse
import collections
import importlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = Path.home() / "esp/esp-idf/components/esp_phy/lib/esp32c3/libphy.a"
AREGS = [f"a{i}" for i in range(8)]
REGS = re.compile(r"\b(zero|ra|sp|gp|tp|t[0-6]|s1[01]|s[0-9]|a[0-7])\b")
NODEST = {"sw", "sh", "sb", "beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez",
          "bltz", "bgtz", "bgt", "ble", "bgtu", "bleu", "j", "jr", "ret", "nop", "fence", "ecall",
          "ebreak", "csrw", "csrs", "csrc"}


# Callbacks with their own handler (soft-float, printf, and the stubs that
# write through an output pointer instead of recording it).
SPECIAL = {"atan", "phy_printf", "sprintf", "phy_get_romfuncs", "wr_rf_freq_mem", "rfpll_set_freq",
           "phyfun_slot_268"}


def scan(text, aliases=("g_phyFuns",)):
    """Yield (function, callee, offset, live a-registers) for each call in objdump -dr text.
    `aliases` are the relocation symbols that name g_phyFuns in this object (in
    phy_init.o, which defines it, the section anchor .LANCHOR0)."""
    fn = None; state = {}; live = {}; last_dest = None; last_op = None
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]+) <([^>]+)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                fn = m.group(2); state = {}; live = {}
            continue
        m = re.match(r"^\s+([0-9a-f]+):\s+R_RISCV_(\w+)\s+(\S+)", line)
        if m:
            if m.group(2) == "LO12_I" and m.group(3) in aliases and last_dest:
                # lw rd, %lo(g_phyFuns) loads the table pointer; addi/mv forms its address
                state[last_dest] = "PF" if last_op == "lw" else "PFADDR"; live.pop(last_dest, None)
            if m.group(2) in ("CALL", "CALL_PLT"):
                yield fn, m.group(3), int(m.group(1), 16), sorted(live, key=lambda r: int(r[1:]))
            continue
        m = re.match(r"^\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if not m:
            continue
        addr = int(m.group(1), 16); op = m.group(2); body = m.group(3).split("#")[0]
        ops = [x.strip() for x in body.split(",")] if body.strip() else []
        last_dest = None; last_op = op
        if op in ("jalr", "jr"):
            r = re.sub(r"^-?\d*\((\w+)\)$", r"\1", ops[-1]) if ops else None
            if r in state and state[r].startswith("phyfun_slot_"):
                yield fn, state[r], addr, sorted(live, key=lambda r: int(r[1:]))
            if op == "jalr":
                live = {}; state = {k: v for k, v in state.items() if k.startswith("s")}
            continue
        if op in ("call", "jal", "tail"):
            live = {}; state = {k: v for k, v in state.items() if k.startswith("s")}
            continue
        if op in NODEST or not ops:
            for r in REGS.findall(body):
                live.pop(r, None)
            continue
        rd = ops[0]
        for r in REGS.findall(",".join(ops[1:])):
            live.pop(r, None)
        last_dest = rd
        new = None
        if op == "lw":
            mm = re.match(r"(-?\d+)\((\w+)\)", ops[1])
            if mm and state.get(mm.group(2)) == "PF":
                new = f"phyfun_slot_{int(mm.group(1))}"
            elif mm and state.get(mm.group(2)) == "PFADDR" and int(mm.group(1)) == 0:
                new = "PF"
        elif op == "mv" and len(ops) > 1:
            new = state.get(ops[1])
        if new:
            state[rd] = new
        else:
            state.pop(rd, None)
        if rd in AREGS:
            if new:
                live.pop(rd, None)
            else:
                live[rd] = addr


def g_phyfuns_aliases(obj):
    """g_phyFuns plus any local anchor symbol at offset 0 of its section (.bss.g_phyFuns)."""
    out = subprocess.run(["riscv32-esp-elf-readelf", "-sSW", str(obj)], capture_output=True, text=True).stdout
    sec = re.search(r"\[\s*(\d+)\]\s+\.bss\.g_phyFuns\s", out)
    names = {"g_phyFuns"}
    if sec:
        for m in re.finditer(r"^\s*\d+:\s+00000000\s+\d+\s+NOTYPE\s+LOCAL\s+DEFAULT\s+(\d+)\s+(\S+)$", out, re.M):
            if m.group(1) == sec.group(1):
                names.add(m.group(2))
    return names


def calls(archive=ARCHIVE):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["riscv32-esp-elf-ar", "x", str(archive)], cwd=d, check=True)
        out = []
        for obj in sorted(Path(d).glob("*.o")):
            text = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True,
                                  text=True).stdout
            out += [(obj.name, *c) for c in scan(text, g_phyfuns_aliases(obj))]
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json")
    ap.add_argument("--family", default="wave44")
    ap.add_argument("--archive", default=str(ARCHIVE),
                    help="archive to scan (librftest.a for --family wave52)")
    args = ap.parse_args()
    res = calls(Path(args.archive))
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=0))
    slots = collections.defaultdict(collections.Counter)
    for _, fn, callee, _, regs in res:
        if callee.startswith("phyfun_slot_"):
            slots[callee][",".join(regs) or "-"] += 1
    print("slot live-register sets over all libphy call sites:")
    for s in sorted(slots, key=lambda s: int(s.split("_")[-1])):
        print(f"  {s}: {dict(slots[s])}")
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "case_families"))
    spec = importlib.util.spec_from_file_location("verify_rv32", HERE / "verify.py")
    v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
    cb = importlib.import_module(f"{args.family}_callbacks")
    sig = {n: (0 if t[2] == "void" else len(t[2].split(","))) for n, t in v.TARGETS.items()}
    fam = {n for n, t in v.TARGETS.items() if t[3] == args.family}
    payload = getattr(cb, "PAYLOAD_ARITY", {}); target_arity = getattr(cb, "TARGET_ARITY", {})
    print(f"\n{args.family} calls wider than recorded (callee, offset, recorded, live, prototype):")
    for _, fn, callee, off, regs in res:
        if fn not in fam or callee not in cb.CALLBACKS or callee.startswith("__") or callee in SPECIAL:
            continue
        n = target_arity.get(fn, {}).get(callee) or max(cb.ARITY.get(callee, 2), payload.get(callee, 0))
        live = max([int(r[1:]) + 1 for r in regs], default=0)
        want = live if callee.startswith("phyfun_slot_") else min(live, sig.get(callee, live))
        if want > n:
            print(f"  {fn}: {callee} @{off:#x} recorded {n}, live {live}, prototype {sig.get(callee)}")


if __name__ == "__main__":
    main()
