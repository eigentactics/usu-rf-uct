<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ROM override: board reach

A C3_ROM_OVERRIDE image links our C bodies in place of the ROM-bound functions listed in
`bodies.json` (Wi-Fi) and `bodies-bt.json` (BT). Two methods record, on silicon, that a body ran and
who called it. Both write `reached.json` in the same shape:
`{"reached": {symbol: {"caller_<run>": caller}}, "unreached": [...], "runs": {...}}`.

## Instrumented bodies: `romov_reach.py`

Build with C3_COVERAGE: each body gets -finstrument-functions, and the probe prints
`COVER fn=.. caller=..` per first entry and `COVER done` at the end of the run.
`romov_reach.py --run NAME=ELF:SERIAL` maps those lines to symbols.

## Naked bodies: JTAG hardware breakpoints (`jtag_breakpoints.py`, `jtag_reach.py`)

A naked trampoline (`__attribute__((naked))`, `tail <body>`) has no prologue for the
-finstrument-functions hook, so `tools/coverage_sources.py` leaves it (and its source's C body)
uninstrumented, and COVER can never show it. The standard method for these bodies (coordinator
ruling 2026-12-18) is hardware breakpoints over the C3's built-in USB-JTAG, on the same override
image:

1. `jtag_breakpoints.py ELF SYMBOL=BODY ... > reach.gdb` writes the gdb script. It sets a temporary
   hardware breakpoint (`thbreak`) at each trampoline and at the C body it tail-jumps to. Each
   breakpoint prints `C3HIT sym=.. pc=.. ra=..` on its first hit; gdb deletes it then, so later
   calls never halt the CPU again. (A command-list `disable` did not hold: every call kept halting,
   and the board reset.) The script prints one `C3JTAG target sym=.. impl=..` line per pair and
   `C3JTAG armed` before it continues the target.
2. Run openocd with `-c "adapter serial <USB serial>" -f board/esp32c3-builtin.cfg`. The adapter
   serial is needed when more than one Espressif USB-JTAG device is attached. Run gdb with
   `-batch -x reach.gdb ELF`, and log the board's serial output for the same run.
3. `jtag_reach.py --run NAME=ELF:GDBLOG --output reached.json`. A pair counts only when the log is
   armed and both the trampoline and its body hit at their ELF addresses. The caller is the function
   containing ra - 2: a tail jump keeps ra, so both hits name the trampoline's caller.

Evidence for a JTAG round records the sha256 of the ELF and of the flashed .bin built from it.
The round's serial markers, taken from the boot after openocd's reset, must equal those of the same
image's C3_COVERAGE run, with timing fields masked: the halts must change nothing observable.
`tools/test_jtag_reach.py` covers the parser and the generated script hermetically.

The openocd user needs USB access to the device (303a:1001). openocd-esp32's
`share/openocd/contrib/60-openocd.rules` grants it to group plugdev.
