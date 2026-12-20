#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every relocation naming TARGET (its symbol, or its section symbol .text.TARGET) in every member of the
given archives, classified CALL (R_RISCV_CALL/_PLT on an auipc: the transfer is the jalr/jr 4 bytes on),
TAIL (R_RISCV_JAL/RVC_JUMP from another function) or REF (anything else: the address is taken), MID (a
reference from another section to any non-zero offset of .text.TARGET: a mid-body label, or the section
symbol plus a non-zero addend; review 52 C2), and for
CALL/TAIL sites guardnn.py's verdict for REG.

  python3 callers.py TARGET REG [--nn-entry FN=a0,...] ARCHIVE.a...
Prints one line per relocation; exit 0 only if there is no REF and every call site is NN."""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guardnn

target, reg = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
entry = {}
while args and args[0] == '--nn-entry':
    fn, regs = args[1].split('='); entry[fn] = regs.split(','); args = args[2:]
ok = True
def SECFUNCS(p):
    secs = {m.group(1): m.group(2) for m in re.finditer(r'\[\s*(\d+)\]\s+(\S+)',
            subprocess.run(['riscv32-esp-elf-readelf', '-SW', p], capture_output=True, text=True).stdout)}
    out = []
    for l in subprocess.run(['riscv32-esp-elf-readelf', '-sW', p], capture_output=True, text=True).stdout.splitlines():
        q = l.split()
        if len(q) >= 8 and q[0].endswith(':') and q[3] == 'FUNC' and q[6] in secs:
            out.append((secs[q[6]], q[7], int(q[1], 16), int(q[2], 0) if not q[2].startswith('0x') else int(q[2], 16)))
    return out
for ar in args:
    d = tempfile.mkdtemp(prefix='callers-')
    subprocess.run(['ar', 'x', os.path.abspath(ar)], cwd=d, check=True)
    for mem in sorted(os.listdir(d)):
        p = os.path.join(d, mem)
        # names at offset 0 of .text.TARGET in this member (aliases, local labels): a reference to any is
        # a reference to TARGET's entry
        names = {target, '.text.' + target}
        secs = {m.group(1): m.group(2) for m in re.finditer(r'\[\s*(\d+)\]\s+(\S+)',
                subprocess.run(['riscv32-esp-elf-readelf', '-SW', p], capture_output=True, text=True).stdout)}
        inner = set()   # symbols inside .text.TARGET at a non-zero offset (mid-body labels)
        for l in subprocess.run(['riscv32-esp-elf-readelf', '-sW', p], capture_output=True, text=True).stdout.splitlines():
            q = l.split()
            if len(q) >= 8 and q[0].endswith(':') and secs.get(q[6]) == '.text.' + target:
                (names if int(q[1], 16) == 0 else inner).add(q[7])
        rel = subprocess.run(['riscv32-esp-elf-readelf', '-rW', p], capture_output=True, text=True).stdout
        sec = None
        for l in rel.splitlines():
            m = re.match(r"Relocation section '\.rela(\S+)'", l)
            if m: sec = m.group(1); continue
            f = l.split()
            if len(f) < 5 or not re.fullmatch(r'[0-9a-f]{8}', f[0]): continue
            sym = f[4]
            # review 52 C2: a reference from any other section into the body at any offset other than 0
            # (a mid-body label, or the section symbol with a non-zero addend) is a possible entry with
            # untested registers: report MID and fail.
            add = int(f[6], 16) if len(f) > 6 and f[5] == '+' else 0
            if sec != '.text.' + target and (sym in inner or (sym == '.text.' + target and add != 0)):
                print('MID ', '%s:%s:%s+0x%x' % (os.path.basename(ar), mem, sec, int(f[0], 16)), f[2], sym, '+0x%x' % add)
                ok = False; continue
            if sym not in names: continue
            if len(f) > 5 and f[5] == '+' and int(f[6], 16) != 0 and sec == '.text.' + target: continue   # internal label use
            typ, off = f[2], int(f[0], 16)
            caller = sec[len('.text.'):] if sec and sec.startswith('.text.') else None
            if caller is None and sec and SECFUNCS is not None:
                # an IRAM/other code section holding a named function (e.g. .wifirxiram.N): the FUNC symbol
                # of that section whose [value, value+size) covers the relocation (strength-ht2)
                cov = [(n, v) for (sn, n, v, sz) in SECFUNCS(p) if sn == sec and v <= off < v + sz]
                if len(cov) == 1:
                    caller = cov[0][0]; off_in = off - cov[0][1]
                    if typ in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT'):
                        v, _ = guardnn.analyse(p, caller, off + 4, reg, entry.get(caller, []))   # objdump prints section offsets
                        print('CALL', '%s:%s:%s(%s)+0x%x' % (os.path.basename(ar), mem, sec, caller, off_in), reg, v); ok &= v == 'NN'
                        continue
            where = '%s:%s:%s+0x%x' % (os.path.basename(ar), mem, sec, off)
            if typ in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT') and caller:
                v, _ = guardnn.analyse(p, caller, off + 4, reg, entry.get(caller, []))
                print('CALL', where, reg, v); ok &= v == 'NN'
            elif typ in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP') and caller and not (caller == target and sym.startswith('.L')):
                v, _ = guardnn.analyse(p, caller, off, reg, entry.get(caller, []))
                print('TAIL', where, reg, v); ok &= v == 'NN'
            else:
                print('REF ', where, typ, sym); ok = False
sys.exit(0 if ok else 1)
