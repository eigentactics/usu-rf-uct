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
ROM addresses, hex, one per line, one file per --rom ELF LST LDDIR OUT (per image: a word of one ROM image
says nothing about another; review 85):
  word         an aligned 32-bit word equal to a ROM function start of this image, in any PROGBITS section of
               this image, allocated or not (review 85: the esp-rom-elfs .data_*, .data.interface.* and
               .rodata.interface sections are PROGBITS without SHF_ALLOC and hold function-pointer tables);
  formed       a ROM function start formed in ROM code by lui+addi or auipc+addi (same register, adjacent or
               not, within one function, no intervening write; flow-insensitive per function, so over-counts);
  literal      any number 0x40000000..0x4005ffff written in an ESP-IDF source file (any chip; e.g. the
               uart_tx_switch addresses of esp_rom_serial_output.c), whether or not it is a function start
               (txcbflow2 --rom-reach takes the function containing it);
  ld-open      an address that a ROM linker script in LDDIR (or --extra-ld, e.g. esp_hal_regi2c's rom.regi2c.ld)
               assigns to a name that is open (review 85: a ROM __call_X stub at the address bound to X is open
               when X is, whatever its own ROM symbol name).

Code labels (--labels-out; espnow-ranges2, review 85): every interior code address of the 12 archives that
a relocation in an allocated section forms or stores (member, text section, offset), i.e. a relocation whose
symbol is in an executable section (a .L label, a section symbol, or a function symbol plus a non-zero addend),
other than a direct branch, jump or call (BRANCH, JAL, RVC_BRANCH, RVC_JUMP, CALL, CALL_PLT) or a RELAX/ALIGN
marker, and outside .eh_frame (read only by the C++ unwinder; no object of the 12 archives has a
.gcc_except_table). Function starts (offset of a function symbol, addend 0) are not listed. Jump tables are such
relocations (R_RISCV_32 in .rodata to .L labels). txcbflow2 --flash-labels gives a flash indirect jr only these
labels of its own function as intra-function successors.

    python3 -I rangeopen.py --idf ~/esp/esp-idf --objdump OBJDUMP --nm NM --archives A.a ... \\
        --rom esp32c3_rev3_rom.elf rom_rev3.s ld-rev3/ open-rom-rev3.txt [--rom ...] --names-out open-names.txt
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
    """aligned 32-bit words of every PROGBITS section (allocated or not) of an ELF32 LE file"""
    b = Path(path).read_bytes()
    shoff, = struct.unpack_from('<I', b, 0x20)
    shentsize, shnum = struct.unpack_from('<HH', b, 0x2e)
    words = set()
    for k in range(shnum):
        _, typ, flags, addr, off, size = struct.unpack_from('<IIIIII', b, shoff + k * shentsize)
        if typ == 1:
            for j in range((-addr) % 4, size - 3, 4):
                words.add(struct.unpack_from('<I', b, off + j)[0])
    return words


NOLABEL = {'R_RISCV_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_BRANCH', 'R_RISCV_RVC_JUMP', 'R_RISCV_CALL',
           'R_RISCV_CALL_PLT', 'R_RISCV_RELAX', 'R_RISCV_ALIGN'}


def code_labels(readelf, path):
    """(member, text section, offset) of every interior code address a relocation forms (see --labels-out)"""
    def blocks(opt):
        txt = subprocess.run([readelf, opt, '-W', str(path)], capture_output=True, text=True, errors='replace').stdout
        out, cur = [], None
        for line in txt.splitlines():
            m = re.match(r'^File: .*\((.+)\)$', line)
            if m:
                cur = [m[1], []]
                out.append(cur)
            elif cur is not None:
                cur[1].append(line)
        return out
    secs, syms, rels = blocks('-S'), blocks('-s'), blocks('-r')
    assert len(secs) == len(syms) == len(rels)
    found = set()
    code_labels.skipped = getattr(code_labels, 'skipped', [])
    for (mem, sl), (_, yl), (_, rl) in zip(secs, syms, rels):
        sec = {}
        for line in sl:
            m = re.match(r'^\s*\[\s*(\d+)\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+([A-Za-z]*)', line)
            if m:
                sec[int(m[1])] = (m[2], m[3])
        byname = {n: k for k, (n, fl) in sec.items()}
        sym = {}
        for line in yl:
            q = line.split()
            if len(q) >= 8 and q[0].endswith(':') and q[6].isdigit():
                sym.setdefault(q[7], (int(q[6]), int(q[1], 16), q[3]))
            elif len(q) >= 8 and q[0].endswith(':') and q[6] in ('UND', 'ABS', 'COM'):
                sym.setdefault(q[7], (None, 0, q[3]))      # not defined in a section of this member: not a label
        rsec = None
        for line in rl:
            m = re.match(r"^Relocation section '\.rela(\S+)'", line)
            if m:
                rsec = m[1]
                continue
            q = line.split()
            if len(q) < 4 or not q[2].startswith('R_RISCV_') or q[2] in NOLABEL or rsec is None:
                continue
            if rsec == '.eh_frame' or 'A' not in sec.get(byname.get(rsec, -1), ('', 'A'))[1]:
                continue
            # review 93: a relocation line that cannot be read, or whose symbol is not found, is counted (fail closed)
            m = re.match(r'^(\S+)\s+([+-])\s+([0-9a-f]+)$', ' '.join(q[4:])) if len(q) >= 5 else None
            if not m:
                code_labels.skipped.append((mem, rsec, line.strip()))
                continue
            name, add = m[1], int(m[3], 16) * (1 if m[2] == '+' else -1)
            if name in sym:
                ndx, val, typ = sym[name]
            elif name in byname:
                ndx, val, typ = byname[name], 0, 'SECTION'
            else:
                code_labels.skipped.append((mem, rsec, line.strip()))
                continue
            if ndx is None:
                continue
            sn, fl = sec.get(ndx, ('', ''))
            if 'X' not in fl:
                continue
            if typ == 'FUNC' and add == 0:
                continue                         # a function start, not an interior label
            found.add((mem, sn, val + add))
    return found


def ld_names(paths):
    out = []
    for ld in paths:
        for line in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)', line)
            if m:
                out.append((m[1], int(m[2], 16)))
    return out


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
    ap.add_argument('--rom', nargs=4, action='append', default=[], metavar=('ELF', 'LST', 'LDDIR', 'OUT'),
                    help='one ROM image: its ELF, its listing, the directory of the ROM ld scripts the configuration '
                    'links, and the output file')
    ap.add_argument('--extra-ld', nargs='*', default=[], help='other ld scripts that bind ROM addresses '
                    '(esp_hal_regi2c/esp32c3/rom.regi2c.ld)')
    ap.add_argument('--names-out', required=True)
    ap.add_argument('--readelf', default=None)
    ap.add_argument('--labels-out', default=None, help='interior code addresses formed by relocations (see above)')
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
    if a.labels_out:
        labs = set()
        for ar in sorted(mine):
            labs |= code_labels(a.readelf, ar)
        with open(a.labels_out, 'w') as fh:
            fh.write('# rangeopen.py code labels formed by relocations: member section offset (hex)\n')
            for mem, sn, off in sorted(labs):
                fh.write('%s %s %x\n' % (mem, sn, off))
        sk = getattr(code_labels, 'skipped', [])
        print('code labels %d; relocation lines not read: %d' % (len(labs), len(sk)))
        if sk:
            raise SystemExit('rangeopen: %d relocation lines could not be read (fail closed): %s' % (len(sk), sk[:5]))
    for elf, lst, lddir, out in a.rom:
        starts = set()
        for line in open(lst, errors='replace'):
            m = FN.match(line)
            if m:
                starts.add(int(m[1], 16))
        hit = {}
        for w in rom_words(elf) & starts:
            hit.setdefault(w, 'word')
        for w in rom_formed(lst) & starts:
            hit.setdefault(w, 'formed')
        for x in literals:
            hit.setdefault(x, 'literal')
        lds = sorted(Path(lddir).glob('*.ld')) + [Path(x) for x in a.extra_ld]
        for n, ad in ld_names(lds):
            if n in names:
                hit.setdefault(ad, 'ld-open')
        with open(out, 'w') as fh:
            fh.write('# rangeopen.py ROM addresses entered from outside (word / formed / literal / ld-open) for %s with '
                     '%s\n' % (Path(elf).name, ' '.join(p.name for p in lds)))
            for w in sorted(hit):
                fh.write('%x %s\n' % (w, hit[w]))
        print('%s: rom addresses %d (of %d starts)' % (Path(elf).name, len(hit), len(starts)))
    print('names %d' % len(names))


if __name__ == '__main__':
    main()
