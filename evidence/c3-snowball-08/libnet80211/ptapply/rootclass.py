#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Union of the direct-call roots of a set of functions, by PROOF-started §C root class (pt-apply).

    python3 -B rootclass.py LSTDIR FUNCS.txt [--list]

Uses ../proofs2/cg.py's graph (direct calls + address-takers over the 17 pinned archives). Classes:
IPC (address taken in a function that calls ieee80211_ioctl/esp_wifi_ipc_internal), IEEETMR
(.data.g_timer_info), N80SLOT (net80211_funcs_init / net80211_softap_funcs_init), NOREF (no referrer),
ENTRY (named in FUNCS.txt's --entries file, if given) and BY:<taker> for every other address-taker.
Reports, per class, how many roots it has and (with --list) which."""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'proofs2'))
import cg  # noqa: E402
sys.path.pop(0)
d, fl = sys.argv[1], sys.argv[2]
funcs, calls, callsites, taken, refs = cg.load(d)
ipc = {f for f, cs in calls.items() if cs & {'ieee80211_ioctl', 'esp_wifi_ipc_internal'}}
names = [l.split()[0] for l in open(fl) if l.strip() and not l.startswith('#')]
seen, st = set(), list(names)
while st:
    f = st.pop()
    if f in seen: continue
    seen.add(f); st.extend(c for c, _, _ in callsites.get(f, ()))
out = collections.defaultdict(set)
for f in seen:
    callers = {c for c, _, _ in callsites.get(f, ())}
    t = taken.get(f, set())
    if callers and not t: continue
    if not t: out['NOREF'].add(f); continue
    for where, kind in t:
        if kind == 'code' and where in ipc: out['IPC'].add(f)
        elif kind == 'data' and 'g_timer_info' in where: out['IEEETMR'].add(f)
        elif kind == 'code' and where in ('net80211_funcs_init', 'net80211_softap_funcs_init'): out['N80SLOT'].add(f)
        else: out['BY:' + where.split(':')[-1]].add(f)
print('# %d functions, %d direct-call ancestors' % (len(names), len(seen)))
for k in sorted(out, key=lambda k: (k.startswith('BY:'), k)):
    print('%-50s %4d%s' % (k, len(out[k]), ('  ' + ' '.join(sorted(out[k]))) if '--list' in sys.argv else ''))
