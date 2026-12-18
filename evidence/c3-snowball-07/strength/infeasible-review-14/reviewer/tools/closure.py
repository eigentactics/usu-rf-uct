# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 14 (infeasible-review-14); shipped unchanged otherwise.
import re,sys,collections
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$')
cur=None; calls=collections.defaultdict(set); ind=collections.defaultdict(list)
for line in open(sys.argv[1]):
    m=hdr.match(line.strip())
    if m and '+' not in m.group(2): cur=m.group(2); continue
    t=re.search(r'\s(jal|j|c\.j|c\.jal)\s+(?:ra,)?[0-9a-f]+ <([^+>]+)',line)
    if t and cur and t.group(2)!=cur: calls[cur].add(t.group(2))
    if re.search(r'\s(jalr|jr|c\.jalr|c\.jr)\s+(?!ra\b)',line) and cur: ind[cur].append(line.split(':')[0].strip())
roots=sys.argv[2].split(','); seen=set(roots); st=list(roots)
while st:
    f=st.pop()
    for g in calls[f]:
        if g not in seen: seen.add(g); st.append(g)
for f in sorted(seen): print(f, 'indirect:'+str(len(ind[f])))
