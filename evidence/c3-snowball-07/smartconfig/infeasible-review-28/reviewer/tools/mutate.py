#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Make mutant copies of members. mutate.py SRC_DIR OUT_DIR KIND"""
import sys, shutil, os, subprocess, re, struct
src,out,kind=sys.argv[1:4]
shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
def secoff(obj,sec):
    t=subprocess.run(['riscv32-esp-elf-readelf','-SW',obj],capture_output=True,text=True).stdout
    for l in t.splitlines():
        m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+([0-9a-f]+)',l)
        if m and m.group(1)==sec: return int(m.group(2),16)
    raise SystemExit('no section '+sec)
def patch(obj,sec,off,data,expect):
    fo=secoff(obj,sec)+off
    b=bytearray(open(obj,'rb').read())
    assert bytes(b[fo:fo+len(expect)])==expect, (b[fo:fo+len(expect)].hex(), expect.hex())
    b[fo:fo+len(data)]=data; open(obj,'wb').write(b)
def cj(off):  # RVC c.j encoding
    i=off & 0xfff
    bit=lambda n:(i>>n)&1
    imm=(bit(11)<<12)|(bit(4)<<11)|(bit(9)<<10)|(bit(8)<<9)|(bit(10)<<8)|(bit(6)<<7)|(bit(7)<<6)|(bit(3)<<5)|(bit(2)<<4)|(bit(1)<<3)|(bit(5)<<2)
    return struct.pack('<H', 0xa001|imm)
def stype(f3,rs1,rs2,imm):
    return struct.pack('<I',((imm>>5)<<25)|(rs2<<20)|(rs1<<15)|(f3<<12)|((imm&31)<<7)|0x23)
if kind=='skip-reset-one-path':
    # trans+0x3ba: c.j 0x20e (.L317, the reset)  ->  c.j 0x294 (.L312 exit, no reset)
    o=os.path.join(out,'sc_airkiss.o')
    patch(o,'.text.KISS_Find_channel_trans',0x3ba,cj(0x294-0x3ba),cj(0x20e-0x3ba))
elif kind=='timer-writer':
    # sc_channel_timer_cb_local+0xba: sb a3,29(a4) -> sh a3,8(a4)   (a4 = pAKGuideGlob)
    o=os.path.join(out,'sc_sniffer.o')
    patch(o,'.text.sc_channel_timer_cb_local',0xba,stype(1,14,13,8),stype(0,14,13,29))
else: raise SystemExit('kind?')
print('mutant',kind,'written to',out)
