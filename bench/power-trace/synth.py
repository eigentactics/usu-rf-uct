#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Synthetic power-referee data from known coefficients, for testing calibrate.py.

    python3 -B bench/power-trace/synth.py OUT_DIR [--seed N] [--seconds-scale F] [--no-light-sleep]

Writes OUT_DIR/serial.log (host-timestamped console: PWR lines every 10 s, PWREV dumps every 500 ms),
OUT_DIR/current.csv (INA219-like samples) and OUT_DIR/truth.json (the coefficients and clock).

The board timeline has four phases:
1. light sleep between DTIM wakes (204.8 ms cycles);
2. modem sleep only (CPU awake between wakes);
3. a TX-heavy load at one target power;
4. the same load at a second power.

Each RF-on period starts with a PHY wake (phy_wakeup_init) and may carry TX frames.

The current is piecewise constant per state, plus i_tx during TX airtime and q_wake spread over
150 us at each wake. The current instrument averages over a conversion window (532 us, as an
INA219 at 12 bits), samples at about 1 kHz with timing jitter, adds noise and quantizes to the
INA219's 0.1 mA LSB (10 uV over 0.1 ohm). Host time is h = offset + (1 + drift) * board time.
Each serial line arrives after its UART time plus a random USB-serial latency.
"""
import argparse
import bisect
import json
import random
from pathlib import Path

TRUTH = {"voltage_V": 5.0, "i_cpu_mA": 22.0, "i_rf_mA": 78.0, "i_ls_mA": 0.9,
         "q_wake_uC": 6.0, "i_tx_mA@40": 95.0, "i_tx_mA@60": 140.0}
CLOCK = {"offset_s": 12.3456, "drift_ppm": 37.0}
INSTRUMENT = {"conversion_us": 532, "period_us": 1000, "jitter_us": 150, "noise_mA": 0.4, "lsb_mA": 0.1}
BAUD = 921600


class Board:
    """Builds the event list and the current breakpoints in board microseconds."""

    def __init__(self, rng, truth):
        self.rng, self.t = rng, truth
        self.events = []          # (t_us, name, arg)
        self.steps = []           # (t_us, delta_mA)
        self.rf_on, self.ls = [], []
        self.wakes, self.tx = [], []   # wake times; (t, airtime_us, level)
        self.level = 40

    def _state(self, start, end, mA):
        if end > start:
            self.steps += [(start, mA), (end, -mA)]

    def awake(self, start, end):
        self._state(start, end, self.t["i_cpu_mA"])

    def sleep(self, start, end):
        self.ls.append((start, end))
        self.events += [(start, "ls_in", 0), (end, "ls_out", 0)]
        self._state(start, end, self.t["i_ls_mA"])

    def rf(self, start, end, frames):
        """An RF-on period with a PHY wake at its start and `frames` TX frames inside."""
        self.rf_on.append((start, end))
        self.events += [(start, "phy_en_in", 1), (start + 245, "phy_en_out", 1),
                        (start + 60, "wake_in", 0), (start + 210, "wake_out", 0),
                        (end - 40, "phy_dis_in", 1), (end, "phy_dis_out", 1), (end - 20, "close", 0)]
        self._state(start, end, self.t["i_rf_mA"])
        self.wakes.append(start + 60)
        q_mA = self.t["q_wake_uC"] / 150.0 * 1000     # uC over 150 us -> mA
        self._state(start + 60, start + 210, q_mA)
        t = start + 400
        for _ in range(frames):
            air = self.rng.choice((70, 120, 300, 800, 1500, 2600))
            if t + air + 100 >= end:
                break
            self.tx.append((t, air, self.level))
            rate = 11 if air < 200 else 20
            self.events.append((t, "tx", (rate << 10) | min((air + 7) // 8, 1023)))
            self._state(t, t + air, self.t[f"i_tx_mA@{self.level}"])
            t += air + self.rng.randint(150, 1200)

    def set_level(self, t, level):
        self.level = level
        self.events.append((t, "tx_gain", (6 << 8) | level))


def build_board(rng, truth, scale=1.0, light_sleep=True):
    b = Board(rng, truth)
    t = 3_000_000                      # board time at the start of the trace
    start = t
    b.set_level(t, 40)
    phases = [("ls" if light_sleep else "modem", 60), ("modem", 50), ("load", 30), ("load60", 25)]
    for name, seconds in phases:
        end = t + int(seconds * scale * 1e6)
        if name == "load60":
            b.set_level(t, 60)
        while t < end:
            if name in ("ls", "modem"):
                cycle = 204_800
                wake_at = t + rng.randint(800, 1500)
                rf_len = rng.randint(4_000, 9_000)
                rf_end = wake_at + rf_len
                after = rf_end + rng.randint(500, 1500)
                if name == "ls":
                    b.awake(t, wake_at)
                    b.rf(wake_at, rf_end, 1 if rng.random() < 0.2 else 0)
                    b.awake(rf_end, after)
                    b.sleep(after, t + cycle)
                else:
                    b.awake(t, wake_at)
                    b.rf(wake_at, rf_end, 1 if rng.random() < 0.2 else 0)
                    b.awake(rf_end, t + cycle)
                t += cycle
            else:
                gap = rng.randint(3_000, 20_000)
                rf_len = rng.randint(30_000, 180_000)
                b.awake(t, t + gap)
                b.rf(t + gap, t + gap + rf_len, rf_len // 1500)
                t += gap + rf_len
    b.events.sort()
    return b, start, t


class Charge:
    """Cumulative charge Q(t) in mA*us of a piecewise-constant current given by steps."""

    def __init__(self, steps):
        steps = sorted(steps)
        self.t, self.q, self.i = [], [], []
        current, q, last = 0.0, 0.0, steps[0][0]
        for t, delta in steps:
            q += current * (t - last)
            current += delta
            last = t
            self.t.append(t); self.q.append(q); self.i.append(current)

    def at(self, t):
        k = bisect.bisect_right(self.t, t) - 1
        if k < 0:
            return 0.0
        return self.q[k] + self.i[k] * (t - self.t[k])


def pwr_lines(b, start, end, period_us=10_000_000):
    """PWR summary lines (board time of print, text) for the synthetic board, like power_trace's."""
    lines = []
    t0 = start
    while t0 + period_us <= end:
        t1 = t0 + period_us

        def overlap(spans):
            return sum(max(0, min(e, t1) - max(s, t0)) for s, e in spans)

        rf = overlap(b.rf_on)
        ls = overlap(b.ls)
        wakes = sum(t0 <= w < t1 for w in b.wakes)
        frames = [(t, a, lv) for t, a, lv in b.tx if t0 <= t < t1]
        air = sum(a for _, a, _ in frames)
        levels = {}
        for _, a, lv in frames:
            n, us = levels.get(lv, (0, 0))
            levels[lv] = (n + 1, us + a)
        txp = ",".join(f"{lv}:{n}/{us}" for lv, (n, us) in sorted(levels.items())) or "-"
        ls_n = sum(t0 <= s < t1 for s, _ in b.ls)
        lines.append((t1, f"PWR t_ms={t1 // 1000} win_ms={period_us // 1000} rf_on_ms={rf // 1000} rf_now=0 "
                          f"phy_en={wakes}/0us phy_dis={wakes} wake={wakes}/{wakes * 150}us close={wakes} "
                          f"cal=p0,n0,f0/0us ls={ls_n}/{ls // 1000}ms tbtt=0 bcn=0 nullf=0 gosleep=0 pmsleep=0 "
                          f"wakeup=0 wakedone=0 model_mJ=0.00 model=nominal-v0 tx={len(frames)}/{len(frames)} "
                          f"txb=0 txair_us={air} txgain=0 tpw=100 txp={txp} tpt=- txr=- txok=0 ackto=0 txerr=0 "
                          f"rtserr=0 ctsto=0"))
        t0 = t1
    return lines


