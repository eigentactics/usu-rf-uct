# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import sys,subprocess,re
fn,lo,hi=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16)
o=[l.split()[1] for l in open('fn2obj.txt') if l.split()[0]==fn][0]
out=subprocess.run(['riscv32-esp-elf-objdump','-dr','--no-show-raw-insn','--disassemble='+fn,'mesh/'+o],capture_output=True,text=True).stdout
on=False;cur=None
for l in out.splitlines():
    if re.match(r'^[0-9a-f]+ <%s>:$'%re.escape(fn),l): on=True; continue
    if on and l.startswith('Disassembly'): break
    if not on or 'RELAX' in l: continue
    m=re.match(r'^\s+([0-9a-f]+):',l)
    if m: cur=int(m.group(1),16)
    elif re.match(r'^[0-9a-f]+ <',l): 
        if lo<=int(l.split()[0],16)<=hi: print(l)
        continue
    if cur is not None and lo<=cur<=hi: print(l)
print('---')
