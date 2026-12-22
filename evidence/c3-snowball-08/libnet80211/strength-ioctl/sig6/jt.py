# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# From the signal-6 verification (coordinator-run private verifier, 2026-12-20); copied unchanged below.
import sys,subprocess,re,struct
elf,start=sys.argv[1],int(sys.argv[2],16)
# find jump table base: in ppTask, 'addi s3,s3,X # ADDR' before 'jr a5'
dis=subprocess.run(['riscv32-esp-elf-objdump','-d','--start-address=%#x'%start,'--stop-address=%#x'%(start+0x300),elf],capture_output=True,text=True).stdout
m=re.search(r'addi\s+s3,s3,\S+ # ([0-9a-f]+) <vshci',dis)
base=int(m.group(1),16); print('table',hex(base))
# read 30 words via objcopy? use pyelftools-free approach: objdump -s
out=subprocess.run(['riscv32-esp-elf-objdump','-s','--start-address=%#x'%base,'--stop-address=%#x'%(base+120),elf],capture_output=True,text=True).stdout
data=b''
for l in out.split('\n'):
    mm=re.match(r'^ ([0-9a-f]{8}) ((?:[0-9a-f]{2,8} ){1,4})',l)
    if mm: data+=bytes.fromhex(mm.group(2).replace(' ',''))
for i in range(30): print(i,hex(struct.unpack_from('<I',data,4*i)[0]-start))
