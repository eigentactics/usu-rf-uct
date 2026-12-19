#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Write the gdb script for a JTAG reach run of naked ROM-bound bodies (see jtag_reach.py).

    jtag_breakpoints.py ELF SYMBOL=IMPL [SYMBOL=IMPL ...] > reach.gdb

For each pair it sets a hardware breakpoint at SYMBOL (the naked trampoline) and at IMPL (the C body
it tail-jumps to), at their addresses in ELF. Each is a temporary hardware breakpoint (thbreak): gdb
deletes it on its first hit, so later calls never halt the CPU again (a command-list `disable` did
not hold on the board: every call kept halting, and the halts reset the chip). On that hit it prints
"C3HIT sym=<name> pc=0x.. ra=0x.." and continues. The script resets and halts the target through openocd (gdb port 3333), arms every
breakpoint, prints one "C3JTAG target sym=.. impl=.." line per pair and "C3JTAG armed", then
continues. Stop it from outside (timeout) once the board run has finished."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coverage_report import symbols  # noqa: E402


def script(table, pairs):
    address = {}
    for start, _, name in table:
        address.setdefault(name, start)
    lines = ["set pagination off", "set confirm off", "target extended-remote :3333",
             "monitor reset halt", "maintenance flush register-cache"]
    for symbol, impl in pairs:
        for name in (symbol, impl):
            if name not in address:
                raise SystemExit(f"{name}: not in the ELF's symbol table")
            lines += [f"thbreak *0x{address[name]:08x}", "commands", "silent",
                      f'printf "C3HIT sym={name} pc=0x%08x ra=0x%08x\\n", $pc, $ra',
                      "continue", "end"]
    lines += [f'printf "C3JTAG target sym={s} impl={i}\\n"' for s, i in pairs]
    lines += ['printf "C3JTAG armed\\n"', "continue"]
    return "\n".join(lines) + "\n"


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    pairs = [tuple(x.split("=", 1)) for x in sys.argv[2:]]
    sys.stdout.write(script(symbols(sys.argv[1]), pairs))


if __name__ == "__main__":
    main()
