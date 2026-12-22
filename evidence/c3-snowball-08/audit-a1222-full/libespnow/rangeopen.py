#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Open-entry census for txcbflow2.py --ranges (espnow-ranges, 2026-12-22).

A function whose a0..a7 may come from anywhere other than a call site in the analysed listings is "open": its
entry intervals are "any". This tool lists what the listings themselves cannot show (txcbflow2 adds, on its
own, every name with a code HI20 relocation in the listings and every function with no known call site):

names (--names-out), one per line, with the first source that names it:
  data-reloc   the symbol of any relocation outside executable sections of the 12 archives, or of any
               relocation other than CALL/JAL/BRANCH (i.e. an address formed or stored) in any section of
               every other archive under ESP-IDF components (objdump -r);
  undef        an undefined symbol of an archive under ESP-IDF components outside the 12 (nm -u): another
               library may call it with any arguments; "other archives" are those with an esp32c3 path
               component (every archive under components is chip-specific; others cannot link into a C3 image);
  source       an identifier token in ESP-IDF component sources and build files (.c .cc .cpp .h .hpp .S .s
               .inc .ld .lf .txt .cmake .in), except the ROM ld scripts of components/esp_rom (they only bind
               names to ROM addresses, which txcbflow2 reads with --rom-ld).
ROM addresses (--rom-out), hex, one per line, for each ROM ELF:
  word         an aligned 32-bit word equal to a ROM function start, in any SHF_ALLOC PROGBITS section;
  formed       a ROM function start formed in ROM code by lui+addi or auipc+addi (same register, adjacent or
               not, within one function, no intervening write; flow-insensitive per function, so over-counts);
  literal      any number 0x40000000..0x4005ffff written in an ESP-IDF source file (any chip; e.g. the
               uart_tx_switch addresses of esp_rom_serial_output.c), whether or not it is a function start
               (txcbflow2 --rom-reach takes the function containing it).

    python3 -I rangeopen.py --idf ~/esp/esp-idf --objdump OBJDUMP --nm NM --archives A.a ... \\
        --rom-elf esp32c3_rev3_rom.elf --rom-lst rom_rev3.s --names-out open-names.txt --rom-out open-rom.txt