def dump_lines(b, start, end, period_us=500_000, ring=1024):
    """PWREV dumps every period: (board time of print, [lines])."""
    out = []
    k = 0
    t = start + period_us
    while t <= end:
        batch = []
        while k < len(b.events) and b.events[k][0] < t:
            batch.append(b.events[k])
            k += 1
        lost = max(0, len(batch) - ring)
        batch = batch[lost:]
        lines = [f"PWREV dump n={len(batch)} overwritten={lost}"]
        lines += [f"PWREV {ev_t % (1 << 32)} {name} {arg}" for ev_t, name, arg in batch]
        out.append((t, lines))
        t += period_us
    return out


def generate(out, seed=1, scale=1.0, light_sleep=True, truth=None, clock=None, instrument=None):
    rng = random.Random(seed)
    truth = dict(truth or TRUTH)
    clock = dict(clock or CLOCK)
    instrument = dict(instrument or INSTRUMENT)
    b, start, end = build_board(rng, truth, scale, light_sleep)
    charge = Charge(b.steps)
    a, d = clock["offset_s"], clock["drift_ppm"] * 1e-6

    def host(board_us):
        return a + (1 + d) * board_us / 1e6

    # serial log: PWR lines and dumps, each line delayed by its UART time plus USB latency
    printed = [(t, [line]) for t, line in pwr_lines(b, start, end)] + dump_lines(b, start, end)
    printed.sort(key=lambda x: x[0])
    serial = []
    busy_until = 0.0
    for t_board, lines in printed:
        h = max(host(t_board), busy_until)
        for line in lines:
            h += (len(line) + 1) * 10 / BAUD
            # USB-serial latency, but a serial port never reorders lines
            arrival = max(h + rng.uniform(0.0005, 0.004), serial[-1][0] if serial else 0.0)
            serial.append((arrival, line))
        busy_until = h
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "serial.log", "w") as f:
        for h, line in serial:
            f.write(f"{h:.6f} {line}\n")
    # current samples
    conv, period = instrument["conversion_us"], instrument["period_us"]
    with open(out / "current.csv", "w") as f:
        f.write(f"# instrument: synthetic-ina219\n# conversion_us: {conv}\n# baud: {BAUD}\n")
        f.write("t_host_s,current_mA,bus_V\n")
        tb = start + conv
        while tb < end:
            mean = (charge.at(tb) - charge.at(tb - conv)) / conv
            value = mean + rng.gauss(0, instrument["noise_mA"])
            value = round(value / instrument["lsb_mA"]) * instrument["lsb_mA"]
            f.write(f"{host(tb):.6f},{value:.1f},{truth['voltage_V'] + rng.gauss(0, 0.004):.3f}\n")
            tb += period + rng.randint(-instrument["jitter_us"], instrument["jitter_us"])
    (out / "truth.json").write_text(json.dumps({"coefficients": truth, "clock": clock, "instrument": instrument,
                                                "board_span_us": [start, end], "light_sleep": light_sleep,
                                                "seed": seed}, indent=1) + "\n")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--seconds-scale", type=float, default=1.0, help="scale every phase's length")
    parser.add_argument("--no-light-sleep", action="store_true")
    args = parser.parse_args()
    print(generate(args.out, args.seed, args.seconds_scale, not args.no_light_sleep))


if __name__ == "__main__":
    main()
