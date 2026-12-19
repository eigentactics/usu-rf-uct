#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 06 (infeasible-review-06); shipped unchanged otherwise.
"""Backward-slice checker (review 06).

For a branch site `beqz/bnez R` in a function of a relocatable RV32 object,
walk every predecessor path backwards until R's definition.  Accept a path
only if R is defined by `lw R,0(X)` carrying R_RISCV_LO12_I g_osi_funcs_p
(addend 0) and X in turn is defined, on every path, by `lui X` with
R_RISCV_HI20 g_osi_funcs_p (addend 0).  `mv` copies are followed.  Calls
clobber a0-a7, t0-t6, ra.  Reaching function entry, an unknown instruction,
or any other definition rejects.  Jump tables: every indirect `jr` that is
not a tail call is treated as a predecessor of every label in this
function's section referenced from any non-text relocation (over-approx).
"""
import re, subprocess, sys, json, os
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

OBJDUMP = 'riscv32-esp-elf-objdump'
G = 'g_osi_funcs_p'
CALLER_SAVED = {f'a{i}' for i in range(8)} | {f't{i}' for i in range(7)} | {'ra'}
ABI = {'x0': 'zero', 'x1': 'ra', 'x2': 'sp', 'x8': 's0', 'fp': 's0'}

BRANCH2 = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'bgt', 'ble', 'bgtu', 'bleu'}
BRANCH1 = {'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz'}
NODEF = {'sw', 'sh', 'sb', 'nop', 'fence', 'fence.i', 'ecall', 'ebreak',
         'csrw', 'csrs', 'csrc', 'csrwi', 'csrsi', 'csrci', 'unimp', 'c.unimp'}
RDFIRST = {'lui', 'auipc', 'addi', 'slti', 'sltiu', 'xori', 'ori', 'andi',
           'slli', 'srli', 'srai', 'add', 'sub', 'sll', 'slt', 'sltu', 'xor',
           'srl', 'sra', 'or', 'and', 'lb', 'lh', 'lw', 'lbu', 'lhu', 'mul',
           'mulh', 'mulhsu', 'mulhu', 'div', 'divu', 'rem', 'remu', 'li', 'mv',
           'neg', 'not', 'seqz', 'snez', 'sltz', 'sgtz', 'zext.b', 'csrr',
           'csrrw', 'csrrs', 'csrrc', 'csrrwi', 'csrrsi', 'csrrci', 'lr.w',
           'sc.w', 'amoswap.w', 'amoadd.w', 'amoxor.w', 'amoand.w', 'amoor.w',
           'amomin.w', 'amomax.w', 'amominu.w', 'amomaxu.w', 'rdcycle',
           'rdtime', 'frcsr'}
for m in list(RDFIRST):
    if m.startswith('amo') or m in ('lr.w', 'sc.w'):
        for s in ('.aq', '.rl', '.aqrl'):
            RDFIRST.add(m + s)

INS_RE = re.compile(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$')
REL_RE = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)$')


def reg(x):
    x = x.strip()
    return ABI.get(x, x)


class Ins:
    def __init__(self, pc, raw, mn, ops):
        self.pc, self.size, self.mn = pc, len(raw) // 2, mn
        self.ops = [o.strip() for o in ops.split('#')[0].split(',')] if ops.split('#')[0].strip() else []
        self.text = f'{mn} {ops.split("#")[0].strip()}'.strip()
        self.relocs = []  # (type, sym, addend)


def parse_reloc_sym(s):
    m = re.match(r'^(.*?)([+-]0x[0-9a-f]+)?$', s)
    return m.group(1), int(m.group(2), 16) if m.group(2) else 0


