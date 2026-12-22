#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM front end for ptsto.py (n80-pt-node, 2026-12-21): turns the Wi-Fi code of a C3 mask-ROM ELF
into ptsto function objects, so ROM-bound bodies are analysed instead of their unused flash copies.

Used through `ptsto.py --rom ELF --rom-live-ld FILE...`. The ROM has no relocations, so this module
synthesises the few that ptsto reads:

- `lui rd, C` becomes `addi rd, zero, 0` with R_RISCV_LO12_I `@abs+C`: the register holds the
  global atom ('G', '@abs', C). Every absolute address (ROM DRAM variables, the C3 ROM's data
  symbols, peripheral bases) lives in the one object `@abs`, at its absolute address, so offsets
  compose exactly. ptsto maps the flash relocations of ROM-linker-script data names (e.g.
  `net80211_funcs`, `g_ic_ptr`) to the same `@abs` addresses (`canon`), and treats
  `@abs`+addr(g_osi_funcs_p) as g_osi_funcs_p.
- `jal T` / `j T` (T outside the current function) get R_RISCV_JAL naming the callee: the ROM body
  at T (a `__call_*` jump-table stub is followed to its `j` target), `memcpy`/`memmove`/`memset`/
  `bzero` by name (ptsto models them), and `romext:NAME` for any other ROM code (an external callee:
  every tracked argument escapes).
- Address-taken ROM bodies: a start address formed by `lui`+`addi` in any ROM function, or present
  as an aligned data word in any non-executable ROM section, or a stub whose address is so formed.

Region: [GetAccess, esp_coex_rom_version_get), the pp + net80211 ROM code of every C3 revision
(checked by name in `load`). Conditional branches leaving their function are counted in `odd`
(ptsto drops such edges; the caller must check the count is 0)."""
import re, subprocess, collections

OBJDUMP = 'riscv32-esp-elf-objdump'; READELF = 'riscv32-esp-elf-readelf'
INS = re.compile(r'^\s*([0-9a-f]+):\t[0-9a-f ]+?\s*\t(\S+)\s*(.*)$')
FN = re.compile(r'^([0-9a-f]+) <([^>]+)>:')
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
MODELLED = {'memcpy', 'memmove', 'memset', 'bzero'}

def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def ops_of(s): s = re.sub(r'\s*<[^>]*>', '', s.split('#')[0]).strip(); return [o.strip() for o in s.split(',')] if s else []

def ld_names(paths):
    """name -> address for uncommented `name = 0x...;` lines of the given linker scripts."""
    out = {}
    for p in paths:
        txt = re.sub(r'/\*.*?\*/', '', open(p).read(), flags=re.S)
        for m in re.finditer(r'^\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*(0x[0-9a-fA-F]+)', txt, re.M):
            out[m[1]] = int(m[2], 16)
    return out

def load(elf, live_lds, Fn):
    syms = {}; byaddr = {}
    for l in sh(READELF, '-sW', elf).splitlines():
        q = l.split()
        if len(q) >= 8 and q[0].endswith(':') and q[3] == 'FUNC':
            a = int(q[1], 16); syms[q[7]] = a; byaddr.setdefault(a, q[7])
    lo, hi = syms['GetAccess'], syms['esp_coex_rom_version_get']
    # stubs: __call_X: j target
    stub = {}
    for l in sh(OBJDUMP, '-d', '--start-address=0x40000000', '--stop-address=0x40001d80', elf).splitlines():
        m = INS.match(l)
        if m and m[2] == 'j': stub[int(m[1], 16)] = int(ops_of(m[3])[0], 16)
    starts = sorted(a for a in byaddr if lo <= a < hi)
    ends = {a: (starts[i + 1] if i + 1 < len(starts) else hi) for i, a in enumerate(starts)}
    fns = {}
    for a in starts:
        f = Fn('ROM', byaddr[a], 'rom', a, ends[a]); f.bind = 'LOCAL'; fns[a] = f
    def owner(t):
        t = stub.get(t, t)
        return fns.get(t)
    def callee_name(t):
        g = owner(t)
        if g is not None: return g.name
        n = byaddr.get(stub.get(t, t)) or byaddr.get(t) or ('0x%x' % t)
        return n if n in MODELLED else 'romext:' + n
    taken = set(); odd = []
    cur = None
    dis = sh(OBJDUMP, '-d', '--start-address=0x%x' % lo, '--stop-address=0x%x' % hi, elf).splitlines()
    luiv = {}
    for l in dis:
        m = FN.match(l)
        if m:
            cur = fns.get(int(m[1], 16)); luiv = {}
            continue
        m = INS.match(l)
        if not m or cur is None: continue
        a = int(m[1], 16); mn = m[2]; o = ops_of(m[3]); rel = []
        if not (cur.lo <= a < cur.hi): continue
        if mn == 'lui':
            v = (int(o[1], 16) << 12) & 0xffffffff
            luiv[o[0]] = v
            cur.ins[a] = dict(a=a, mn='addi', ops=[o[0], 'zero', '0'], rel=[('R_RISCV_LO12_I', '@abs+0x%x' % v)])
            continue
        if mn == 'addi' and len(o) == 3 and o[1] in luiv:
            t = (luiv[o[1]] + int(o[2])) & 0xffffffff
            if t in fns or t in stub: taken.add(owner(t).name if owner(t) else None)
        # luiv is never invalidated inside a function: a stale pairing can only add a taken body
        if mn in ('jal', 'j') and o:
            t = int(o[-1], 16)
            if not (cur.lo <= t < cur.hi): rel.append(('R_RISCV_JAL', callee_name(t)))
        elif mn in CBR:
            t = int(o[-1], 16)
            if not (cur.lo <= t < cur.hi): odd.append((cur.name, hex(a), l.strip()))
        cur.ins[a] = dict(a=a, mn=mn, ops=o, rel=rel)
    # data words
    for l in sh(READELF, '-SW', elf).splitlines():
        m = re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)\s+\S+\s*(\S*)', l)
        if not m or 'X' in m[4] or int(m[3], 16) == 0 or m[1] in ('.comment',) or m[1].startswith('.debug'): continue
        try: dump = sh(OBJDUMP, '-s', '-j', m[1], elf)
        except subprocess.CalledProcessError: continue
        words = []
        for dl in dump.splitlines():
            dm = re.match(r'^ ([0-9a-f]{4,8}) ((?:[0-9a-f]{2,8} ?){1,4})', dl)
            if not dm: continue
            base = int(dm[1], 16); hx = ''.join(dm[2].split())
            for i in range(0, len(hx) - 7, 8):
                if (base + i // 2) % 4 == 0:
                    words.append(int.from_bytes(bytes.fromhex(hx[i:i + 8]), 'little'))
        for w in words:
            if w in fns or w in stub:
                g = owner(w)
                if g is not None: taken.add(g.name)
    taken.discard(None)
    live = {}
    for n, addr in ld_names(live_lds).items():
        g = owner(addr) if addr in stub or addr in fns else None
        if g is not None: live[n] = g
    data = {n: addr for n, addr in ld_names(live_lds).items() if addr < 0x40000000}
    return list(fns.values()), {g.name for g in fns.values() if g.name in taken}, live, data, odd
