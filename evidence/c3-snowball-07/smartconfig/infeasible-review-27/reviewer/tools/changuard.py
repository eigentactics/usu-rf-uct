# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""For A: list every store into wDevCtrl+44/45 (via storescan) and every caller chain of the
store-owning function; at each caller check for a 1..14 guard on the byte that flows into it:
pattern 'addi rX,rY,-1' ; 'zext.b' ; 'li rZ,13' ; 'bgeu/bltu' before the call in the same function."""
import re,sys,glob,os
d=sys.argv[1]; target=sys.argv[2].split(',')
bodies={}; calls={}
for path in glob.glob(os.path.join(d,'*.dis')):
    fn=None
    for l in open(path):
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:$',l)
        if m and not m.group(1).startswith('.'): fn=m.group(1); bodies.setdefault(fn,[]); continue
        if fn: bodies[fn].append(l)
        r=re.search(r'R_RISCV_(CALL|CALL_PLT|HI20|LO12_I)\t([^\s+]+)',l)
        if r and fn: calls.setdefault(r.group(2),set()).add(fn)
def guarded(fn,callee):
    pre=[]
    for l in bodies.get(fn,[]):
        if re.search(r'R_RISCV_CALL\t'+re.escape(callee)+r'$',l): break
        pre.append(l)
    t=''.join(pre)
    return bool(re.search(r'addi\t\w+,\w+,-1',t) and re.search(r'li\t\w+,13\n',t) and re.search(r'\t(bgeu|bltu)\t',t))
def up(f,chain,depth=0):
    cs=sorted(calls.get(f,set()) - {f})
    if not cs: print('ROOT/UNGUARDED-PATH:',' <- '.join(chain)); return
    for c in cs:
        if guarded(c,f): print('GUARDED 1..14     :',' <- '.join(chain+[c]))
        elif depth<6: up(c,chain+[c],depth+1)
        else: print('DEPTH-LIMIT       :',' <- '.join(chain+[c]))
for t in target: up(t,[t])
