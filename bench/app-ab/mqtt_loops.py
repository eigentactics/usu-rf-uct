#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count esp-mqtt reconnect loops per broker restart in iot_ab.py mqtt sessions.

    mqtt_loops.py SESSION [SESSION...]

A loop is a run of "c3ab-board disconnected due to protocol error" lines in the broker log
(mosquitto.log, or the filtered mosquitto-events.log.gz of the evidence tree) that starts
after a broker restart. Each restart is the "terminating" line. The restart a loop belongs to
is the last one before its first protocol error. Prints one row per run and a total per image:
restarts, restarts followed by a loop, protocol errors, and the ID reuses mosquitto
reported.
"""
import argparse
import gzip
import json
from pathlib import Path
import re


def seconds(stamp):
    h, m, s = (int(x) for x in stamp.split(":"))
    return h * 3600 + m * 60 + s


def broker_log(run):
    for name in ("mosquitto.log", "mosquitto-events.log.gz"):
        path = run / name
        if path.exists():
            data = path.read_bytes()
            return (gzip.decompress(data) if name.endswith(".gz") else data).decode(errors="replace")
    return None


def image(run):
    for name in ("run.json", "run.json.gz"):
        path = run / name
        if path.exists():
            data = path.read_bytes()
            return json.loads(gzip.decompress(data) if name.endswith(".gz") else data).get("image")
    return run.name.split("-", 1)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sessions", nargs="+", type=Path)
    args = parser.parse_args()
    totals = {}
    print("| run | image | restarts | restarts followed by a loop | protocol errors | reused IDs |")
    print("|---|---|---|---|---|---|")
    for session in args.sessions:
        for run in sorted(p for p in session.iterdir() if p.is_dir()):
            text = broker_log(run)
            if text is None:
                continue
            stops = [seconds(m) for m in re.findall(r"^(\d\d:\d\d:\d\d): mosquitto version \S+ terminating", text, re.M)]
            # The last stop is the end of the run, not a restart.
            restarts = stops[:-1]
            errors = [seconds(m) for m in
                      re.findall(r"^(\d\d:\d\d:\d\d): Client c3ab-board disconnected due to protocol error", text, re.M)]
            reused = len(re.findall(r"Reused message ID \d+ from c3ab-board", text))
            looped = set()
            for t in errors:
                before = [i for i, r in enumerate(restarts) if r <= t]
                if before:
                    looped.add(before[-1])
            name = image(run)
            print(f"| {session.name}/{run.name} | {name} | {len(restarts)} | {len(looped)} | {len(errors)} | {reused} |")
            total = totals.setdefault(name, [0, 0, 0])
            total[0] += len(restarts)
            total[1] += len(looped)
            total[2] += len(errors)
    print()
    print("| image | restarts | followed by a loop | protocol errors |")
    print("|---|---|---|---|")
    for name, (restarts, looped, errors) in sorted(totals.items()):
        print(f"| {name} | {restarts} | {looped} | {errors} |")


if __name__ == "__main__":
    main()
