#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Branch sites of FUNC that become one-way or unreached when the given branches are pinned.

Builds FUNC's CFG from the retail member with review 05's rd.py (RD_TOOLS), once with every
conditional branch two-way and once with each pinned branch given only its one feasible direction,
and prints every branch whose reached outcomes differ ("lost ..."; "(unreached)" when the branch
itself is no longer reached). Refuses functions with indirect jumps.

    RD_TOOLS=~/work/shared/log-guard-tools/review-05-scripts \
      python3 tools/pinned_cfg.py sc_ieee80211.o sc_cmp_bssid_crc 16c:taken 194:fall 198:taken 1ec:taken
"""
import sys, os, importlib.util, collections
spec = importlib.util.spec_from_file_location("rd", os.path.join(os.environ["RD_TOOLS"], "rd.py"))
rd = importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
member, name = sys.argv[1], sys.argv[2]
pins = {int(a, 16): b for a, b in (p.split(":") for p in sys.argv[3:])}
ins, labels = rd.disasm(member, name)
addrs = list(ins)
for a in addrs: rd.semantics(ins[a], ins)
def succs(a, pinned):
    i = ins[a]; k = addrs.index(a); nxt = addrs[k + 1] if k + 1 < len(addrs) else None
    if i["exit"]: return []
    if i["indirect"]: raise SystemExit(f"indirect jump at {a:#x}")
    if i["succ_kind"] == "jump": return [i["target"]]
    if i["succ_kind"] == "cbr":
        if pinned and a in pins: return [i["target"]] if pins[a] == "taken" else [nxt]
        return [i["target"], nxt]
    return [nxt] if nxt is not None else []
def reach(pinned):
    seen = set(); work = [addrs[0]]; outs = collections.defaultdict(set)
    while work:
        a = work.pop()
        if a in seen: continue
        seen.add(a)
        s = succs(a, pinned)
        if ins[a]["succ_kind"] == "cbr":
            for t in s: outs[a].add("taken" if t == ins[a]["target"] else "fall")
        work += [t for t in s if t is not None]
    return seen, outs
_, before = reach(False); seen, after = reach(True)
for a in sorted(before):
    if after.get(a) != before[a]:
        lost = sorted(before[a] - after.get(a, set()))
        print(f"{a:#x} {ins[a]['text'].split(chr(9))[-2] if chr(9) in ins[a]['text'] else ''} lost {lost}{' (unreached)' if a not in seen else ''}")
