# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import pickle,sys,collections
E_=pickle.load(open('cg.pickle','rb'))
seen=set(sys.argv[1:]); q=list(seen)
while q:
    t=q.pop()
    for k,s,o in E_.get(t,()):
        if k in('call','ref') and s not in seen: seen.add(s); q.append(s)
print('\n'.join(sorted(seen)))
