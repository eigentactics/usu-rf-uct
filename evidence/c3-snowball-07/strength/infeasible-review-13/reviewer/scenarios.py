#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 13 (infeasible-review-13); shipped unchanged otherwise.
"""Drive the retail body (and the recalc writer) through concrete states.

Site keys: (address, direction-claimed-infeasible).
  0x18c taken, 0x190 taken, 0x262 taken, 0x282 taken, 0x286 taken, 0x2bc not-taken
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lstemu as E

D = os.path.dirname(os.path.abspath(__file__))
BODY = os.path.join(D, 'body-nr.lst')
RECALC = os.path.join(D, 'recalc-nr.lst')
SITES = {0x18c: True, 0x190: True, 0x262: True, 0x282: True, 0x286: True, 0x2bc: False}
M64 = (1 << 64) - 1


def body(state, now, overall=1, interval=1024):
    """state: dict of g_pm fields. Returns dict site->list of directions seen, and stores."""
    m = E.Mem()
    G = E.GPM
    m.wr(G + 289, state.get('b289', 2), 1)
    m.wr(G + 14, state.get('b14', 1), 1)
    m.wr(G + 396, state.get('b396', 0), 1)
    m.wr(G + 398, state.get('ival', 0), 2)
    m.wr64(G + 112, state['slice_end'] & M64)
    m.wr64(G + 408, state.get('istart', 0) & M64)
    m.wr64(G + 416, state.get('wstart', 0) & M64)
    m.wr64(G + 424, state['wtime'] & M64)
    m.wr64(G + 432, state.get('rest', 0) & M64)
    log = []
    osi = {
        400: lambda R, M: 1,                                   # coex_status_get
        264: lambda R, M: (now & 0xffffffff, now >> 32),       # esp_timer_get_time
        228: lambda R, M: log.append(('disarm', R['a0'] - G)),
        240: lambda R, M: log.append(('arm_us', R['a0'] - G, R['a1'])),
        408: lambda R, M: log.append(('coex_wifi_request', R['a0'], R['a2'])),
        440: lambda R, M: interval,
    }
    calls = {
        'pm_coex_schm_overall_period_get': lambda R, M: overall,
        'pm_wake_up': lambda R, M: None,
        'pm_wake_done': lambda R, M: None,
        'wifi_gpio_debug': lambda R, M: None,
    }
    br = E.run(BODY, m, osi, calls)
    seen = {}
    for a, c in br:
        if a in SITES:
            seen.setdefault(a, set()).add(c)
    return seen, log


def recalc(T, tsf, base96, overall, interval, curr, phase0):
    """Run retail pm_coex_recalculate_wifi_time_slice(T, flag=1); return stored slice_end, rest."""
    m = E.Mem()
    G = E.GPM
    m.wr(0x60035000, tsf & 0xffffffff, 4)
    m.wr64(G + 96, base96)
    m.wr(G + 14, 0, 1)
    m.wr(E.PHASE, phase0, 1)

    def umod(R, M):
        n = R['a0'] | (R['a1'] << 32)
        d = R['a2'] | (R['a3'] << 32)
        r = n % d
        return (r & 0xffffffff, r >> 32)
    osi = {
        400: lambda R, M: 1,
        440: lambda R, M: interval,
        444: lambda R, M: curr,
        472: lambda R, M: E.PHASE,
        228: lambda R, M: None,
        240: lambda R, M: None,
    }
    calls = {'pm_coex_schm_overall_period_get': lambda R, M: overall, '__umoddi3': umod,
             'wifi_log': lambda R, M: None}
    E.run(RECALC, m, osi, calls, regs_in={'a0': T & 0xffffffff, 'a1': T >> 32, 'a2': 1})
    return m.rd64(G + 112), m.rd64(G + 432)


def bad(seen):
    return sorted('%#x %s' % (a, 'taken' if c else 'not-taken') for a, cs in seen.items() for c in cs if c == SITES[a])


if __name__ == '__main__':
    random.seed(13)
    out = []
    # 1. In-invariant random states: (W) wtime<2^32 (actually writers give <= 65,535,000),
    #    (S) slice_end = now_w + d, now_w <= now, 0 <= d < 2^32, no wrap; (I) istart <= now; rest in (-2^32, 2^32)
    hits = {}
    cover = {}
    N = 20000
    for k in range(N):
        now = random.choice([random.randrange(1, 1 << 40), random.randrange(1, 1 << 33), random.randrange(1 << 50, 1 << 52)])
        nw = now - random.choice([0, random.randrange(0, 1 << 20), random.randrange(0, now + 1)])
        d = random.choice([random.randrange(0, 1 << 32), 50000, (1 << 32) - 1, random.randrange(0, 1 << 16)])
        st = dict(slice_end=nw + d,
                  wtime=random.choice([0, 0xffff, random.randrange(1, 65536) * 1000, random.randrange(0, 1 << 26)]),
                  istart=random.choice([0, now - random.randrange(0, now + 1), now]),
                  wstart=random.choice([0, now - random.randrange(0, now + 1)]),
                  rest=random.randrange(-(1 << 32) + 1, 1 << 32),
                  ival=random.choice([0, random.randrange(1, 65536)]),
                  b396=random.choice([0, 1]))
        seen, _ = body(st, now)
        for a, cs in seen.items():
            for c in cs:
                cover[(a, c)] = cover.get((a, c), 0) + 1
        for b in bad(seen):
            hits[b] = hits.get(b, 0) + 1
    out.append('random in-invariant states: %d; site directions exercised: %s' % (
        N, ', '.join('%#x:%s=%d' % (a, 'T' if c else 'N', n) for (a, c), n in sorted(cover.items()))))
    out.append('  claimed-infeasible directions hit: %s' % (hits or 'none'))

    # 2. Controls (mutations of writers)
    now = 5_000_000_000
    base = dict(wtime=100_000_000 // 2, istart=now - 1000, wstart=0, rest=10_000, ival=100, b396=0)
    ctl = [
        ('C1 slice_end writer stores now+2^32+50000 (breaks S)', dict(base, slice_end=now + (1 << 32) + 50000)),
        ('C2 window_time writer stores 2^32+5 (breaks W)', dict(base, slice_end=now + 1000, wtime=(1 << 32) + 5)),
        ('C3 window_time hi=1, .L354 path', dict(base, slice_end=now - 10, wtime=(1 << 32) + 5)),
        ('C4 interval_start = now+2^32 (breaks I)', dict(base, slice_end=now - 10, istart=now + (1 << 32))),
        ('C5 rest = 2^33 (breaks rest bound)', dict(base, slice_end=now - 10, rest=1 << 33)),
        ('C0 unmutated, same shape', dict(base, slice_end=now - 10)),
        ('C0 unmutated, slice_end ahead', dict(base, slice_end=now + 1000)),
    ]
    for name, st in ctl:
        seen, _ = body(st, now)
        out.append('%s -> claimed-infeasible directions hit: %s' % (name, bad(seen) or 'none'))

    # 3. Retail recalc writer with large peer-derived coex interval, early in uptime
    #    beacon interval 65535 TU -> pm_parse_beacon sets interval = (65535<<10)/100
    interval = (65535 << 10) // 100
    for (T, tsf, overall, curr, phase0) in [(8_000_000, 60_000_000, 1, 1, 50), (8_000_000, 3_000_000, 1, 1, 50),
                                             (30_000_000, 66_000_000, 1, 1, 30), (200_000_000, 66_000_000, 1, 1, 50)]:
        se, rest = recalc(T, tsf, 0, overall, interval, curr, phase0)
        wrapped = se > (1 << 63)
        line = 'recalc(T=%d, tsf=%d, interval=%d, overall=%d, curr=%d, phase0=%d): slice_end=%#x rest=%#x wrapped=%s' % (
            T, tsf, interval, overall, curr, phase0, se, rest, wrapped)
        out.append(line)
        # body afterwards (via pm_update_by_connectionless_status tail call): window registered, interval set
        later = T + 2_000_000
        st = dict(slice_end=se, wtime=20 * 1000, istart=later, wstart=0, rest=rest, ival=100, b396=0)
        seen, log = body(st, later, overall=overall, interval=interval)
        out.append('   -> body at now=%d: claimed-infeasible directions hit: %s' % (later, bad(seen) or 'none'))
    print('\n'.join(out))