"""
import argparse
import re
import struct
import subprocess
from pathlib import Path

FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
TOK = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
SRC = {'.c', '.cc', '.cpp', '.h', '.hpp', '.S', '.s', '.inc', '.ld', '.lf', '.txt', '.cmake', '.in'}
CALLREL = {'R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL', 'R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH',
           'R_RISCV_RVC_JUMP', 'R_RISCV_RELAX', 'R_RISCV_ALIGN'}


def relocs(objdump, path):
    """(section, type, symbol) for every relocation of an archive"""
    out, sec = [], None
    txt = subprocess.run([objdump, '-r', str(path)], capture_output=True, text=True, errors='replace').stdout
    for line in txt.splitlines():
        m = re.match(r'RELOCATION RECORDS FOR \[(.+)\]:', line)
        if m:
            sec = m[1]
            continue
        m = re.match(r'^[0-9a-f]+\s+(R_RISCV_\w+)\s+(\S+)', line)
        if m and sec:
            sym = re.split(r'[+-]0x', m[2])[0]
            out.append((sec, m[1], sym))
    return out


def exec_sections(objdump, path):
    txt = subprocess.run([objdump, '-h', str(path)], capture_output=True, text=True, errors='replace').stdout
    lines = txt.splitlines()
    ex = set()
    for k, line in enumerate(lines):
        m = re.match(r'^\s*\d+\s+(\S+)\s+[0-9a-f]+', line)
        if m and k + 1 < len(lines) and 'CODE' in lines[k + 1]:
            ex.add(m[1])
    return ex


def rom_words(path):
    """aligned 32-bit words of every SHF_ALLOC PROGBITS section of an ELF32 LE file"""
    b = Path(path).read_bytes()
    shoff, = struct.unpack_from('<I', b, 0x20)
    shentsize, shnum = struct.unpack_from('<HH', b, 0x2e)
    words = set()
    for k in range(shnum):
        _, typ, flags, addr, off, size = struct.unpack_from('<IIIIII', b, shoff + k * shentsize)
        if typ == 1 and flags & 2:
            for j in range(0, size - 3, 4):
                words.add(struct.unpack_from('<I', b, off + j)[0])
    return words


def rom_formed(lst):
    """addresses formed by lui/auipc + addi in ROM code (per function, last lui/auipc value per register)"""
    out, hi = set(), {}
    for line in open(lst, errors='replace'):
        if FN.match(line):
            hi = {}
            continue
        m = INS.match(line)
        if not m:
            continue
        a, mn, o = int(m[1], 16), m[2], m[3].split('#')[0].strip()
        p = [x.strip() for x in o.split(',')] if o else []
        if mn in ('lui', 'c.lui') and len(p) == 2:
            hi[p[0]] = (int(p[1], 0) << 12) & 0xffffffff
            out.add(hi[p[0]])
            continue
        if mn == 'auipc' and len(p) == 2:
            hi[p[0]] = (a + (int(p[1], 0) << 12)) & 0xffffffff
            continue
        if mn in ('addi', 'c.addi') and len(p) == 3 and p[1] in hi:
            try:
                out.add((hi[p[1]] + int(p[2], 0)) & 0xffffffff)
            except ValueError:
                pass
        if p and mn not in ('sw', 'sh', 'sb', 'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'j', 'jr',
                            'ret'):
            hi.pop(p[0], None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--idf', required=True)
    ap.add_argument('--objdump', required=True)
    ap.add_argument('--nm', required=True)
    ap.add_argument('--archives', nargs='+', required=True, help='the 12 analysed archives')
    ap.add_argument('--rom-elf', nargs='*', default=[])
    ap.add_argument('--rom-lst', nargs='*', default=[])
    ap.add_argument('--names-out', required=True)
    ap.add_argument('--rom-out', required=True)
    a = ap.parse_args()
    idf = Path(a.idf).expanduser()
    mine = {Path(x).resolve() for x in a.archives}
    names = {}

    def add(n, why):
        names.setdefault(n, why)

    for ar in sorted(mine):
        ex = exec_sections(a.objdump, ar)
        for sec, typ, sym in relocs(a.objdump, ar):
            if sec.startswith('.rela'):
                sec = sec[5:]
            if sec not in ex:
                add(sym, 'data-reloc')
    others = sorted(p.resolve() for p in (idf / 'components').rglob('*.a')
                    if p.resolve() not in mine and 'esp32c3' in p.relative_to(idf).parts)
    for ar in others:
        for sec, typ, sym in relocs(a.objdump, ar):
            if typ not in CALLREL:
                add(sym, 'data-reloc')
        txt = subprocess.run([a.nm, '-u', str(ar)], capture_output=True, text=True, errors='replace').stdout
        for line in txt.splitlines():
            m = re.match(r'^\s+U\s+(\S+)', line)
            if m:
                add(m[1], 'undef')
    romld = idf / 'components' / 'esp_rom'
    literals = set()
    for p in sorted((idf / 'components').rglob('*')):
        if p.suffix not in SRC or not p.is_file():
            continue
        if p.suffix == '.ld' and romld in p.parents:
            continue
        txt = p.read_text(errors='replace')
        for t in TOK.findall(txt):
            add(t, 'source')
        if p.suffix != '.ld' or romld not in p.parents:
            for x in re.findall(r'\b0x400[0-5][0-9a-fA-F]{4}\b', txt):
                literals.add(int(x, 16))
    with open(a.names_out, 'w') as fh:
        fh.write('# rangeopen.py names (source of the first mention); %d archives besides the 12\n' % len(others))
        for n in sorted(names):
            fh.write('%s %s\n' % (n, names[n]))
    starts = set()
    for lst in a.rom_lst:
        for line in open(lst, errors='replace'):
            m = FN.match(line)
            if m:
                starts.add(int(m[1], 16))
    hit = {}
    for elf in a.rom_elf:
        for w in rom_words(elf) & starts:
            hit.setdefault(w, 'word')
    for lst in a.rom_lst:
        for w in rom_formed(lst) & starts:
            hit.setdefault(w, 'formed')
    for x in literals:
        hit.setdefault(x, 'literal')
    with open(a.rom_out, 'w') as fh:
        fh.write('# rangeopen.py ROM function starts whose address is taken (word / formed)\n')
        for w in sorted(hit):
            fh.write('%x %s\n' % (w, hit[w]))
    print('names %d, rom addresses %d (of %d starts)' % (len(names), len(hit), len(starts)))


if __name__ == '__main__':
    main()
