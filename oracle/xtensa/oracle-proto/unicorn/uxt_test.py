# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared by the Unicorn adapter's tests: both engines behind one constructor, the probe image,
and a PASS/FAIL line counter."""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))          # the oracle-proto scripts these tests drive
import ucxt                                   # noqa: E402
from uxt import tool                          # noqa: E402
import xtemu, xtelf                           # noqa: E402
import run_torture as rt                      # noqa: E402

ENGINES = ("xtemu", "unicorn")
DATA = 0x3FCA0000                             # a page inside the ESP32-S3 internal DRAM range
OUTSIDE = 0x3F900000                          # mapped RAM that is not internal DRAM
IRAM_DATA = 0x403B0000                        # mapped, inside the instruction-bus RAM range
failures = 0


def check(ok, text):
    global failures
    failures += not ok
    print(("PASS  " if ok else "FAIL  ") + text)
    return ok


def finish():
    print("PASS" if not failures else f"FAIL ({failures})")
    sys.exit(1 if failures else 0)


def probes():
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    path = build / "probes.elf"
    subprocess.run([tool("gcc"), "-nostdlib", "-T", str(HERE.parent / "torture/link.ld"), "-Wl,-e,p_l32i", "-o", str(path),
                    str(HERE / "probes.S")], check=True)
    return xtelf.Elf(path)


def machine(engine, elf, **kwargs):
    """A machine with the probe image, a stack and the three data pages."""
    xt = xtemu.Xt() if engine == "xtemu" else ucxt.UcXt(**kwargs)
    xt.mem_map(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)
    for base in (DATA, OUTSIDE, IRAM_DATA):
        xt.mem_map(base, 0x1000)
    elf.load(xt)
    return xt


def outcome(xt, elf, symbol, args, count=100000):
    """("value", a2) or ("fault", class) of one probe call; the class is the key word both engines use."""
    try:
        return "value", rt.call(xt, elf.symbols[symbol][0], args, count=count)
    except xtemu.XtFault as fault:
        text = str(fault)
        for word in ("LoadStoreAlignment", "LoadStoreError", "StoreProhibited", "IllegalInstruction", "unmapped",
                     "helper", "instruction bound"):
            if word in text:
                return "fault", word
        return "fault", text


def fault_class(text):
    """The engine-independent part of a fault message, as the S3 harness computes it
    (oracle/xtensa/oracle/machine.py): two engines must give the same class for the same fault."""
    text = re.sub(r"0x[0-9a-fA-F]+|-?\b\d+\b", "#", text)
    return re.split(r" at |:| \(", text, maxsplit=1)[0].strip()
