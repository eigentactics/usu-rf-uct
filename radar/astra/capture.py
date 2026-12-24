# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run bounded calibration experiments on an already provisioned Astra board."""
import argparse
import io
import os
from pathlib import Path
import time

from report import read

LOCAL = Path(__file__).resolve().parents[1] / "local" / "astra"


def plan(test):
    if test == "drift":
        return ["h1", "r1", "h6", "r6"] * 120 + ["s1"]
    if test == "repeat":
        adjacent = ["x1"] * 40 + ["x6"] * 40 + ["x1"] * 20
        return adjacent + [op for op in ("k1", "d1", "k6", "d6") for _ in range(4)] + ["s1"]
    counts = dict(s=1, h=12, r=12, w=8, f=10, p=4, a=6, g=6, z=4, t=12,
                  k=5, d=5, e=5, u=5, v=5, x=5, j=5)
    sweep = [op + ch for ch in "16" for op, n in counts.items() for _ in range(n)]
    return sweep + ["h1", "h6"] * 32 + ["s1"]


def collect(port, op):
    port.write(f"astra {op}\n".encode("ascii"))
    end = time.monotonic() + 3
    lines = []
    while time.monotonic() < end:
        line = port.readline().strip()
        if line.startswith((b"ASTRA cfg ", b"ASTRA burst ", b"IQ ", b"ADC ", b"DELAY ", b"ASTRA done")):
            lines.append(line.decode("ascii"))
        if line == b"ASTRA rejected":
            raise RuntimeError("board rejected radio settings")
        if line == b"ASTRA done":
            if not lines[0].startswith(f"ASTRA cfg ch={op[1]} second=0 qdbm=8 gain=65 fft=65 "):
                raise RuntimeError("unexpected radio settings")
            result = "\n".join(lines) + "\n"
            if op[0] != "s":
                if not lines[1].startswith(f"ASTRA burst {op[0]} {op[1]} "):
                    raise RuntimeError("unexpected experiment")
                read(io.StringIO(result))
            return result
    raise TimeoutError(f"no complete reply for {op}")


def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=Path, help="assigned USB serial device by ID")
    parser.add_argument("test", choices=["survey", "drift", "repeat"])
    args = parser.parse_args()
    os.umask(0o077)
    LOCAL.mkdir(parents=True, exist_ok=True)
    filename = LOCAL / f"{args.test}-{time.time_ns()}.log"
    device = serial.Serial(None, 115200, timeout=0.2, write_timeout=1, exclusive=True)
    device.dtr = device.rts = False
    device.port = str(args.port)
    with filename.open("x") as log, device:
        time.sleep(0.3)
        for op in plan(args.test):
            log.write(collect(device, op))
            log.flush()
    print(filename)


if __name__ == "__main__":
    main()
