#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pt-recheck: every ROM load or store whose synthesised relocation the load_rom addend fix (pt-ppbases, 1643343c)
changed. Runs ptsto.load_rom (the fixed one) over a ROM ELF and lists each `lw/sw rX, imm(rB)` with a LO12
relocation and a displayed immediate imm != 0: the fixed tool records NAME+k, the old one recorded NAME+(k - imm).
Only these accesses changed; `addi` address formations and imm == 0 accesses were already right.

  addend_diff.py --rom-elf ELF --rom-bound rom_bound_wifi.txt --rom-ld esp32c3.rom.ld [--rom-ld ...] [--held FILE]

Output: one TSV line per site: rom_fn, address, mnemonic, kind (load/store), new target, old target. With --held,
lines naming a held function or object are counted, not printed (the count is printed at the end)."""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import ptsto

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom-elf', required=True); ap.add_argument('--rom-bound', required=True)
    ap.add_argument('--rom-ld', action='append', default=[]); ap.add_argument('--held', default=None)
    A = ap.parse_args()
    held = set(json.load(open(A.held))) if A.held else set()
    bound = set(open(A.rom_bound).read().split())
    fns = ptsto.load_rom(A.rom_elf, bound, A.rom_ld)
    rows, nheld, nsame = [], 0, 0
    for f in fns:
        for a, ins in sorted(f.ins.items()):
            mn = ins['mn']
            if mn not in ptsto.LOADS and mn not in ptsto.STORES: continue
            lo = [s for t, s in ins['rel'] if t in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S')]
            if not lo: continue
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', ins['ops'][1]) if len(ins['ops']) == 2 else None
            if not m: continue
            imm = int(m[1])
            if imm == 0: nsame += 1; continue
            mm = re.fullmatch(r'(.+?)([+-]0x[0-9a-f]+)?', lo[0])
            nm, k = mm[1], int(mm[2], 16) if mm[2] else 0
            old = '%s%+#x' % (nm, k - imm) if k - imm else nm
            fname = f.name[4:] if f.name.startswith('rom:') else f.name
            if fname in held or nm in held: nheld += 1; continue
            rows.append((f.name, '%#x' % a, mn, 'store' if mn in ptsto.STORES else 'load', lo[0], old))
    print('# %s: %d ROM functions; %d LO12 load/store sites with imm 0 (unchanged); %d changed sites printed, %d held (count only)'
          % (os.path.basename(A.rom_elf), len(fns), nsame, len(rows), nheld))
    print('rom_fn\taddress\tmn\tkind\tfixed_target\told_target')
    for r in rows: print('\t'.join(r))

if __name__ == '__main__':
    main()
