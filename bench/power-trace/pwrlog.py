# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Parse power_trace output: PWR summary lines and PWREV event dumps, optionally host-timestamped.

A serial log line is either `PWR ...` / `PWREV ...` / anything, or the same prefixed with a host
timestamp in seconds (`12.345678 PWR ...`, as referee_capture.py and the mesh driver write).

Board time is esp_timer microseconds. PWR lines carry it in milliseconds as 64-bit `t_ms`; PWREV
events carry the low 32 bits in microseconds, which wrap every 71.6 minutes. Each event is
unwrapped to the 64-bit value closest to the board time of the PWR line that preceded its dump
(or to the previous event).

power_trace_dump_events() prints the ring's surviving events and clears it, so with periodic dumps
the stream is continuous unless a dump reports overwritten > 0. coverage() returns the board-time
spans the events describe completely.
"""
import re
from dataclasses import dataclass, field

WRAP = 1 << 32
_TS = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s+(.*)$")
_KV = re.compile(r"(\w+)=(\S+)")


@dataclass
class PwrWindow:
    t_ms: int                 # board time at the end of the window
    win_ms: int
    fields: dict
    host_s: float = None      # host receive time of the line, if the log is timestamped
    line_len: int = 0

    def num(self, key, default=0.0):
        """The first number of a field: rf_on_ms=983 -> 983, wake=54/8561us -> 54."""
        value = self.fields.get(key)
        if value is None:
            return default
        m = re.match(r"-?\d+(?:\.\d+)?", value)
        return float(m.group(0)) if m else default

    def second(self, key, default=0.0):
        """The number after '/': wake=54/8561us -> 8561, ls=3/120ms -> 120."""
        value = self.fields.get(key, "")
        m = re.match(r"[^/]*/(-?\d+(?:\.\d+)?)", value)
        return float(m.group(1)) if m else default


@dataclass
class Event:
    t_us: int                 # unwrapped board time
    name: str
    arg: int


@dataclass
class Dump:
    events: list
    overwritten: int
    anchor_us: int            # board time of the PWR line before the dump (unwrap anchor)
    host_s: float = None


@dataclass
class PowerLog:
    windows: list = field(default_factory=list)
    dumps: list = field(default_factory=list)
    other: list = field(default_factory=list)   # (host_s, line) of everything else

    @property
    def events(self):
        out = [e for d in self.dumps for e in d.events]
        out.sort(key=lambda e: e.t_us)
        return out

    def coverage(self):
        """Board-time spans [start_us, end_us] fully described by the event stream.

        A dump with overwritten == 0 continues the previous dump's span; one with overwritten > 0
        starts a new span at its own first event (the events before it were lost)."""
        spans = []
        for d in self.dumps:
            if not d.events:
                continue
            first, last = d.events[0].t_us, d.events[-1].t_us
            if spans and d.overwritten == 0:
                spans[-1][1] = max(spans[-1][1], last)
            else:
                spans.append([first, last])
        return [tuple(s) for s in spans if s[1] > s[0]]


def split_timestamp(line):
    m = _TS.match(line)
    if m and not line.lstrip().startswith(("PWR", "PWREV", "APP")):
        return float(m.group(1)), m.group(2)
    return None, line.strip()


def unwrap(raw, anchor_us):
    """The value raw + k * 2^32 closest to anchor_us."""
    base = anchor_us - (anchor_us % WRAP)
    best = None
    for k in (-1, 0, 1):
        candidate = base + k * WRAP + raw
        if best is None or abs(candidate - anchor_us) < abs(best - anchor_us):
            best = candidate
    return best


def parse(lines):
    """Parse an iterable of serial log lines (str) into a PowerLog."""
    log = PowerLog()
    anchor_us = 0
    current = None
    for raw_line in lines:
        host_s, line = split_timestamp(raw_line.rstrip("\n"))
        if line.startswith("PWREV dump"):
            kv = dict(_KV.findall(line))
            current = Dump(events=[], overwritten=int(kv.get("overwritten", 0)), anchor_us=anchor_us,
                           host_s=host_s)
            log.dumps.append(current)
            continue
        if line.startswith("PWREV "):
            parts = line.split()
            if len(parts) >= 4 and current is not None:
                try:
                    raw, name, arg = int(parts[1]), parts[2], int(parts[3])
                except ValueError:
                    continue
                t = unwrap(raw, current.events[-1].t_us if current.events else current.anchor_us)
                current.events.append(Event(t, name, arg))
            continue
        if current is not None:
            current.events.sort(key=lambda e: e.t_us)
            current = None
        if line.startswith("PWR "):
            fields = dict(_KV.findall(line))
            try:
                w = PwrWindow(int(fields["t_ms"]), int(fields["win_ms"]), fields, host_s, len(line) + 1)
            except (KeyError, ValueError):
                continue
            log.windows.append(w)
            anchor_us = w.t_ms * 1000
            continue
        log.other.append((host_s, line))
    if current is not None:
        current.events.sort(key=lambda e: e.t_us)
    return log


def parse_file(path):
    with open(path, errors="replace") as stream:
        return parse(stream)
