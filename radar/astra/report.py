# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Summarize a local loopback log. No connection to the board is needed."""
import argparse
import cmath
from collections import defaultdict, namedtuple
from math import degrees, log10, pi, remainder
from statistics import mean, median, pstdev

IQ = namedtuple("IQ", "index tick cycles window tone before after fft i q power phase")
ADC = namedtuple("ADC", "step count done cycles turns clips peak rms rate")


def read(stream):
    groups = defaultdict(list)
    adc = defaultdict(list)
    pending = None
    cfg = []
    for line in stream:
        fields = line.split()
        if fields[:2] == ["ASTRA", "cfg"]:
            cfg.append(dict(part.split("=") for part in fields[2:]))
        elif fields[:2] == ["ASTRA", "burst"]:
            _, _, mode, channel, calls, count, _, _ = fields
            if calls != "2" or pending is not None:
                raise ValueError("unexpected number of calibration calls or missing end")
            pending = True
            rows, snapshot = [], None
        elif fields[:1] == ["IQ"]:
            row = IQ(*map(int, fields[1:-1]), float(fields[-1]))
            if pending is None or row.index != len(rows):
                raise ValueError("unexpected IQ record")
            rows.append(row)
        elif fields[:1] == ["ADC"]:
            if pending is None or snapshot is not None:
                raise ValueError("unexpected ADC record")
            snapshot = ADC(*map(int, fields[1:8]), *map(float, fields[8:]))
        elif fields[:2] == ["ASTRA", "rejected"]:
            raise ValueError("configuration rejected")
        elif fields[:2] == ["ASTRA", "done"]:
            if pending is not None:
                if len(cfg) != 2 or any(c["ch"] != channel or c["second"] != "0" or
                                        not 0 < int(c["qdbm"]) <= 40 or c["gain"] != "65" or
                                        c["fft"] != "65" for c in cfg):
                    raise ValueError("missing or invalid radio readback")
                if len(rows) != int(count) or (rows and snapshot):
                    raise ValueError("record count mismatch")
                if rows:
                    if len(rows) != (4 if mode == "t" else 24):
                        raise ValueError("short burst")
                    groups[channel, mode].append(rows)
                elif snapshot and snapshot.done == snapshot.count and snapshot.count in (2048, 8192):
                    adc[channel].append(snapshot)
                else:
                    raise ValueError("missing ADC data")
            pending, cfg = None, []
    if pending is not None or cfg or not (groups or adc):
        raise ValueError("incomplete log")
    return groups, adc


def phase(row):
    return degrees(cmath.phase(complex(row.i, row.q)))


def spread(angles):
    # Centre before measuring scatter so the wrap at 180 degrees is harmless
    # for a tight cluster. This statistic assumes the points form one cluster.
    return pstdev(remainder(a - angles[0], 360) for a in angles)


def summarize(groups, adc):
    rows = [r for bursts in groups.values() for b in bursts for r in b]
    print(f"{sum(map(len, groups.values()))} IQ bursts, {len(rows)} pairs, "
          f"{sum(map(len, adc.values()))} ADC snapshots")
    print("Gain fields before/after and FFT field:", sorted({(r.before, r.after, r.fft) for r in rows}))
    for channel in sorted({c for c, _ in groups} | set(adc)):
        print("Channel", channel)
        for mode in ("h", "r"):
            bursts = groups.get((channel, mode), [])
            if not bursts:
                continue
            if any(not (r.i or r.q) for b in bursts for r in b):
                raise ValueError("zero signal in phase test")
            tail = [[phase(r) for r in b[-8:]] for b in bursts]
            centres = [degrees(cmath.phase(sum(cmath.rect(1, a*pi/180) for a in data))) for data in tail]
            shift = [remainder(phase(b[-1])-phase(b[0]), 360) for b in bursts]
            print(f"  {mode}: {len(bursts)} bursts, median within-tail SD {median(map(spread, tail)):.4f} deg,"
                  f" across-tail SD {spread(centres):.4f} deg, median end-start {median(shift):+.4f} deg,"
                  f" mean centre {mean(centres):.4f} deg")
        times = defaultdict(list)
        for burst in groups.get((channel, "w"), []):
            for row in burst[1:]:
                times[row.window].append(row.cycles)
        if times:
            print("  median estimator us at 160 MHz:", {n: median(v)/160 for n, v in sorted(times.items())})
        quiet = [r for b in groups.get((channel, "z"), []) for r in b]
        if quiet:
            print(f"  tone off: {sum(not (r.i or r.q) for r in quiet)}/{len(quiet)} zero IQ pairs")
        steps = [b for b in groups.get((channel, "a"), [])]
        if steps:
            levels = [median(abs(complex(r.i, r.q)) for b in steps for r in b[j::4]) for j in range(4)]
            print("  attenuation response dB:", [round(20*log10(x/levels[0]), 3) for x in levels])
        errors = [abs(remainder(phase(r)-degrees(r.phase), 360))
                  for b in groups.get((channel, "p"), []) for r in b]
        if errors:
            print(f"  phase helper max error {max(errors):.5f} deg")
        for mode, width in (("f", 2), ("t", 4)):
            series = groups.get((channel, mode), [])
            if series:
                print(f"  {mode} phase SD by slot:",
                      [round(spread([phase(r) for b in series for r in b[j::width]]), 4)
                       for j in range(width)])
        shots = adc.get(channel, [])
        if shots:
            print(f"  {sum(s.count for s in shots)} ADC samples, {sum(s.clips for s in shots)} rail hits,"
                  f" peak {max(s.peak for s in shots)}")
            lengths = sorted({s.count for s in shots})
            if len({s.count for s in shots if s.step == 128}) == 2:
                lo, hi = lengths[0], lengths[-1]
                def timer(n):
                    return median(s.cycles for s in shots if s.count == n and s.step == 128)
                MHz = 160 * (hi-lo) / (timer(hi)-timer(lo))
                print(f"  inferred rate {MHz:.4f} MS/s")
            for step in sorted({s.step for s in shots}):
                turns = [abs(s.turns) for s in shots if s.step == step and s.count == lengths[-1]]
                if turns:
                    matches = sum(s.turns == -4 * step for s in shots if s.step == step and s.count == 8192)
                    expected = f", {matches}/{len(turns)} at −4 turns/step" if lengths[-1] == 8192 else ""
                    print(f"  step {step}, {lengths[-1]} samples: {min(turns)}..{max(turns)} turns{expected}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=argparse.FileType("r"))
    summarize(*read(parser.parse_args().log))
