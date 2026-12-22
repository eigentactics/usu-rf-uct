#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Addend-aware census of data words (adopted from review 68's datawords.py, 2026-12-22; unchanged
except this header). R_RISCV_32 relocations in allocated non-executable sections are resolved, through
symbol+addend and section-symbol+addend alike, to the function containing the target address.

    python3 -B datawords.py PATTERN ARCHIVE.a ...      (PATTERN: regex on the resolved function name)
    python3 -B datawords.py --code-refs SYMREGEX ARCHIVE.a ...

Needs pyelftools (requirements.txt). Control: controls/run-datawords.sh adds a descriptor whose encap
word is `.word .text+4` (a section symbol plus addend, no named relocation) to a copy of
libnet80211.a; this census reports it, a `readelf -rW | grep NAME` census does not."""
import sys, re, io, struct
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
from elftools.elf.sections import SymbolTableSection

def members(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'!<arch>\n'
    pos = 8; longnames = b''
    while pos < len(data):
        hdr = data[pos:pos+60]; name = hdr[:16].decode().strip(); size = int(hdr[48:58])
        body = data[pos+60:pos+60+size]
        if name == '//': longnames = body
        elif name.startswith('/') and name[1:].isdigit():
            off = int(name[1:]); end = longnames.index(b'/\n', off); yield longnames[off:end].decode(), body
        elif name not in ('/', '/SYM64/'):
            yield name.rstrip('/'), body
        pos += 60 + size + (size & 1)

def funcs_by_section(elf, symtab):
    m = {}
    for s in symtab.iter_symbols():
        if s['st_info']['type'] == 'STT_FUNC' and isinstance(s['st_shndx'], int):
            m.setdefault(s['st_shndx'], []).append((s['st_value'], s['st_size'], s.name))
    return m

def resolve(elf, symtab, fbs, sym, addend):
    if sym['st_info']['type'] == 'STT_SECTION' or (isinstance(sym['st_shndx'], int) and sym['st_info']['type'] != 'STT_FUNC' and sym['st_shndx'] in fbs):
        shndx = sym['st_shndx']; off = sym['st_value'] + addend
        sec = elf.get_section(shndx)
        if sec['sh_flags'] & 4:  # exec
            for v, sz, n in fbs.get(shndx, []):
                if v <= off < v + max(sz, 1):
                    return n, off - v, sec.name
            return '%s?' % sec.name, off, sec.name
        return '%s+%d' % (sec.name, off), None, sec.name
    return sym.name, addend, None

def main():
    args = sys.argv[1:]
    pat = re.compile(args[0], re.I)
    coderef = None
    if args[1] == '--code-refs':
        coderef = re.compile(args[2]); args = args[3:]
    else:
        args = args[1:]
    nwords = 0
    for ar in args:
        for mname, body in members(ar):
            if body[:4] != b'\x7fELF': continue
            elf = ELFFile(io.BytesIO(body))
            symtab = elf.get_section_by_name('.symtab')
            if symtab is None: continue
            fbs = funcs_by_section(elf, symtab)
            for rs in elf.iter_sections():
                if not isinstance(rs, RelocationSection): continue
                tgt = elf.get_section(rs['sh_info'])
                isexec = bool(tgt['sh_flags'] & 4)
                if not tgt['sh_flags'] & 2: continue  # non-alloc (debug)
                for r in rs.iter_relocations():
                    sym = symtab.get_symbol(r['r_info_sym'])
                    if not isexec and r['r_info_type'] == 1:
                        nwords += 1
                        name, add, sec = resolve(elf, symtab, fbs, sym, r['r_addend'])
                        if pat.search(name):
                            print('WORD', ar.split('/')[-1], mname, tgt.name, hex(r['r_offset']), name, add, sym.name)
                    if coderef is not None and isexec:
                        sname = sym.name if sym.name else elf.get_section(sym['st_shndx']).name if isinstance(sym['st_shndx'], int) else ''
                        if coderef.search(sname):
                            # containing function
                            fn = '?'
                            for v, sz, n in fbs.get(rs['sh_info'], []):
                                if v <= r['r_offset'] < v + max(sz, 1): fn = n
                            print('CODE', ar.split('/')[-1], mname, fn, hex(r['r_offset']), r['r_info_type'], sname, r['r_addend'])
    print('data words scanned:', nwords, file=sys.stderr)

main()
