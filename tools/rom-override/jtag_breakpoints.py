#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Write the gdb script for a JTAG reach run of naked ROM-bound bodies (see jtag_reach.py).

    jtag_breakpoints.py ELF SYMBOL=IMPL [SYMBOL=IMPL ...] > reach.gdb

SYMBOL=SYMBOL breakpoints a plain linked body once (jtag_reach.py --plain). With --attach the script
halts the running target instead of resetting it, so a run another tool has started (and whose
serial log it is recording) carries on under the breakpoints.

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


def script(table, pairs, attach=False):
    address = {}
    for start, _, name in table:
        address.setdefault(name, start)
    lines = ["set pagination off", "set confirm off", "target extended-remote :3333",
             "monitor halt" if attach else "monitor reset halt", "maintenance flush register-cache"]
    seen = set()
    for symbol, impl in pairs:
        # SYMBOL=SYMBOL (a plain linked body, jtag_reach.py --plain) needs one breakpoint, not two
        for name in dict.fromkeys((symbol, impl)):
            if name in seen:
                continue
            seen.add(name)
            if name not in address:
                raise SystemExit(f"{name}: not in the ELF's symbol table")
            lines += [f"thbreak *0x{address[name]:08x}", "commands", "silent",
                      f'printf "C3HIT sym={name} pc=0x%08x ra=0x%08x\\n", $pc, $ra',
                      "continue", "end"]
    lines += [f'printf "C3JTAG target sym={s} impl={i}\\n"' for s, i in pairs]
    lines += ['printf "C3JTAG armed\\n"', "continue"]
    return "\n".join(lines) + "\n"


def main():
    args = [a for a in sys.argv[1:] if a != "--attach"]
    if len(args) < 2:
        raise SystemExit(__doc__)
    pairs = [tuple(x.split("=", 1)) for x in args[1:]]
    sys.stdout.write(script(symbols(args[0]), pairs, attach="--attach" in sys.argv[1:]))


if __name__ == "__main__":
    main()
