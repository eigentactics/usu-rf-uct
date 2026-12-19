#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewer 37: follow every 'addr' def of a data symbol's address to every instruction it reaches.

    RD=.../rd.py python3 -I followuse.py MEMBER.o FUNC DEF_OFF REG

For each instruction in FUNC at which the definition at DEF_OFF of REG reaches (before it runs),
classify how that instruction uses REG:
  STORE-BASE   s{b,h,w} x,off(REG)        -> a write to the object (FLAG)
  STORE-VALUE  s{b,h,w} REG,off(y)        -> the address escapes to memory (FLAG)
  LOAD-BASE    l* x,off(REG)              -> read only
  COPY/ARITH   other explicit use         -> derived pointer (FLAG: must be followed)
  ARG@CALL     call/tail call while REG is an argument register a0-a7 (FLAG)
  ARG@RET      ret while REG is a0/a1 (FLAG: returned)
Nothing flagged => the address is only used as a load base in this function.
"""
import importlib.util, os, re, sys
spec = importlib.util.spec_from_file_location('rd', os.environ['RD']); rd = importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
member, func, defoff, reg = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
ins, IN, *_ = rd.analyse(member, func)
ARGS = {f'a{i}' for i in range(8)}
flags = 0
for a, i in ins.items():
    ds = IN[a].get(reg, frozenset([('ENTRY', 0)]))
    if not any(k == 'DEF' and d == defoff for k, d in ds):
        continue
    ops = rd.oplist(i['ops']); mn = i['mn']
    is_call = i.get('call') or i.get('tail')
    kind = None
    if mn in ('sb', 'sh', 'sw') and len(ops) == 2:
        if re.search(r'\(%s\)' % reg, ops[1]): kind = 'STORE-BASE'
        elif ops[0] == reg: kind = 'STORE-VALUE'
    elif mn.startswith('l') and len(ops) == 2 and re.search(r'\(%s\)' % reg, ops[1]):
        kind = 'LOAD-BASE'
    elif is_call and reg in ARGS:
        kind = 'ARG@CALL'
    elif mn == 'ret' and reg in ('a0', 'a1'):
        kind = 'ARG@RET'
    elif reg in ops[1:] or (ops and ops[0] == reg and mn in rd.NODEST):
        kind = 'COPY/ARITH'
    if kind is None:
        continue
    flag = kind != 'LOAD-BASE'
    flags += flag
    print(f"{'FLAG ' if flag else '     '}{kind:12s} {func}+{a:#x}: {i['text'].split(chr(9), 1)[-1]}")
print(f"{func} def@{defoff:#x} {reg}: {flags} flagged use(s)")
