# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# crude intra-function tracker: registers holding the head address (via lui+mv/addi with reloc to SYM), report stores through them and moves of the address to arg regs
def scan(path, syms):
    fn=None; held={}; out=[]
    lines=open(path).read().split('\n')
    pend=None
    for i,l in enumerate(lines):
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:$', l)
        if m:
            if not m.group(1).startswith('.'):
                fn=m.group(1); held={}
            continue
        m=re.match(r'^\s+([0-9a-f]+):\t(\S+)\t?(.*)$', l)
        if m:
            addr,op,args=m.groups(); args=args.split('#')[0].strip()
            a=[x.strip() for x in args.split(',')] if args else []
            # look ahead for reloc
            rel=None
            j=i+1
            while j<len(lines) and re.match(r'^\t\t\t',lines[j]):
                r=re.search(r'R_RISCV_(\w+)\t(\S+)',lines[j])
                if r and r.group(1) in ('HI20','LO12_I','LO12_S') and r.group(2) in syms: rel=(r.group(1),r.group(2))
                j+=1
            if rel and rel[0]=='LO12_S':
                out.append((fn,addr,op,args,'DIRECT-STORE to '+rel[1]))
            if rel and rel[0]=='LO12_I' and op in ('mv','addi'):
                held[a[0]]=rel[1]; continue
            if rel and rel[0]=='HI20':
                continue
            if op in ('sw','sh','sb') and len(a)==2:
                b=re.match(r'(-?\d+)\((\w+)\)',a[1])
                if b and b.group(2) in held and LO<=int(b.group(1))<=HI:
                    out.append((fn,addr,op,args,'STORE via '+held[b.group(2)]))
                if a[0] in held:
                    out.append((fn,addr,op,args,'ADDRESS-ESCAPE store of '+held[a[0]]))
            if op=='mv' and len(a)==2 and a[1] in held:
                out.append((fn,addr,op,args,'ADDRESS-COPY of '+held[a[1]])); held[a[0]]=held[a[1]]; continue
            if op in ('jal','jalr','call') or 'CALL' in (lines[i+1] if i+1<len(lines) else ''):
                for r_ in list(held):
                    if r_ in ('a0','a1','a2','a3','a4','a5','a6','a7'):
                        out.append((fn,addr,op,args,'ADDRESS-LIVE-AT-CALL in %s (%s)'%(r_,held[r_])))
                        del held[r_]
            if a and op not in ('sw','sh','sb','beqz','bnez','beq','bne','blt','bge','bltu','bgeu','j','jr','ret') and a[0] in held:
                del held[a[0]]
    return out
path=sys.argv[1]; syms=set(sys.argv[2].split(",")); LO=int(sys.argv[3]) if len(sys.argv)>3 else 0; HI=int(sys.argv[4]) if len(sys.argv)>4 else 3
for o in scan(path,syms): print(path,*o,sep=' | ')