class Func:
    def __init__(self, obj, name, ins=None):
        self.obj, self.name = obj, name
        self.ins = ins if ins is not None else self._disasm()
        self.by_pc = {i.pc: i for i in self.ins}
        self._symtab()
        self._cfg()

    def _disasm(self):
        out = subprocess.run([OBJDUMP, '-dr', f'--disassemble={self.name}', self.obj],
                             capture_output=True, text=True, check=True).stdout
        ins, cur, insec = [], None, False
        for line in out.splitlines():
            if line.startswith(f'Disassembly of section .text.{self.name}:'):
                insec = True; continue
            if line.startswith('Disassembly of section'):
                insec = False; continue
            if not insec:
                continue
            m = INS_RE.match(line)
            if m:
                cur = Ins(int(m.group(1), 16), m.group(2), m.group(3), m.group(4))
                ins.append(cur); continue
            m = REL_RE.match(line)
            if m and cur is not None:
                assert int(m.group(1), 16) == cur.pc, line
                s, a = parse_reloc_sym(m.group(3))
                cur.relocs.append((m.group(2), s, a))
        assert ins, self.name
        return ins

    def _symtab(self):
        secname = f'.text.{self.name}'
        with open(self.obj, 'rb') as f:
            e = ELFFile(f)
            self.secidx = [i for i, s in enumerate(e.iter_sections()) if s.name == secname][0]
            st = e.get_section_by_name('.symtab')
            syms = list(st.iter_symbols())
            self.labels = {s.name: s['st_value'] for s in syms
                           if s['st_shndx'] == self.secidx and s.name}
            # jump table targets: non-text relocations pointing into our section
            self.jt_targets = set()
            for s in e.iter_sections():
                if isinstance(s, RelocationSection):
                    tgt = e.get_section(s['sh_info'])
                    if tgt.name.startswith('.text'):
                        continue
                    for r in s.iter_relocations():
                        sym = syms[r['r_info_sym']]
                        if sym['st_shndx'] == self.secidx:
                            self.jt_targets.add(sym['st_value'] + r['r_addend'])

    def target(self, i):
        for t, s, a in i.relocs:
            if t in ('R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP'):
                if s in self.labels:
                    return self.labels[s] + a
                return None  # external (call / tail)
        # no relocation: fall back to printed target
        m = re.match(r'^([0-9a-f]+)', i.ops[-1])
        return int(m.group(1), 16) if m else None

    def kind(self, idx):
        i = self.ins[idx]
        mn = i.mn
        if mn in BRANCH1 | BRANCH2:
            return 'branch'
        if mn == 'j':
            return 'jump'
        if mn == 'jal':
            return 'call' if self.target(i) is None or len(i.ops) == 1 and i.ops[0] != 'zero' else 'call'
        if mn == 'ret' or (mn == 'jr' and reg(i.ops[0]) == 'ra'):
            return 'ret'
        if mn == 'jr':
            prev = self.ins[idx - 1] if idx else None
            if prev and prev.mn == 'auipc' and any(t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT') for t, _, _ in prev.relocs):
                return 'tail'
            return 'ijump'
        if mn == 'jalr':
            return 'call'
        return 'plain'

    def _cfg(self):
        self.preds = {i.pc: [] for i in self.ins}
        ijumps = []
        end = self.ins[-1].pc + self.ins[-1].size
        for k, i in enumerate(self.ins):
            kd = self.kind(k)
            nxt = i.pc + i.size
            succ = []
            if kd in ('plain', 'call', 'branch'):
                succ.append(nxt)
            if kd in ('branch', 'jump'):
                t = self.target(i)
                assert t is not None, (self.name, i.text)
                succ.append(t)
            if kd == 'ijump':
                ijumps.append(i.pc)
            for s in succ:
                if s in self.preds:
                    self.preds[s].append(i.pc)
                else:
                    assert s == end, (self.name, hex(i.pc), hex(s))
        for t in self.jt_targets:
            if t in self.preds:
                for p in ijumps:
                    self.preds[t].append(p)
        self.ijumps = ijumps

    def defs(self, k):
        """Return set of registers written by instruction index k, or None for unknown."""
        i = self.ins[k]
        kd = self.kind(k)
        if kd == 'call':
            return set(CALLER_SAVED)
        if kd in ('branch', 'jump', 'ret', 'tail', 'ijump'):
            return set()
        if i.mn in NODEF:
            return set()
        if i.mn in RDFIRST:
            return {reg(i.ops[0])}
        return None


def hit_g(i, rtype):
    return [(t, s, a) for t, s, a in i.relocs if t == rtype and s == G]


def slice_reg(f, start_pcs, r, mode, trail, depth=0):
    """Walk backwards from the predecessor pcs in start_pcs looking for r's definition.
    mode 'val': want lw r,0(X) LO12_I G; mode 'base': want lui r HI20 G.
    Returns (ok, list of path-definition descriptions)."""
    idx = {i.pc: k for k, i in enumerate(f.ins)}
    work = [(pc, r, mode) for pc in start_pcs]
    seen = set()
    ok, notes = True, []
    if not start_pcs:
        return False, [f'{r}: no predecessor (entry reached)']
    while work:
        pc, cr, cm = work.pop()
        if (pc, cr, cm) in seen:
            continue
        seen.add((pc, cr, cm))
        k = idx[pc]
        i = f.ins[k]
        d = f.defs(k)
        if d is None:
            ok = False; notes.append(f'{pc:#x} unknown insn {i.text!r} (fail closed)'); continue
        if cr not in d:
            ps = f.preds[pc]
            if not ps:
                ok = False; notes.append(f'{cr} live-in at function entry via {pc:#x}')
            for p in ps:
                work.append((p, cr, cm))
            continue
        # i defines cr
        if f.kind(k) == 'call':
            ok = False; notes.append(f'{pc:#x} call clobbers {cr} ({i.text})'); continue
        if i.mn == 'mv' and len(i.ops) == 2 and [x for x in i.relocs if x[0] != 'R_RISCV_RELAX']:
            ok = False; notes.append(f'{pc:#x} REJECT def of {cr}: relocated addi shown as mv: {i.text} relocs={i.relocs}'); continue
        if i.mn == 'mv' and len(i.ops) == 2:
            src = reg(i.ops[1])
            notes.append(f'{pc:#x} mv {cr}<-{src}')
            ps = f.preds[pc]
            if not ps:
                ok = False; notes.append(f'{src} live-in at entry via mv {pc:#x}')
            for p in ps:
                work.append((p, src, cm))
            continue
        if cm == 'val':
            m = re.match(r'^(-?\d+)\((\w+)\)$', i.ops[1]) if i.mn == 'lw' and len(i.ops) == 2 else None
            lo = hit_g(i, 'R_RISCV_LO12_I')
            if m and int(m.group(1)) == 0 and len(lo) == 1 and lo[0][2] == 0 \
                    and len([x for x in i.relocs if x[0] != 'R_RISCV_RELAX']) == 1:
                base = reg(m.group(2))
                bok, bn = slice_reg(f, f.preds[pc], base, 'base', trail, depth + 1)
                notes.append(f'{pc:#x} lw {cr},0({base}) LO12_I {G}; base: ' + '; '.join(bn))
                if not bok:
                    ok = False
                continue
            ok = False
            notes.append(f'{pc:#x} REJECT def of {cr}: {i.text} relocs={i.relocs}')
            continue
        else:
            hi = hit_g(i, 'R_RISCV_HI20')
            if i.mn == 'lui' and len(hi) == 1 and hi[0][2] == 0 \
                    and len([x for x in i.relocs if x[0] != 'R_RISCV_RELAX']) == 1:
                notes.append(f'{pc:#x} lui {cr} HI20 {G}')
                continue
            ok = False
            notes.append(f'{pc:#x} REJECT base def of {cr}: {i.text} relocs={i.relocs}')
    return ok, notes


def check_site(f, site):
    k = {i.pc: k for k, i in enumerate(f.ins)}.get(site)
    if k is None:
        return 'REJECT', None, None, 'site is not an instruction boundary'
    i = f.ins[k]
    if i.mn not in ('beqz', 'bnez'):
        return 'REJECT', None, None, f'site insn is {i.text}'
    r = reg(i.ops[0])
    t = f.target(i)
    ft = i.pc + i.size
    null_arm = ('taken->%#x' % t) if i.mn == 'beqz' else ('fallthrough->%#x' % ft)
    ok, notes = slice_reg(f, f.preds[site], r, 'val', [])
    return ('APPROVE' if ok else 'REJECT'), r, null_arm, ' | '.join(notes)


_cache = {}


def get_func(obj, name):
    if (obj, name) not in _cache:
        _cache[(obj, name)] = Func(obj, name)
    return _cache[(obj, name)]
