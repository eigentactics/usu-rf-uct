# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import emu, random
random.seed(15)
ins,rel,nxt=emu.load('sep-mut.dis')
M=emu.M
edge64=[0,1,2,(1<<32)-1,1<<32,(1<<32)+1,(1<<63)-1,1<<63,(1<<64)-2,(1<<64)-1]
def r64():
    c=random.random()
    if c<0.3: return random.choice(edge64)
    if c<0.6: return random.getrandbits(random.choice([8,16,31,32,33,40,63,64]))
    return random.getrandbits(64)
stats={'reach':0,'taken':0,'fall':0,'via_i':0,'via_ii':0}
bad=[]
for it in range(8000):
    now=random.choice([random.getrandbits(40), random.getrandbits(63), 1, (1<<32)-1, 1<<32])
    rel_se=random.choice([1,2,(1<<32),(1<<32)-1,(1<<32)+1,r64()])
    se=random.choice([(now+rel_se)&((1<<64)-1), r64(), now, (now-1)&((1<<64)-1)])
    W=random.choice([1,2,3,(1<<32)-1,random.getrandbits(32),r64()])
    w398=random.choice([0,0,1,65535,random.getrandbits(16)])
    f396=random.choice([0,1])
    F={112:(se&M,4),116:(se>>32,4),424:(W&M,4),428:(W>>32,4),396:(f396,1),398:(w398,2),289:(random.choice([0,1,2]),1),14:(random.choice([0,1]),1),
       408:None,416:None,432:None}
    for o in (408,416,432):
        v=random.choice([r64(),now,(now+random.getrandbits(32))&((1<<64)-1),(now-random.getrandbits(32))&((1<<64)-1)])
        F[o]=(v,8)
    cpu=emu.CPU(None,{})
    for a in range(0x300): cpu.wr(emu.OSIT+a*4,emu.OSIT+a*4,4)
    cpu.wr(emu.OSIP,emu.OSIT,4)
    for o,(v,w) in F.items():
        if w==8: cpu.wr(emu.GPM+o,v&M,4); cpu.wr(emu.GPM+o+4,v>>32,4)
        else: cpu.wr(emu.GPM+o,v,w)
    cpu.hooks=emu.Hooks(None,now,period=random.choice([0,1,5,255]),interval=random.choice([0,1,100,1<<20]))
    emu.run(ins,rel,nxt,cpu)
    br=dict(cpu.trace)
    if 0x13a in br:
        stats['reach']+=1
        stats['via_ii' if br.get(0x2ba) else 'via_i']+=1
        if br[0x13a]: stats['taken']+=1
        else: stats['fall']+=1; bad.append((now,se,W,w398))
print(stats, bad[:5])
