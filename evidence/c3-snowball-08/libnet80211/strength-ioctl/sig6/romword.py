# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Words equal to the ROM pp_post / __call_pp_post addresses in allocated PROGBITS sections, and direct jumps to ROM pp_post.
# usage: python3 romword.py DIR_WITH_revN.s_LISTINGS   (ROM ELFs from esp-rom-elfs; needs pyelftools)
import os,struct,glob,re,sys
from elftools.elf.elffile import ELFFile
addrs={'rev0':0x4003e250,'rev3':0x4003ed0c,'rev101':0x4004152c}
for r,pp in addrs.items():
    elf=glob.glob(os.path.expanduser('~/.espressif/tools/esp-rom-elfs/*/esp32c3_%s_rom.elf')%r)[0]
    with open(elf,'rb') as f:
        e=ELFFile(f); hits=[]
        for s in e.iter_sections():
            if s['sh_flags'] & 2 and s['sh_type']=='SHT_PROGBITS':
                d=s.data()
                for a in (pp,0x40001738):
                    for m in re.finditer(re.escape(struct.pack('<I',a)),d): hits.append((s.name,hex(s['sh_addr']+m.start()),hex(a)))
    txt=open(sys.argv[1]+'/%s.s'%r).read()
    print(r,'alloc-section words:',hits,' direct jumps:',[l.strip() for l in txt.splitlines() if re.search(r'\b(jal|j)\s+%x\b'%pp,l)])
