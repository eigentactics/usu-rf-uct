#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fit power_trace's energy model to a measured current trace (the power referee's calibration).

    python3 -B bench/power-trace/calibrate.py --serial SERIAL.log --current CURRENT.csv \\
        --out MODEL.json [--header power_model.h] [--bin-ms 20] [--report REPORT.json]

Inputs:
- SERIAL.log: the board's console with host timestamps (`<host_s> <line>`, as referee_capture.py
  writes), carrying PWR lines and periodic PWREV dumps (ps-station built with CONFIG_APP_PWREV_DUMP_MS,
  and CONFIG_APP_PWR_TX_EVENTS for TX). The board must log events continuously: dumps that report
  overwritten > 0 leave gaps, which are excluded.
- CURRENT.csv: `t_host_s,current_mA[,bus_V]` samples on the same host clock, with optional
  `# key: value` header lines (conversion_us: the instrument's averaging window; baud: the console's).

Steps:
1. Clock alignment, host = a + (1 + d) * board.
   - Coarse: the PWR lines' board time (t_ms) against their host receive time, minus each line's
     UART time. The lower envelope gives the offset; a linear fit gives the drift.
   - Fine: match RF-on and light-sleep edges in the event stream to steps in the current, then
     fit offset and drift robustly.
   The report gives the edge residual RMS: how well the two clocks agree.
2. Bins: host-time bins (default 20 ms) inside both the events' coverage and the current trace.
   - Measured charge: from the samples, each centered on its conversion window.
   - Regressors: time in each state (RF on, light sleep, rest), the wake count, and TX airtime
     per target-power level, from the event stream.
3. Least squares: y = sum_k c_k x_k.
   - A coefficient is "not identifiable" when its state never occurs in the data, or is (almost)
     a linear combination of the others. It is left out of the fit and written as null.
   - 95% intervals come from the normal-theory covariance and from a block bootstrap. Neighbouring
     bins are correlated, so prefer the bootstrap interval.
4. Controls:
   - "shuffled": bins' regressors permuted;
   - "misaligned": events shifted by --control-shift-ms.
   Both must fit clearly worse than the real alignment, or the result is flagged.
5. Window check: the fitted model applied to each PWR line's aggregates (what score.py does)
   against the energy measured over that window.

Outputs:
- MODEL.json: the coefficients file model.py and score.py read, plus fit, alignment and
  provenance details;
- optionally, a C header that power_trace compiles in (power_model.h in the component's include
  directory).
