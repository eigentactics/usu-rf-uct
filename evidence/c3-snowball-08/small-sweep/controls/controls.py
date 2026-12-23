#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls and mutants for argtests.py, callconst.py and pathconst.py (review 94, 2026-12-22).

Assembles the reviewer's c94.S and c94b.S (one .text.<fn> section per function, no relaxation), runs the
three tools on them and compares every row with EXPECT below. Then makes seven mutant copies of the tools
(MUTANTS: a deliberate defect each) and requires each mutant to change at least one control row. Exit 0
only if the real tools match and every mutant is caught.

    python3 -B controls.py        (needs riscv32-esp-elf-as on PATH)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
GUARDNN = os.path.join(TOOLS, '../libnet80211/strength-ht/guardnn')

AT_SITES = {"at_call": ["0xa"], "at_load": ["0x2"], "at_copy": ["0xa"], "at_join": ["0x6"]}
CC_ROWS = """== pc_join 0x8 a0 exit=1
CALL ctl.a:c94.o:.text.cc_join+0x8 a0 NOT-NN
CALL ctl.a:c94.o:.text.cc_load+0x2 a0 NOT-NN
CALL ctl.a:c94.o:.text.cc_clob+0xa a0 NOT-NN
CALL ctl.a:c94.o:.text.cc_entry+0x0 a0 NOT-NN
CALL ctl.a:c94.o:.text.cc_addi+0x6 a0 NOT-NN
"""
PC_SPEC = [["pc_join", "0x8", "a0", [5]], ["pc_call", "0xc", "a0", [5]], ["pc_prune", "0x2", "a0", [5]],
           ["pc_loop", "0xc", "a0", [5]], ["pc_reach", "0x6", "a0", [5, 4]],
           ["pc_neg", "0x4", "a0", [-1]], ["pc_neg2", "0x6", "a0", [2047]]]
EXPECT = """at_call	0xa	other	{"a0": ["?"]}
at_copy	0xa	arg-zero	{"s1": "a1"}
at_join	0x6	other	{"a0": ["?", "a0"]}
at_load	0x2	other	{"a0": ["?"]}
== pc_join 0x8 a0
  CALL ctl.a:c94.o:cc_join+0x8 a0 = 1 | 2
  CALL ctl.a:c94.o:cc_load+0x2 a0 = ?
  CALL ctl.a:c94.o:cc_clob+0xa a0 = ?
  CALL ctl.a:c94.o:cc_entry+0x0 a0 = entry:a0
  CALL ctl.a:c94.o:cc_addi+0x6 a0 = 7
pc_join	0x8	a0	5	0xc 0xe
pc_call	0xc	a0	5	0x10 0x12
pc_prune	0x2	a0	5	0x8
pc_loop	0xc	a0	5	0x10 0x12
pc_reach	0x6	a0	5	site unreached
pc_reach	0x6	a0	4	0x8 0xa
pc_neg	0x4	a0	-1	0xa
pc_neg2	0x6	a0	2047	0xc
"""
# (file, [(text in the real tool, replacement), ...]): one defect each
MUTANTS = {
    "A1 argtests: calls keep caller-saved registers": ("argtests.py", [("            for r in CALLER_SAVED:\n                st[r] = frozenset('?')\n", "            pass\n")]),
    "A2 argtests: joins overwrite": ("argtests.py", [("new = st if old is None else {r: old.get(r, frozenset('?')) | st.get(r, frozenset('?'))\n                                          for r in set(old) | set(st)}", "new = st")]),
    "C1 callconst: joins overwrite": ("callconst.py", [("new = st if old is None else {r: old.get(r, Q) | st.get(r, Q) for r in set(old) | set(st)}", "new = st")]),
    "C2 callconst: calls keep caller-saved registers": ("callconst.py", [("            for r in CALLER_SAVED:\n                st[r] = Q\n", "            pass\n")]),
    "P1 pathconst: joins keep the old state": ("pathconst.py", [("new = st if old is None else {r: v for r, v in old.items() if st.get(r) == v}", "new = st if old is None else old")]),
    "P2 pathconst: calls keep caller-saved registers": ("pathconst.py", [("            for r in CALLER_SAVED:\n                st.pop(r, None)\n", "            pass\n")]),
    "P3 pathconst: beq/bne swapped": ("pathconst.py", [("'beq': u(x) == u(y), 'bne': u(x) != u(y)", "'beq': u(x) != u(y), 'bne': u(x) == u(y)")]),
    "P4 pathconst: the review-94 defect (unmasked li and entry value, raw equality)": ("pathconst.py", [
        ("'beq': u(x) == u(y), 'bne': u(x) != u(y)", "'beq': x == y, 'bne': x != y"),
        ("{reg: const & 0xffffffff}", "{reg: const}"),
        ("                    v = None if v is None else v & 0xffffffff\n", "")]),
}


def run_tools(tooldir, work):
    py = [sys.executable, '-B']
    env = dict(os.environ, PYTHONPATH=GUARDNN)
    out = []
    at = os.path.join(work, 'at.json')
    json.dump(AT_SITES, open(at, 'w'))
    # argtests prints the member name in column 4; drop it for comparison
    at_out = subprocess.run(py + [os.path.join(tooldir, 'argtests.py'), os.path.join(work, 'ctl.a'), at],
                            capture_output=True, text=True, env=env).stdout
    out.append(''.join('\t'.join(l.split('\t')[:3] + l.split('\t')[4:]) + '\n' for l in at_out.splitlines()))
    cc = os.path.join(work, 'cc.txt')
    open(cc, 'w').write(CC_ROWS)
    out.append(subprocess.run(py + [os.path.join(tooldir, 'callconst.py'), work, cc],
                              capture_output=True, text=True, env=env).stdout)
    pc = os.path.join(work, 'pc.json')
    json.dump(PC_SPEC, open(pc, 'w'))
    out.append(subprocess.run(py + [os.path.join(tooldir, 'pathconst.py'), os.path.join(work, 'ctl.a'), pc],
                              capture_output=True, text=True, env=env).stdout)
    return ''.join(out)


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as work:
        os.makedirs(os.path.join(work, 'ctl.a'))
        for s in ('c94', 'c94b'):
            subprocess.run(['riscv32-esp-elf-as', '-march=rv32imc', '-mno-relax', '-o',
                            os.path.join(work, 'ctl.a', s + '.o'), os.path.join(HERE, s + '.S')], check=True)
        real = run_tools(TOOLS, work)
        if real != EXPECT:
            bad += 1
            print('REAL TOOLS DIFFER FROM EXPECT:\n' + real)
        else:
            print('real tools: %d rows as expected' % len(EXPECT.splitlines()))
        for name, (f, edits) in MUTANTS.items():
            mdir = os.path.join(work, 'm')
            shutil.rmtree(mdir, ignore_errors=True)
            os.makedirs(mdir)
            for t in ('argtests.py', 'callconst.py', 'pathconst.py'):
                shutil.copy(os.path.join(TOOLS, t), mdir)
            src = open(os.path.join(mdir, f)).read()
            if any(src.count(old) != 1 for old, _ in edits):
                bad += 1
                print('mutant %s: patch text not found once' % name)
                continue
            for old, new in edits:
                src = src.replace(old, new)
            open(os.path.join(mdir, f), 'w').write(src)
            got = run_tools(mdir, work)
            caught = got != real
            bad += not caught
            print('mutant %s: %s' % (name, 'caught' if caught else 'NOT CAUGHT'))
    print('controls: %s' % ('pass' if not bad else 'FAIL (%d)' % bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
