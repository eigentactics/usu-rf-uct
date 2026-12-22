#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which arms of a branch site are reachable when one argument holds a given constant (small-sweep, 2026-12-22)?

For a body, an argument register REG and each constant C a call site passes (callconst.out), this runs
a forward constant propagation over the body's CFG (review-05's rd.py disassembly) from an entry state
where REG = C and every other register is unknown: li, mv, and addi of a known value give known values;
every other write gives unknown; calls make ra, t0-t6, a0-a7 unknown. A conditional branch whose two
operands are both known follows only the arm their values select; otherwise both arms. Joins keep a
register's value only where the incoming values agree. An indirect jump without a jump table fails
closed (every instruction reachable, nothing known).

The result over-approximates the executions: an arm reported unreachable for every caller constant is
unreachable in domain (given the caller census); an arm reported reachable is only a candidate path.

    python3 -B pathconst.py MEMBERS_DIR SPEC_JSON
SPEC_JSON: [[body, site, reg, [constants...]], ...]. Output: body, site, reg, constant, the arms the walk
reaches (or "site unreached"); no instruction text.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argtests  # noqa: E402
import callconst  # noqa: E402

U = None
CALLER_SAVED = callconst.CALLER_SAVED


def s32(x):
    x &= 0xffffffff
    return x - (1 << 32) if x >> 31 else x


def decide(mn, x, y):
    u = lambda v: v & 0xffffffff  # noqa: E731
    return {'beq': u(x) == u(y), 'bne': u(x) != u(y), 'blt': s32(x) < s32(y), 'bge': s32(x) >= s32(y), 'bltu': u(x) < u(y),
            'bgeu': u(x) >= u(y), 'beqz': u(x) == 0, 'bnez': u(x) != 0, 'bltz': s32(x) < 0, 'bgez': s32(x) >= 0,
            'blez': s32(x) <= 0, 'bgtz': s32(x) > 0, 'bgt': s32(x) > s32(y), 'ble': s32(x) <= s32(y),
            'bgtu': u(x) > u(y), 'bleu': u(x) <= u(y)}[mn]


def walk(member, fn, reg, const):
    ins, addrs, succ = callconst.cfg(member, fn)
    if succ is None:
        return ins, addrs, None
    IN = {addrs[0]: {reg: const & 0xffffffff}}   # review 94: values are 32-bit, masked
    work = collections.deque([addrs[0]])
    outs = {}
    while work:
        a = work.popleft()
        st = dict(IN[a])
        i = ins[a]
        ops = i['opsl']
        if i['call']:
            for r in CALLER_SAVED:
                st.pop(r, None)
        elif i['dest'] and i['dest'] != 'zero':
            d, mn, v = i['dest'], i['mn'], U
            if not i['rel']:
                val = lambda r: 0 if r == 'zero' else st.get(r)  # noqa: E731
                if mn == 'li' and len(ops) == 2:
                    v = callconst.imm(ops[1])
                    v = None if v is None else v & 0xffffffff
                elif mn == 'mv' and len(ops) == 2:
                    v = val(ops[1])
                elif mn == 'addi' and len(ops) == 3 and callconst.imm(ops[2]) is not None and val(ops[1]) is not None:
                    v = (val(ops[1]) + callconst.imm(ops[2])) & 0xffffffff
            if v is None:
                st.pop(d, None)
            else:
                st[d] = v
        targets = succ[a]
        if i.get('succ_kind') == 'cbr':
            regs = ops[:-1]
            vals = [0 if r == 'zero' else st.get(r) for r in regs]
            if all(v is not None for v in vals):
                taken = decide(i['mn'], vals[0], vals[1] if len(vals) > 1 else 0)
                k = addrs.index(a)
                nxt = addrs[k + 1] if k + 1 < len(addrs) else None
                targets = [i['target'] if taken else nxt]
        outs[a] = targets
        for t in targets:
            old = IN.get(t)
            new = st if old is None else {r: v for r, v in old.items() if st.get(r) == v}
            if old is None or new != old:
                IN[t] = new
                work.append(t)
    return ins, addrs, (IN, outs)


def main():
    mdir, spec = sys.argv[1], json.load(open(sys.argv[2]))
    for body, site, reg, consts in spec:
        member = argtests.member_of(mdir, body)
        for c in consts:
            ins, addrs, res = walk(member, body, reg, c)
            a = int(site, 16)
            if res is None:
                arms = 'unanalysable'
            elif a not in res[1]:
                arms = 'site unreached'
            else:
                arms = ' '.join(hex(t) for t in sorted(res[1][a]))
            print('%s\t%s\t%s\t%d\t%s' % (body, site, reg, c, arms))


if __name__ == '__main__':
    main()
