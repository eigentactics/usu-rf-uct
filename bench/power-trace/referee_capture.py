#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Record a power-referee session: the board's console and its supply current on one host clock.

    python3 -B bench/power-trace/referee_capture.py --serial /dev/serial/by-id/<your-board> \\
        --baud 921600 --seconds 600 --out DIR SOURCE

SOURCE is one of:
    ina219:BUS:ADDR:SHUNT_OHM[:RANGE_mV]     e.g. ina219:1:0x40:0.1:80   (Linux i2c-dev)
    scope:PROFILE:HOST[:CHANNEL[:SHUNT_OHM]] e.g. scope:rigol-ds1000z:10.0.1.50:1:0.1
    replay:CURRENT.csv                       re-stamp a recorded trace (tests, dry runs)

Writes DIR/serial.log (`<host_s> <line>`, time.monotonic()) and DIR/current.csv (calibrate.py's
format; metadata includes the console baud). Then run calibrate.py on them.

The board: ps-station built with sdkconfig.lightsleep (UART console on GPIO21/20, no USB data,
5 V supply through the current sensor). The console is read with termios (stdlib, no pyserial).
"""
import argparse
import os
import sys
import termios
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instruments  # noqa: E402

BAUDS = {115200: termios.B115200, 230400: termios.B230400, 460800: termios.B460800,
         921600: termios.B921600}


def open_serial(port, baud):
    fd = os.open(port, os.O_RDONLY | os.O_NOCTTY)
    attrs = termios.tcgetattr(fd)
    attrs[0] = 0                                   # iflag
    attrs[1] = 0                                   # oflag
    attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    attrs[3] = 0                                   # lflag: raw
    attrs[4] = attrs[5] = BAUDS[baud]
    attrs[6][termios.VMIN] = 0
    attrs[6][termios.VTIME] = 1                    # 100 ms read timeout
    termios.tcsetattr(fd, termios.TCSANOW, attrs)
    return fd


def serial_thread(fd, out_path, stop):
    with open(out_path, "w") as out:
        buf = b""
        while not stop.is_set():
            chunk = os.read(fd, 4096)
            if not chunk:
                continue
            t = time.monotonic()
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for line in lines:
                out.write(f"{t:.6f} {line.decode(errors='replace').rstrip()}\n")
            out.flush()


def make_source(spec):
    kind, _, rest = spec.partition(":")
    if kind == "ina219":
        parts = rest.split(":")
        bus = instruments.LinuxI2C(parts[0])
        return instruments.Ina219(bus, int(parts[1], 0), float(parts[2]), int(parts[3]) if len(parts) > 3 else 80)
    if kind == "scope":
        parts = rest.split(":")
        return instruments.ScpiScope(parts[1], parts[0], int(parts[2]) if len(parts) > 2 else 1,
                                     float(parts[3]) if len(parts) > 3 else 0.1)
    if kind == "replay":
        return instruments.ReplaySource(rest, start_s=time.monotonic(), realtime=True)
    raise SystemExit(f"unknown source {spec!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("--serial", required=True)
    parser.add_argument("--baud", type=int, default=921600, choices=sorted(BAUDS))
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--period-ms", type=float, default=0.0, help="INA219 poll period (0: as fast as possible)")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = make_source(args.source)
    fd = open_serial(args.serial, args.baud)
    stop = threading.Event()
    reader = threading.Thread(target=serial_thread, args=(fd, args.out / "serial.log", stop), daemon=True)
    reader.start()
    meta = {"baud": args.baud, "clock": "time.monotonic", "started_unix": round(time.time(), 3)}
    try:
        if isinstance(source, instruments.ScpiScope):
            source.capture(args.seconds)
            n = instruments.write_csv(args.out / "current.csv", source, source.samples(), meta)
        else:
            deadline = time.monotonic() + args.seconds

            def bounded():
                gen = source.samples(args.period_ms / 1000) if isinstance(source, instruments.Ina219) \
                    else source.samples()
                for sample in gen:
                    if time.monotonic() > deadline:
                        return
                    yield sample
            n = instruments.write_csv(args.out / "current.csv", source, bounded(), meta)
    finally:
        stop.set()
        reader.join(2)
        os.close(fd)
        source.close()
    print(f"{n} current samples, console in {args.out / 'serial.log'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
