#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Patch a copy of a retail member: overwrite instruction bytes in one function section and
retarget relocations. Usage is via the functions below (called from controls/make_mutants.py)."""
import shutil, struct
from elftools.elf.elffile import ELFFile

def patch(src, dst, func_sec, code_patches, rel_patches):
    """code_patches: [(off, bytes)]; rel_patches: [(r_offset, old_type, new_type, new_sym_name or None)]"""
    shutil.copy(src, dst)
    with open(src, 'rb') as f:
        e = ELFFile(f)
        sec = e.get_section_by_name(func_sec)
        text_off = sec['sh_offset']
        rsec = e.get_section_by_name('.rela' + func_sec)
        symtab = e.get_section_by_name('.symtab')
        names = {}
        for i, s in enumerate(symtab.iter_symbols()):
            names.setdefault(s.name, i)
        rel_base = rsec['sh_offset']; ent = rsec['sh_entsize']
        rels = [(i, r) for i, r in enumerate(rsec.iter_relocations())]
    data = bytearray(open(dst, 'rb').read())
    for off, b in code_patches:
        data[text_off + off: text_off + off + len(b)] = b
    for r_off, old_t, new_t, new_sym in rel_patches:
        hit = [(i, r) for i, r in rels if r['r_offset'] == r_off and r['r_info_type'] == old_t]
        assert len(hit) == 1, (r_off, old_t, hit)
        i, r = hit[0]
        sym = names[new_sym] if new_sym else r['r_info_sym']
        info = (sym << 8) | new_t
        struct.pack_into('<I', data, rel_base + i * ent + 4, info)
    open(dst, 'wb').write(data)
