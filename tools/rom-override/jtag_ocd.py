#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""JTAG hardware breakpoints driven over openocd's Tcl port, without gdb (2026-12-22).

jtag_breakpoints.py's gdb script can lose its breakpoints. On the C3, openocd resets the target when it
examines a running app with memory protection on ("Memory protection is enabled. Reset target to disable it").
gdb's final `continue` then finds the target running ("Cannot execute this command while the target is
running"), the batch script ends, and gdb detaches and removes every breakpoint. jtag_reach.py still saw
"C3JTAG armed" in those logs.

This tool talks to openocd directly (Tcl RPC, port 6666):
  1. `reset halt`: the app restarts from the reset vector, before it enables memory protection;
  2. one hardware breakpoint (`bp ADDR 2 hw`) at each target address, then `resume`;
  3. "C3JTAG armed" is printed only after every `bp` was accepted and the target was resumed (running, or
     already halted again at a breakpoint);
  4. while it runs: poll the state; on a halt at a target address print
     "C3HIT sym=<name> pc=0x.. ra=0x..", remove that breakpoint (first hit only, as the gdb script's
     thbreak) and resume. A halt anywhere else is resumed and logged as "C3JTAG other-halt".
It stops after --seconds or on SIGTERM. The log has jtag_breakpoints.py's line format, so
`jtag_reach.py --plain` (or the naked-pair mode) reads it unchanged.

    jtag_ocd.py ELF SYMBOL=IMPL [SYMBOL=IMPL ...] --log LOG [--port 6666] [--seconds 1500]
"""
import argparse
import re
import signal
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coverage_report import symbols  # noqa: E402

EOT = b"\x1a"
REG = re.compile(r"0x([0-9a-fA-F]+)")


class Ocd:
    """openocd's Tcl RPC: each command is sent and answered with a trailing 0x1a."""

    def __init__(self, port, host="127.0.0.1", timeout=10):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.buf = b""

    def __call__(self, command):
        self.sock.sendall(command.encode() + EOT)
        while EOT not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("openocd closed the Tcl connection")
            self.buf += chunk
        answer, self.buf = self.buf.split(EOT, 1)
        return answer.decode(errors="replace").strip()


def reg_value(text):
    """The value in `reg pc` output such as 'pc (/32): 0x4205d7c8'."""
    m = REG.search(text.split(":", 1)[-1])
    if not m:
        raise ValueError(f"no register value in {text!r}")
    return int(m.group(1), 16)


def targets(table, pairs):
    """{address: [name, ...]} for every SYMBOL and IMPL of the pairs (one address for SYMBOL=SYMBOL)."""
    address = {}
    for start, _, name in table:
        address.setdefault(name, start)
    out = {}
    for symbol, impl in pairs:
        for name in dict.fromkeys((symbol, impl)):
            if name not in address:
                raise SystemExit(f"{name}: not in the ELF's symbol table")
            out.setdefault(address[name], [])
            if name not in out[address[name]]:
                out[address[name]].append(name)
    return out


def hit_lines(names, pc, ra):
    return [f"C3HIT sym={name} pc=0x{pc:08x} ra=0x{ra:08x}" for name in names]


def run(ocd, wanted, pairs, log, seconds, poll=0.05):
    stop = {"now": False}
    signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))

    def say(line):
        log.write(line + "\n")
        log.flush()

    say(f"C3JTAG reset halt: {ocd('reset halt')!r}")
    state = ocd("[target current] curstate")
    if state != "halted":
        say(f"C3JTAG not halted after reset ({state}); nothing armed")
        return 1
    for addr in sorted(wanted):
        answer = ocd(f"bp 0x{addr:08x} 2 hw")
        if "rror" in answer or "fail" in answer.lower():
            say(f"C3JTAG bp 0x{addr:08x} refused: {answer}")
            return 1
    for symbol, impl in pairs:
        say(f"C3JTAG target sym={symbol} impl={impl}")
    ocd("resume")
    state = ocd("[target current] curstate")
    if state not in ("running", "halted"):  # halted: a breakpoint may already have hit
        say(f"C3JTAG target {state} after resume; nothing armed")
        return 1
    say("C3JTAG armed")
    pending = dict(wanted)
    end = time.monotonic() + seconds
    while time.monotonic() < end and not stop["now"]:
        if ocd("[target current] curstate") != "halted":
            time.sleep(poll)
            continue
        pc, ra = reg_value(ocd("reg pc")), reg_value(ocd("reg ra"))
        if pc in pending:
            for line in hit_lines(pending.pop(pc), pc, ra):
                say(line)
            ocd(f"rbp 0x{pc:08x}")
        else:
            say(f"C3JTAG other-halt pc=0x{pc:08x}")
        ocd("resume")
    # Unhit breakpoints stay set: openocd refuses to remove one while the target runs, and its own exit clears them.
    say(f"C3JTAG done unhit={len(pending)}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("elf")
    p.add_argument("pairs", nargs="+", help="SYMBOL=IMPL (SYMBOL=SYMBOL for a plain linked body)")
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--port", type=int, default=6666)
    p.add_argument("--seconds", type=float, default=1500)
    a = p.parse_args()
    pairs = [tuple(x.split("=", 1)) for x in a.pairs]
    wanted = targets(symbols(a.elf), pairs)
    with open(a.log, "a") as log:
        return run(Ocd(a.port), wanted, pairs, log, a.seconds)


if __name__ == "__main__":
    sys.exit(main())
