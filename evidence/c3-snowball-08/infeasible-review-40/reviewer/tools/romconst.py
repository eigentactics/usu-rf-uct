# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# linear constant tracker: flags any store/address value equal to target range
T=int(sys.argv[2],16); W=int(sys.argv[3]) if len(sys.argv)>3 else 4
INS=re.compile(r'^([0-9a-f]+):\s+(\S+)\s*(.*)$')
k={}
def s32(x): x&=0xffffffff; return x
hits=[]
for line in open(sys.argv[1]):
    line=line.rstrip()
    if re.match(r'^[0-9a-f]+ <.*>:$',line): k={}; continue
    m=INS.match(line)
    if not m: continue
    a,mn,ops=m.groups(); ops=ops.split('#')[0].strip()
    o=[x.strip() for x in re.sub(r'<[^>]*>','',ops).split(',')] if ops else []
    def val(r): return 0 if r=='zero' else k.get(r)
    dest=None; v=None
    if mn in('lui','c.lui'): dest=o[0]; v=int(o[1],16)<<12
    elif mn in('addi','c.addi') and len(o)==3:
        dest=o[0]; b=val(o[1]); v=None if b is None else s32(b+int(o[2]))
    elif mn in('li','c.li'): dest=o[0]; v=s32(int(o[1],0))
    elif mn=='mv': dest=o[0]; v=val(o[1])
    elif mn in('sw','sh','sb','lw','lh','lhu','lb','lbu'):
        mm=re.fullmatch(r'(-?\d+)\((\w+)\)',o[1]); b=val(mm.group(2))
        if b is not None:
            ea=s32(b+int(mm.group(1)))
            if T<=ea<T+W: hits.append(('STORE' if mn.startswith('s') else 'LOAD',a,mn,ops))
        if mn.startswith('l'): dest=o[0]; v=None
    elif o and re.fullmatch(r'[a-z][a-z0-9]*',o[0]) and mn not in ('j','jr','ret','beqz','bnez','beq','bne','blt','bge','bltu','bgeu','bgez','bltz','blez','bgtz','jalr','jal','call','nop','fence','ecall','ebreak','csrw','csrs','csrc'): dest=o[0]
    if mn in ('jal','jalr','call') : 
        for r in list(k):
            if r.startswith(('a','t')) or r=='ra': k.pop(r,None)
    if dest:
        if v is None: k.pop(dest,None)
        else:
            k[dest]=v
            if T<=v<T+W and mn not in('lui',): hits.append(('ADDR',a,mn,ops))
for h in hits: print(*h)
print('hits',len(hits),file=sys.stderr)