"""
import argparse
import bisect
import hashlib
import json
import math
import random
import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as pt_model  # noqa: E402
import pwrlog  # noqa: E402

try:                                   # optional: speeds up the bootstrap and the correlation fallback
    import numpy as np
except ImportError:                    # pragma: no cover
    np = None


# ---- inputs ---------------------------------------------------------------------------------

class Current:
    def __init__(self, t, i, v, meta):
        self.t, self.i, self.v, self.meta = t, i, v, meta
        self.conv_s = float(meta.get("conversion_us", 0)) / 1e6
        # each sample is the mean over [t - conv, t]: centre it, and let it stand for the interval
        # between the midpoints to its neighbours
        c = [x - self.conv_s / 2 for x in t]
        self.c = c
        edges = [c[0] - (c[1] - c[0]) / 2] + [(c[k] + c[k + 1]) / 2 for k in range(len(c) - 1)] \
            + [c[-1] + (c[-1] - c[-2]) / 2]
        self.edges = edges
        cum = [0.0]
        for k in range(len(i)):
            cum.append(cum[-1] + i[k] * (edges[k + 1] - edges[k]))
        self.cum = cum
        diffs = sorted(abs(i[k + 1] - i[k]) for k in range(len(i) - 1))
        self.noise = 1.4826 * diffs[len(diffs) // 2] / math.sqrt(2) if diffs else 0.0

    @property
    def span(self):
        return self.edges[0], self.edges[-1]

    def charge(self, h0, h1):
        """Integral of the current over [h0, h1] in mA*s."""
        return self._cum_at(h1) - self._cum_at(h0)

    def _cum_at(self, h):
        k = bisect.bisect_right(self.edges, h) - 1
        k = min(max(k, 0), len(self.i) - 1)
        return self.cum[k] + self.i[k] * (h - self.edges[k])

    def mean_voltage(self):
        values = [x for x in self.v if x is not None]
        return statistics.fmean(values) if values else None


def read_current(path):
    meta, t, i, v = {}, [], [], []
    with open(path) as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                key, _, value = line[1:].partition(":")
                meta[key.strip()] = value.strip()
                continue
            if line[0].isalpha():
                continue                              # header row
            parts = line.split(",")
            t.append(float(parts[0]))
            i.append(float(parts[1]))
            v.append(float(parts[2]) if len(parts) > 2 and parts[2] else None)
    if len(t) < 100:
        raise SystemExit(f"{path}: only {len(t)} samples")
    return Current(t, i, v, meta)


# ---- board state from events ----------------------------------------------------------------

class States:
    """RF-on and light-sleep intervals, wakes and TX frames in board microseconds."""

    def __init__(self, log):
        self.spans = log.coverage()
        self.rf, self.ls, self.wakes, self.tx = [], [], [], []
        self.levels = set()
        level = None
        # esp_phy_enable/disable are per modem (each enables at most once), so track the set of
        # active modems: a lost event heals at that modem's next transition instead of leaving a
        # reference count stuck
        active, rf_since, ls_since = set(), None, None
        spans = self.spans
        span = 0

        def close_open(at):
            if active:
                self.rf.append((rf_since, at))
            if ls_since is not None:
                self.ls.append((ls_since, at))

        for e in log.events:
            # an RF-on or sleep period still open at the end of a coverage span is closed there
            # (and reopened at the next span's start), so its time is not lost from the bins
            while span < len(spans) and e.t_us > spans[span][1]:
                close_open(spans[span][1])
                span += 1
                if span < len(spans):
                    rf_since = spans[span][0] if active else rf_since
                    ls_since = spans[span][0] if ls_since is not None else None
            if e.name == "phy_en_in":
                if not active:
                    rf_since = e.t_us
                active.add(e.arg)
            elif e.name == "phy_dis_out" and e.arg in active:
                active.discard(e.arg)
                if not active:
                    self.rf.append((rf_since, e.t_us))
            elif e.name == "ls_in":
                ls_since = e.t_us
            elif e.name == "ls_out" and ls_since is not None:
                self.ls.append((ls_since, e.t_us))
                ls_since = None
            elif e.name == "wake_in":
                self.wakes.append(e.t_us)
            elif e.name == "tx_gain":
                level = e.arg & 0xff
            elif e.name == "tx":
                self.tx.append((e.t_us, (e.arg & 1023) * 8, level))
                self.levels.add(level)
        if spans:
            close_open(spans[-1][1])
        self.has_tx = bool(self.tx)


class Clock:
    def __init__(self, offset_s, rate):
        self.a, self.r = offset_s, rate       # host = a + r * board_s

    def host(self, board_us):
        return self.a + self.r * board_us / 1e6

    def board(self, host_s):
        return (host_s - self.a) / self.r * 1e6

    def shifted(self, seconds):
        return Clock(self.a + seconds, self.r)

    def describe(self):
        return {"offset_s": round(self.a, 7), "drift_ppm": round((self.r - 1) * 1e6, 3)}


# ---- alignment --------------------------------------------------------------------------------

def linfit(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx if sxx > 0 else 0.0
    return my - slope * mx, slope


def coarse_clock(log, baud):
    rows = [(w.t_ms / 1000, w.host_s - w.line_len * 10 / baud) for w in log.windows if w.host_s is not None]
    if not rows:
        return None, {"method": "none", "lines": 0}
    x, y = [r[0] for r in rows], [r[1] for r in rows]
    if len(rows) >= 2:
        _, slope = linfit(x, y)
    else:
        slope = 1.0
    # the lower envelope: serial latency is never negative
    offset = min(b - slope * a for a, b in rows)
    return Clock(offset, slope), {"method": "pwr-lines", "lines": len(rows), "drift_ppm": round((slope - 1) * 1e6, 2)}


def correlation_clock(states, current, search_s, guess_s=0.0, step_s=0.005):
    """Fallback without host-timestamped PWR lines: cross-correlate an RF-on indicator with the
    current (needs numpy)."""
    if np is None:
        raise SystemExit("no host timestamps on PWR lines and no numpy for the correlation fallback: "
                         "pass --offset-guess within a few ms, or log the console with referee_capture.py")
    b0 = min(s for s, _ in states.rf) / 1e6
    b1 = max(e for _, e in states.rf) / 1e6
    n = int((b1 - b0) / step_s) + 1
    ind = np.zeros(n)
    for s, e in states.rf:
        ind[int((s / 1e6 - b0) / step_s):int((e / 1e6 - b0) / step_s) + 1] = 1.0
    t = np.array(current.c)
    i = np.array(current.i)
    grid = np.arange(t[0], t[-1], step_s)
    meas = np.interp(grid, t, i)
    meas -= meas.mean()
    ind -= ind.mean()
    best = None
    for k in range(int(2 * search_s / step_s) + 1):
        offset = guess_s - search_s + k * step_s
        start = int(round((b0 + offset - grid[0]) / step_s))
        if start < 0 or start + n > len(meas):
            continue
        score = float(np.dot(ind, meas[start:start + n]))
        if best is None or score > best[0]:
            best = (score, offset)
    if best is None:
        raise SystemExit("correlation search found no overlap; check --offset-guess")
    return Clock(best[1], 1.0), {"method": "correlation", "offset_s": best[1]}


def edges(states):
    out = [(s, +1) for s, _ in states.rf] + [(e, -1) for _, e in states.rf]
    out += [(s, -1) for s, _ in states.ls] + [(e, +1) for _, e in states.ls]
    out.sort()
    return out


def fine_clock(states, current, clock, search_ms=8.0, k=2):
    """Match board edges to current steps; robust fit of offset and drift corrections."""
    all_edges = edges(states)
    period = (current.t[-1] - current.t[0]) / (len(current.t) - 1)
    guard_us = (2 * k + 2) * period * 1e6
    threshold = max(6 * current.noise, 3.0)
    t, i = current.t, current.i
    deltas, xs = [], []
    for n, (b, sign) in enumerate(all_edges):
        prev_gap = b - all_edges[n - 1][0] if n else float("inf")
        next_gap = all_edges[n + 1][0] - b if n + 1 < len(all_edges) else float("inf")
        if min(prev_gap, next_gap) < guard_us:
            continue
        h = clock.host(b)
        lo = bisect.bisect_left(t, h - search_ms / 1000)
        hi = bisect.bisect_right(t, h + search_ms / 1000)
        if lo < k or hi + k > len(t):
            continue
        best, best_j = 0.0, None
        for j in range(max(lo, k), min(hi, len(t) - k)):
            step = sign * (sum(i[j:j + k]) - sum(i[j - k:j])) / k
            if step > best:
                best, best_j = step, j
        if best_j is None or best < threshold:
            continue
        before = sum(i[best_j - k:best_j]) / k
        after = sum(i[best_j:best_j + k]) / k
        mid = (before + after) / 2
        # half-level crossing between consecutive samples near the step
        crossing = None
        for m in range(best_j - 1, best_j + 2):
            if 0 < m < len(t) and (i[m - 1] - mid) * (i[m] - mid) <= 0 and i[m] != i[m - 1]:
                crossing = t[m - 1] + (mid - i[m - 1]) / (i[m] - i[m - 1]) * (t[m] - t[m - 1])
                break
        if crossing is None:
            continue
        deltas.append(crossing - current.conv_s / 2 - h)
        xs.append(b / 1e6)
    if len(deltas) < 10:
        return clock, {"edges_used": len(deltas), "edges_candidates": len(all_edges),
                       "note": "too few clean edges: coarse alignment only"}
    keep = list(range(len(deltas)))
    for _ in range(4):
        c0, c1 = linfit([xs[j] for j in keep], [deltas[j] for j in keep])
        resid = [deltas[j] - (c0 + c1 * xs[j]) for j in range(len(deltas))]
        mad = statistics.median(abs(resid[j]) for j in keep) * 1.4826 or 1e-6
        keep = [j for j in range(len(deltas)) if abs(resid[j]) <= 4 * mad]
    c0, c1 = linfit([xs[j] for j in keep], [deltas[j] for j in keep])
    resid = [deltas[j] - (c0 + c1 * xs[j]) for j in keep]
    rms = math.sqrt(sum(r * r for r in resid) / len(resid))
    new = Clock(clock.a + c0, clock.r + c1)
    return new, {"edges_used": len(keep), "edges_rejected": len(deltas) - len(keep),
                 "edges_candidates": len(all_edges), "residual_rms_us": round(rms * 1e6, 1),
                 "offset_stderr_us": round(rms / math.sqrt(len(keep)) * 1e6, 2),
                 "correction_ms": round(c0 * 1000, 3), "drift_correction_ppm": round(c1 * 1e6, 3)}


def refine_offset(states, current, clock, bin_s, per_level, edge_rms_us, steps=33):
    """Last step: the offset that minimises the fit's residual, searched over +-2 edge-RMS (at
    least +-200 us) around the edge fit. Edge matching is limited by the sample period; the
    residual uses every bin."""
    half = max(2 * (edge_rms_us or 100), 200) / 1e6
    best = None
    for n in range(steps):
        shift = -half + 2 * half * n / (steps - 1)
        names, X, y, _ = design(states, current, clock.shifted(shift), bin_s, per_level)
        kept, _ = gram_schmidt(X, names)
        if np is not None:
            A = np.array([[row[j] for j in kept] for row in X])
            _, rss, *_ = np.linalg.lstsq(A, np.array(y), rcond=None)
            rss = float(rss[0]) if len(rss) else float("nan")
        else:
            _, _, resid = solve(X, y, kept)
            rss = sum(e * e for e in resid)
        if best is None or rss < best[0]:
            best = (rss, shift)
    edge = best[1] in (-half, half)
    return clock.shifted(best[1]), {"shift_us": round(best[1] * 1e6, 1), "searched_us": round(half * 1e6),
                                    "at_search_edge": edge}


# ---- bins and regressors ----------------------------------------------------------------------

def design(states, current, clock, bin_s, per_level):
    h_lo, h_hi = current.span
    bins = {}
    for s, e in states.spans:
        a, b = max(clock.host(s), h_lo), min(clock.host(e), h_hi)
        k0, k1 = math.ceil((a - h_lo) / bin_s), math.floor((b - h_lo) / bin_s)
        for k in range(k0, k1):
            bins[k] = {"rf": 0.0, "ls": 0.0, "wake": 0.0, "tx": {}}
    if not bins:
        raise SystemExit("no bin lies inside both the event coverage and the current trace")

    def spread(h0, h1, key, level=None):
        k = math.floor((h0 - h_lo) / bin_s)
        while True:
            b0 = h_lo + k * bin_s
            b1 = b0 + bin_s
            if b0 >= h1:
                break
            overlap = min(h1, b1) - max(h0, b0)
            row = bins.get(k)
            if overlap > 0 and row is not None:
                if key == "tx":
                    row["tx"][level] = row["tx"].get(level, 0.0) + overlap
                else:
                    row[key] += overlap
            k += 1

    for s, e in states.rf:
        spread(clock.host(s), clock.host(e), "rf")
    for s, e in states.ls:
        spread(clock.host(s), clock.host(e), "ls")
    for w in states.wakes:
        row = bins.get(math.floor((clock.host(w) - h_lo) / bin_s))
        if row is not None:
            row["wake"] += 1
    for t0, air, level in states.tx:
        spread(clock.host(t0), clock.host(t0 + air), "tx", level if per_level else None)
    levels = sorted({lv for row in bins.values() for lv in row["tx"]}, key=lambda x: (x is None, x))
    names = ["i_rf_mA", "i_cpu_mA", "i_ls_mA", "q_wake_uC"]
    names += [f"i_tx_mA@{lv}" if lv is not None else "i_tx_mA" for lv in levels]
    X, y, keys = [], [], sorted(bins)
    for k in keys:
        row = bins[k]
        b0 = h_lo + k * bin_s
        rest = max(bin_s - row["rf"] - row["ls"], 0.0)
        X.append([row["rf"], rest, row["ls"], row["wake"] / 1000] + [row["tx"].get(lv, 0.0) for lv in levels])
        y.append(current.charge(b0, b0 + bin_s))
    return names, X, y, keys


# ---- least squares ----------------------------------------------------------------------------

def gram_schmidt(X, names, tol=1e-6):
    """Modified Gram-Schmidt with column dropping: (kept indices, dropped {name: reason})."""
    n = len(X)
    cols = [[X[r][j] for r in range(n)] for j in range(len(names))]
    basis, kept, dropped = [], [], {}
    for j, col in enumerate(cols):
        norm2 = sum(v * v for v in col)
        if norm2 == 0:
            dropped[names[j]] = "state never occurs in the data"
            continue
        v = col[:]
        for q in basis:
            dot = sum(a * b for a, b in zip(q, v))
            v = [a - dot * b for a, b in zip(v, q)]
        resid2 = sum(a * a for a in v)
        if resid2 < tol * norm2:
            dropped[names[j]] = f"collinear with the other states (independent part {resid2 / norm2:.1e})"
            continue
        r = math.sqrt(resid2)
        basis.append([a / r for a in v])
        kept.append(j)
    return kept, dropped


def solve(X, y, cols):
    """OLS on the given columns: (coefficients, covariance, residuals)."""
    p = len(cols)
    A = [[sum(X[r][cols[a]] * X[r][cols[b]] for r in range(len(X))) for b in range(p)] for a in range(p)]
    rhs = [sum(X[r][cols[a]] * y[r] for r in range(len(X))) for a in range(p)]
    inv = invert(A)
    beta = [sum(inv[a][b] * rhs[b] for b in range(p)) for a in range(p)]
    resid = [y[r] - sum(beta[a] * X[r][cols[a]] for a in range(p)) for r in range(len(X))]
    dof = max(len(X) - p, 1)
    s2 = sum(e * e for e in resid) / dof
    cov = [[s2 * inv[a][b] for b in range(p)] for a in range(p)]
    return beta, cov, resid


def invert(A):
    n = len(A)
    M = [row[:] + [float(i == j) for j in range(n)] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        pivot = M[c][c]
        if pivot == 0:
            raise ArithmeticError("singular normal matrix")
        M[c] = [v / pivot for v in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def r_squared(y, resid):
    my = sum(y) / len(y)
    tss = sum((v - my) ** 2 for v in y)
    return 1 - sum(e * e for e in resid) / tss if tss > 0 else float("nan")


def bootstrap(X, y, cols, block, reps, seed=7):
    rng = random.Random(seed)
    n = len(X)
    starts = list(range(0, max(n - block, 1)))
    out, skipped = [], 0
    if np is not None:
        Xa, ya = np.array([[row[c] for c in cols] for row in X]), np.array(y)
    for _ in range(reps):
        idx = []
        while len(idx) < n:
            s = rng.choice(starts)
            idx.extend(range(s, min(s + block, n)))
        idx = idx[:n]
        # a resample can miss a state entirely (short runs): skip it rather than keep a
        # meaningless minimum-norm or singular solution
        if np is not None:
            sub = Xa[idx]
            if np.linalg.matrix_rank(sub) < len(cols):
                skipped += 1
                continue
            beta, *_ = np.linalg.lstsq(sub, ya[idx], rcond=None)
            out.append(list(beta))
        else:
            try:
                beta, _, _ = solve([X[k] for k in idx], [y[k] for k in idx], cols)
            except ArithmeticError:
                skipped += 1
                continue
            out.append(beta)
    bootstrap.skipped = skipped
    return out




# ---- main -------------------------------------------------------------------------------------

def fit(log, current, baud, bin_ms=20.0, per_level=True, reps=100, control_shift_ms=37.0,
        offset_guess=None, search_s=5.0, seed=7):
    states = States(log)
    if not states.spans:
        raise SystemExit("no PWREV event coverage: build ps-station with CONFIG_APP_PWREV_DUMP_MS")
    coarse, coarse_info = coarse_clock(log, baud)
    if coarse is None:
        coarse, coarse_info = correlation_clock(states, current, search_s, offset_guess or 0.0)
    clock, fine_info = fine_clock(states, current, coarse)
    bin_s = bin_ms / 1000
    clock, refine_info = refine_offset(states, current, clock, bin_s, per_level and len(states.levels) > 1,
                                       fine_info.get("residual_rms_us"))
    fine_info["refine"] = refine_info
    names, X, y, keys = design(states, current, clock, bin_s, per_level and len(states.levels) > 1)
    kept, dropped = gram_schmidt(X, names)
    beta, cov, resid = solve(X, y, kept)
    r2 = r_squared(y, resid)
    block = max(int(2.0 / bin_s), 10)          # ~2 s blocks
    boot = bootstrap(X, y, kept, block, reps, seed) if reps else []
    coefficients, ci_normal, ci_boot = {}, {}, {}
    for name in names:
        coefficients[name] = None
    for a, j in enumerate(kept):
        name = names[j]
        coefficients[name] = round(beta[a], 4)
        half = 1.96 * math.sqrt(max(cov[a][a], 0.0))
        ci_normal[name] = [round(beta[a] - half, 4), round(beta[a] + half, 4)]
        if boot:
            values = sorted(b[a] for b in boot)
            ci_boot[name] = [round(values[int(0.025 * (len(values) - 1))], 4),
                             round(values[int(0.975 * (len(values) - 1))], 4)]
    # alignment sensitivity: the bootstrap only sees noise. Refit with the clock shifted by the
    # alignment uncertainty either way and widen each interval by how far the coefficient moves.
    sens_us = max(100.0, 2 * (fine_info.get("offset_stderr_us") or 0))
    moved = {}
    for sign in (-1, 1):
        names_s, X_s, y_s, _ = design(states, current, clock.shifted(sign * sens_us / 1e6), bin_s,
                                      per_level and len(states.levels) > 1)
        cols_s = [names_s.index(names[j]) for j in kept if names[j] in names_s]
        if len(cols_s) == len(kept):
            beta_s, _, _ = solve(X_s, y_s, cols_s)
            for a, j in enumerate(kept):
                moved[names[j]] = max(moved.get(names[j], 0.0), abs(beta_s[a] - beta[a]))
    ci = {}
    for name, (lo, hi) in (ci_boot or ci_normal).items():
        ci[name] = [round(lo - moved.get(name, 0.0), 4), round(hi + moved.get(name, 0.0), 4)]
    poorly = [n for n in coefficients if coefficients[n] is not None and n in ci
              and (ci[n][1] - ci[n][0]) > abs(coefficients[n])]
    # controls
    rng = random.Random(seed)
    order = list(range(len(X)))
    rng.shuffle(order)
    _, _, resid_shuffled = solve([X[k] for k in order], y, kept)
    names_m, X_m, y_m, _ = design(states, current, clock.shifted(control_shift_ms / 1000), bin_s,
                                  per_level and len(states.levels) > 1)
    kept_m = [j for j, n in enumerate(names_m) if n in {names[k] for k in kept}]
    _, _, resid_mis = solve(X_m, y_m, kept_m)
    rss = sum(e * e for e in resid)
    controls = {
        "r2": round(r2, 5),
        "shuffled_r2": round(r_squared(y, resid_shuffled), 5),
        "misaligned_r2": round(r_squared(y_m, resid_mis), 5),
        "misaligned_shift_ms": control_shift_ms,
        "shuffled_rss_ratio": round(sum(e * e for e in resid_shuffled) / rss, 2),
        "misaligned_rss_ratio": round(sum(e * e for e in resid_mis) / rss, 2),
    }
    controls["clearly_worse"] = controls["shuffled_rss_ratio"] > 2 and controls["misaligned_rss_ratio"] > 1.5
    voltage = current.mean_voltage()
    period_us = (current.t[-1] - current.t[0]) / (len(current.t) - 1) * 1e6
    rms = fine_info.get("residual_rms_us")
    problems = []
    if rms is None:
        problems.append("no edge alignment (too few clean edges)")
    elif rms > 3 * period_us + current.conv_s * 1e6:
        problems.append(f"edge residual {rms} us RMS exceeds 3 sample periods ({round(3 * period_us)} us)")
    if fine_info.get("refine", {}).get("at_search_edge"):
        problems.append("the residual-minimising offset hit the edge of its search range")
    if not controls["clearly_worse"]:
        problems.append("controls do not fit clearly worse")
    alignment_ok = not problems
    return {
        "alignment_ok": alignment_ok, "alignment_problems": problems,
        "states": states, "clock": clock, "names": names, "coefficients": coefficients,
        "dropped": dropped, "poorly_determined": poorly, "ci95_normal": ci_normal, "ci95_bootstrap": ci_boot,
        "ci95": ci, "alignment_sensitivity": {"shift_us": sens_us, "coefficient_change": {k: round(v, 4) for k, v in moved.items()}},
        "fit": {"bins": len(X), "bin_ms": bin_ms, "r2": round(r2, 5),
                "residual_rms_mA": round(math.sqrt(rss / len(X)) / bin_s, 3),
                "noise_mA": round(current.noise, 3), "bootstrap_reps": len(boot), "bootstrap_skipped": getattr(bootstrap, "skipped", 0),
                "bootstrap_block_bins": block},
        "alignment": {"coarse": coarse_info, "fine": fine_info, "clock": clock.describe()},
        "controls": controls, "voltage_V": voltage,
    }


def window_check(log, current, result, coefficients_file):
    """Measured vs modeled energy per PWR window (the aggregates score.py uses)."""
    m = pt_model.Model(coefficients_file)
    clock = result["clock"]
    h_lo, h_hi = current.span
    spans = result["states"].spans
    rows = []
    for w in log.windows:
        b1, b0 = w.t_ms * 1000, (w.t_ms - w.win_ms) * 1000
        if not any(s <= b0 and b1 <= e for s, e in spans):
            continue
        h0, h1 = clock.host(b0), clock.host(b1)
        if h0 < h_lo or h1 > h_hi:
            continue
        measured = current.charge(h0, h1) * (result["voltage_V"] or m.voltage)
        modeled, _ = m.window_mJ(w)
        rows.append({"t_ms": w.t_ms, "measured_mJ": round(measured, 2), "modeled_mJ": round(modeled, 2),
                     "error_pct": round(100 * (modeled - measured) / measured, 2) if measured else None})
    errors = [abs(r["error_pct"]) for r in rows if r["error_pct"] is not None]
    return {"windows": rows, "mean_abs_error_pct": round(statistics.fmean(errors), 2) if errors else None}


def coefficients_file(result, model_id, sources):
    c = dict(result["coefficients"])
    levels = {k: v for k, v in c.items() if k.startswith("i_tx_mA@") and v is not None}
    if levels and c.get("i_tx_mA") is None:
        # a pooled value for windows without per-level airtime: airtime-weighted mean
        air = {}
        for _, a, lv in result["states"].tx:
            air[lv] = air.get(lv, 0) + a
        total = sum(air.get(int(k.split("@")[1]), 0) for k in levels)
        if total:
            c["i_tx_mA"] = round(sum(v * air.get(int(k.split("@")[1]), 0) for k, v in levels.items()) / total, 4)
    return {
        "model": model_id,
        "description": "fitted by bench/power-trace/calibrate.py",
        "voltage_V": round(result["voltage_V"], 4) if result["voltage_V"] else None,
        "coefficients": c,
        "not_identifiable": result["dropped"],
        "poorly_determined": result["poorly_determined"],
        "ci95": result["ci95"],
        "alignment_sensitivity": result["alignment_sensitivity"],
        "ci95_bootstrap": result["ci95_bootstrap"],
        "ci95_normal": result["ci95_normal"],
        "fit": result["fit"],
        "alignment": dict(result["alignment"], ok=result["alignment_ok"], problems=result["alignment_problems"]),
        "controls": result["controls"],
        "sources": sources,
    }


def header(data):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", data["model"]):
        raise SystemExit(f"model id {data['model']!r}: use letters, digits, '.', '_' and '-' only "
                         "(it is pasted into a printf format)")
    c = data["coefficients"]

    def flt(x):
        text = f"{float(x):.7g}"
        return (text if any(ch in text for ch in ".e") else text + ".0") + "f"

    def val(name):
        v = c.get(name)
        return flt(v) if v is not None else "0.0f"
    return "\n".join([
        f"/* Generated by bench/power-trace/calibrate.py; model {data['model']}. Do not edit. */",
        "#pragma once",
        f'#define PT_MODEL_ID "{data["model"]}"',
        f"#define PT_MODEL_V {flt(data['voltage_V'] or 3.3)}",
        f"#define PT_MODEL_I_RF_MA {val('i_rf_mA')}",
        f"#define PT_MODEL_I_CPU_MA {val('i_cpu_mA')}",
        f"#define PT_MODEL_I_LS_MA {val('i_ls_mA')}",
        f"#define PT_MODEL_Q_WAKE_UC {val('q_wake_uC')}",
        f"#define PT_MODEL_I_TX_MA {val('i_tx_mA')}",
        "",
    ])


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--current", required=True)
    parser.add_argument("--out", required=True, help="coefficients JSON to write")
    parser.add_argument("--header", help="also write a power_model.h for power_trace")
    parser.add_argument("--model-id", help="default fit-YYYYMMDD-<input hash>")
    parser.add_argument("--baud", type=int, help="console baud (default: current.csv's 'baud', else 115200)")
    parser.add_argument("--bin-ms", type=float, default=20.0)
    parser.add_argument("--pooled-tx", action="store_true", help="one TX coefficient for all power levels")
    parser.add_argument("--bootstrap", type=int, default=100, help="block-bootstrap replicates (0: off)")
    parser.add_argument("--control-shift-ms", type=float, default=37.0)
    parser.add_argument("--offset-guess", type=float, help="host - board seconds, if PWR lines lack host times")
    parser.add_argument("--report", help="also write the window check and details here")
    args = parser.parse_args()
    t0 = time.monotonic()
    log = pwrlog.parse_file(args.serial)
    current = read_current(args.current)
    baud = args.baud or int(current.meta.get("baud", 115200))
    result = fit(log, current, baud, args.bin_ms, not args.pooled_tx, args.bootstrap, args.control_shift_ms,
                 args.offset_guess)
    digest = hashlib.sha256((sha256(args.serial) + sha256(args.current)).encode()).hexdigest()[:8]
    model_id = args.model_id or f"fit-{time.strftime('%Y%m%d')}-{digest}"
    sources = {"serial": str(args.serial), "serial_sha256": sha256(args.serial),
               "current": str(args.current), "current_sha256": sha256(args.current),
               "instrument": current.meta}
    data = coefficients_file(result, model_id, sources)
    data["window_check"] = window_check(log, current, result, data)
    Path(args.out).write_text(json.dumps(data, indent=1) + "\n")
    if args.header:
        Path(args.header).write_text(header(data))
    if args.report:
        Path(args.report).write_text(json.dumps(data["window_check"], indent=1) + "\n")
    print(summary(data, time.monotonic() - t0))
    return 0 if data["alignment"]["ok"] else 2


def summary(data, seconds=None):
    lines = [f"model {data['model']}  V={data['voltage_V']}"]
    for name, value in data["coefficients"].items():
        ci = data["ci95"].get(name)
        why = data["not_identifiable"].get(name)
        lines.append(f"  {name:12s} {'not identifiable: ' + why if why else value}"
                     + (f"  95% [{ci[0]}, {ci[1]}]" if ci and not why else "")
                     + ("  (poorly determined)" if name in data["poorly_determined"] else ""))
    al = data["alignment"]
    lines.append(("ALIGNMENT FAILED: " + "; ".join(al["problems"])) if not al["ok"] else "alignment ok")
    lines.append(f"alignment: {al['coarse']['method']} + {al['fine'].get('edges_used')} edges, "
                 f"residual {al['fine'].get('residual_rms_us')} us RMS; clock {al['clock']}")
    f, c = data["fit"], data["controls"]
    lines.append(f"fit: {f['bins']} bins of {f['bin_ms']} ms, R2 {f['r2']}, residual {f['residual_rms_mA']} mA RMS "
                 f"(sample noise {f['noise_mA']} mA)")
    lines.append(f"controls: shuffled R2 {c['shuffled_r2']} (RSS x{c['shuffled_rss_ratio']}), misaligned "
                 f"{c['misaligned_shift_ms']} ms R2 {c['misaligned_r2']} (RSS x{c['misaligned_rss_ratio']}): "
                 + ("clearly worse" if c["clearly_worse"] else "NOT clearly worse: alignment unconfirmed"))
    wc = data.get("window_check", {})
    lines.append(f"PWR-window check: {len(wc.get('windows', []))} windows, mean |error| {wc.get('mean_abs_error_pct')}%")
    if seconds is not None:
        lines.append(f"({seconds:.1f} s)")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
