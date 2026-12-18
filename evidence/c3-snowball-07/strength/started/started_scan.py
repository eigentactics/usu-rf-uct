#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 snowball 07, package 3: call-graph facts behind "started (g_pm+14) is non-zero whenever
pm_coex_tbtt_process tests it".

Input: `objdump -dr --no-show-raw-insn` listings of every object of the pinned C3 archives (one
listing per archive), and `readelf -rW` of the same objects (for data relocations: function
pointers stored in tables).

Graph: an edge F -> G for every R_RISCV_CALL/CALL_PLT/JAL relocation naming G inside F ("direct
call", which includes tail calls through `auipc t1` + `jr t1`), and a separate "address taken"
relation for every R_RISCV_HI20 naming a function (code) or R_RISCV_32 naming a function (data
table). Indirect calls through tables (OS adapter, pp_wdev_funcs, net80211_funcs, ...) are not
edges; the report lists, for each set of functions it computes, the OS-adapter slots they load so
the indirect calls can be resolved by hand.

Reports (JSON):
  writers_reach   functions that directly reach pm_stop (direct-call ancestors), and for each
                  ancestor that nothing calls directly, who takes its address (code or data);
  setfn_callbacks every function whose address is taken in a function that loads OS-adapter slot
                  236 (_timer_setfn), and which of pm_stop / pm_off_channel / pm_start / pm_attach
                  it reaches by direct calls;
  window          the direct callees of pm_tbtt_process between 0x36 and 0x136 and of
                  pm_coex_tbtt_process before 0x11e, everything they reach, whether pm_stop /
                  pm_attach is among it, and the OS-adapter slots loaded in that set.

    python3 -B started_scan.py --listings A.dis B.dis ... --relocs A.rel B.rel ... --json OUT
"""
import argparse
import collections
import json
import re

FUNC = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
INSN = re.compile(r'^\s*([0-9a-f]+):\t(\S+)\t?([^#]*)')
RELOC = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\t([A-Za-z_.][\w.]*)')
RAW = re.compile(r'^\s*[0-9a-f]+:\t[0-9a-f]{4}(?:[0-9a-f]{4})?\s+\t')
TARGETS = ('pm_stop', 'pm_off_channel', 'pm_start', 'pm_attach', 'pm_on_channel', 'pm_disconnected_start')
IPC = ('ieee80211_ioctl', 'esp_wifi_ipc_internal')


def load(listings):
    calls = collections.defaultdict(list)      # caller -> [(offset, callee)]
    addr_code = collections.defaultdict(set)   # function -> functions that take its address in code
    osi = collections.defaultdict(set)         # function -> OS-adapter slots it loads
    funcs = set()
    for path in listings:
        cur, held, last = None, set(), None
        for ln in open(path):
            ln = ln.rstrip('\n')
            if RAW.match(ln):
                raise SystemExit('%s: raw instruction bytes; use objdump --no-show-raw-insn' % path)
            m = FUNC.match(ln)
            if m:
                if not m.group(2).startswith('.L'):
                    cur, held, last = m.group(2), set(), None
                    funcs.add(cur)
                continue
            if cur is None:
                continue
            m = RELOC.match(ln)
            if m:
                kind, sym = m.group(2), m.group(3)
                sym = sym[6:] if sym.startswith('.text.') else sym
                if kind in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL') and not sym.startswith('.L'):
                    calls[cur].append((int(m.group(1), 16), sym))
                elif kind == 'R_RISCV_HI20' and not sym.startswith('.L'):
                    addr_code[sym].add(cur)
                elif kind == 'R_RISCV_LO12_I' and sym == 'g_osi_funcs_p' and last and last[0] == 'lw':
                    held.add(last[1][0])  # this register now holds the adapter table pointer
                continue
            m = INSN.match(ln)
            if m:
                mn, ops = m.group(2), [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
                if mn == 'lw' and len(ops) == 2:
                    mm = re.match(r'^(-?\d+)\((\w+)\)$', ops[1])
                    if mm and mm.group(2) in held:
                        osi[cur].add(int(mm.group(1)))
                    held.discard(ops[0])
                elif ops and mn not in ('sb', 'sh', 'sw', 'j', 'jr', 'jalr', 'ret') and not mn.startswith('b'):
                    held.discard(ops[0])
                last = (mn, ops)
    return calls, addr_code, osi, funcs


def load_data_refs(relocs):
    """function -> data objects/sections holding a pointer to it (R_RISCV_32)."""
    refs = collections.defaultdict(set)
    for path in relocs:
        sec = None
        for ln in open(path):
            m = re.match(r"^Relocation section '\.rela(\S+)'", ln)
            if m:
                sec = m.group(1)
                continue
            p = ln.split()
            if len(p) >= 5 and p[2] == 'R_RISCV_32':
                refs[p[4]].add(sec)
    return refs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--listings', nargs='+', required=True)
    ap.add_argument('--relocs', nargs='+', required=True)
    ap.add_argument('--json', required=True)
    a = ap.parse_args()
    calls, addr_code, osi, funcs = load(a.listings)
    data = load_data_refs(a.relocs)
    fwd = {f: {c for _, c in v} for f, v in calls.items()}
    rev = collections.defaultdict(set)
    for f, cs in fwd.items():
        for c in cs:
            rev[c].add(f)

    def reach(starts):
        seen, st = set(starts), list(starts)
        while st:
            for y in fwd.get(st.pop(), ()):
                if y not in seen:
                    seen.add(y)
                    st.append(y)
        return seen

    def ancestors(t):
        seen, st = {t}, [t]
        while st:
            for y in rev.get(st.pop(), ()):
                if y not in seen:
                    seen.add(y)
                    st.append(y)
        return seen

    out = {}
    # Root classification for every writer: how each root (a direct-call ancestor that something takes
    # the address of, or that nothing calls) is invoked.
    setfn_users = {f for f, sl in osi.items() if 236 in sl}

    def classify(f):
        code, dat = addr_code.get(f, set()), data.get(f, set())
        kinds = []
        for c in sorted(code):
            if fwd.get(c, set()) & set(IPC):
                kinds.append('ipc handler (%s posts it to ppTask)' % c)
            elif c in setfn_users:
                kinds.append('TIMER CALLBACK via _timer_setfn in %s (esp_timer task)' % c)
            else:
                kinds.append('address taken in %s' % c)
        for d in sorted(dat):
            kinds.append('pointer in data %s' % d)
        if not code and not dat and not rev.get(f):
            kinds.append('no referrer (dead)')
        return kinds
    out['roots_by_writer'] = {}
    for t in TARGETS:
        anc_t = ancestors(t)
        out['roots_by_writer'][t] = {f: classify(f) for f in sorted(anc_t)
                                     if addr_code.get(f) or data.get(f) or not rev.get(f)}
    anc = ancestors('pm_stop')
    out['writers_reach'] = {
        'pm_stop_direct_ancestors': len(anc),
        'roots': {f: {'called_directly_by': sorted(rev.get(f, ())), 'address_taken_in_code': sorted(addr_code.get(f, ())),
                      'address_in_data': sorted(data.get(f, ()))}
                  for f in sorted(anc) if addr_code.get(f) or data.get(f) or not rev.get(f)},
    }
    users = {f for f, s in osi.items() if 236 in s}
    cbs = sorted({(u, f) for f, us in addr_code.items() for u in us if u in users and f in funcs})
    out['setfn_callbacks'] = [{'registered_in': u, 'callback': f,
                               'reaches': [t for t in TARGETS if t in reach([f])]} for u, f in cbs]
    win = sorted({c for o, c in calls['pm_tbtt_process'] if 0x36 <= o < 0x136} |
                 {c for o, c in calls['pm_coex_tbtt_process'] if o < 0x11e})
    r = reach(win)
    out['window'] = {'callees': win, 'reached': len(r),
                     'targets_reached': [t for t in TARGETS if t in r],
                     'osi_slots': {str(k): sorted(v) for k, v in sorted(
                         ((s, {f for f in r | {'pm_tbtt_process', 'pm_coex_tbtt_process'} if s in osi.get(f, ())})
                          for s in sorted({s for f in r | {'pm_tbtt_process', 'pm_coex_tbtt_process'} for s in osi.get(f, ())})))}}
    json.dump(out, open(a.json, 'w'), indent=1)
    print(json.dumps({'pm_stop_direct_ancestors': len(anc), 'roots': len(out['writers_reach']['roots']),
                      'setfn_callbacks': len(cbs),
                      'setfn_reaching': [c for c in out['setfn_callbacks'] if c['reaches']],
                      'window': {k: v for k, v in out['window'].items() if k != 'osi_slots'},
                      'window_osi_slots': sorted(out['window']['osi_slots'], key=int)}, indent=1))


if __name__ == '__main__':
    main()
