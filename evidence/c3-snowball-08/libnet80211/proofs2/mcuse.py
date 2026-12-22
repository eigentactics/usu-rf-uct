#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# For each function in the given listing that forms g_wifi_menuconfig (LO12_I reloc on an addi/mv or load),
# linear scan: track registers holding the address (copies via mv), print every later instruction that uses one,
# until the register is redefined. Path-insensitive over the linear order (reported for triage).
FN=re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$'); INS=re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?(.*)$')
RL=re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\t(\S+)')
for path in sys.argv[1:]:
    lines=open(path).read().split('\n'); fn=None; held=set(); pend=None; out=[]
    for i,ln in enumerate(lines):
        m=FN.match(ln)
        if m:
            if not m.group(2).startswith('<.L') and not m.group(2).startswith('.L'): fn=m.group(2); held=set()
            continue
        r=RL.match(ln)
        if r and r.group(2)=='R_RISCV_LO12_I' and r.group(3)=='g_wifi_menuconfig' and pend:
            op,a=pend
            if op in ('mv','addi'): held.add(a[0]); out.append((fn,'FORM',ln.strip()))
            else: out.append((fn,'LOADFIELD',op+' '+','.join(a)))
            continue
        m=INS.match(ln)
        if not m: continue
        op=m.group(2); args=m.group(3).split('#')[0].strip(); a=[x.strip() for x in args.split(',')] if args else []
        pend=(op,a)
        used=[h for h in held if re.search(r'(^|[ ,(])%s([),]|$)'%h,args)]
        if used:
            out.append((fn,'USE',m.group(1)+' '+op+' '+args))
            if op=='mv' and len(a)==2 and a[1] in held: held.add(a[0])
        if a and op not in ('sw','sh','sb','beq','bne','blt','bge','bltu','bgeu','beqz','bnez','j','jr','ret') and a[0] in held and not (op=='mv' and a[1:]==[a[0]]):
            if not (op in('mv','addi') and len(a)>1 and a[1]==a[0] and pend): held.discard(a[0]) if not used or a[0] not in used or op!='mv' else None
        if op in ('jalr','ret') or (op=='auipc'):
            pass
    for o in out: print(path.split('_')[-1][:-2],*o)
