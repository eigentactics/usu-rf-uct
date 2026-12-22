#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack controls (ptsto.py --stack-summaries, stackuse.py; scenarios in c_stack.S). Needs riscv32-esp-elf
# binutils on PATH. Each check runs without and with the option; four mutants of the implementation must each
# fail at least one check.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for c in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/c$c.o" c_stack.S || exit 1; done
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=3 --defsym SPILL=28 -o "$D/c3b.o" c_stack.S || exit 1
echo '{"360": ["_wifi_malloc", 1, false], "372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
checks() {   # $1: directory holding ptsto.py and stackuse.py; prints ok/FAIL lines
    local PT=$1
    run() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 "$@" 2>/dev/null; }
    # ESCAPE reasons whose sites include caller, as words
    cesc() { run --field node:0:4 "$@" | awk -F'\t' '/^ESCAPE/ && $4 ~ /'"'"'caller'"'"'/{print $2}' | sort -u | xargs; }
    writers() { run "$@" | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || echo "FAIL $1: [$2] lacks $3"; }
    lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || echo "FAIL $1: [$2] has $3"; }
    S=--stack-summaries
    # negative (hostap_input pattern): the frame escapes without the option, not with it
    has  'neg base'  "$(cesc "$D/c1.o")" stack-escape
    lacks 'neg'      "$(cesc $S "$D/c1.o")" stack-escape
    e=$(run --field node:0:4 $S "$D/c1.o" | sed -n 's/^## ESC (tracked atoms that reached untracked memory): //p')
    [[ $e == '[]' ]] && echo "ok   neg: ESC empty" || echo "FAIL neg: ESC $e"
    s=$(run $S "$D/c1.o" | awk -F'\t' '/^STACK/{print $3":"$4}')
    [[ $s == 'get_mac:refined:reads=-:writes=-24..-18' ]] && echo "ok   neg: STACK $s" || echo "FAIL neg: STACK [$s]"
    g=$(PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr "$D/c1.o" 2>&1 >/dev/null | grep -c 'G-ESC .*g_obj')
    [[ $g == 1 ]] && echo "ok   neg base --fnptr: g_obj escapes (spill-to-escaped-stack)" || echo "FAIL neg base --fnptr: g_obj G-ESC count $g"
    g=$(PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr $S "$D/c1.o" 2>&1 >/dev/null | grep -c 'G-ESC .*g_obj')
    [[ $g == 0 ]] && echo "ok   neg --fnptr: g_obj does not escape" || echo "FAIL neg --fnptr: g_obj G-ESC count $g"
    # positives: retain (stored into a global), indirect call, returned and kept: the frame still escapes
    has  'retain'    "$(cesc $S "$D/c2.o")" stack-escape
    has  'indirect'  "$(cesc $S "$D/c5.o")" stack-escape
    has  'ret-kept'  "$(cesc $S "$D/c4.o")" stack-escape
    # the callee reads the node's slot: the node escapes (stack-read); reading another slot does not
    has  'read'      "$(cesc $S "$D/c3b.o")" stack-read:rd
    lacks 'read-other' "$(cesc $S "$D/c3.o")" stack-read:rd
    lacks 'read-other' "$(cesc $S "$D/c3.o")" stack-escape
    # write join: what wr stores into the frame is X | ESC, so the reload through it is a node+40 writer
    has  'write base' "$(writers --field node:40:4 "$D/c6.o")" caller
    has  'write'      "$(writers --field node:40:4 $S "$D/c6.o")" caller
    lacks 'write'     "$(cesc $S "$D/c6.o")" stack-escape
    # an unknown-offset stack address in a register the callee ignores
    has  'unused base' "$(cesc "$D/c8.o")" stack-escape
    lacks 'unused'     "$(cesc $S "$D/c8.o")" stack-escape
    # returned in a1 only, a0 kept
    lacks 'ret-a1'     "$(cesc $S "$D/c9.o")" stack-escape
    # a1 liveness after a call that returns the address in a1
    has  'a1-read'      "$(cesc $S "$D/c10.o")" stack-escape
    lacks 'a1-dead'     "$(cesc $S "$D/c11.o")" stack-escape
    has  'a1-callee'    "$(cesc $S "$D/c12.o")" stack-escape
    has  'a1-pass'      "$(cesc $S "$D/c13.o")" stack-escape
    # indirect calls resolved through --fnptr's function atoms
    has  'ind base'     "$(cesc $S "$D/c14.o")" stack-escape
    lacks 'ind-fnptr'   "$(cesc $S --fnptr "$D/c14.o")" stack-escape
    has  'ind-keep'     "$(cesc $S --fnptr "$D/c15.o")" stack-escape
    # the same through a heap table filled by an init function analysed later (pp_wdev_funcs shape)
    H="--fnptr --auto-alloc --zero-init"
    has  'heap base'    "$(cesc $S "$D/c16.o")" stack-escape
    lacks 'heap-fnptr'  "$(cesc $S $H "$D/c16.o")" stack-escape
    has  'heap-keep'    "$(cesc $S $H "$D/c17.o")" stack-escape
    # OS-adapter slots pass only their declared arguments
    has  'osi base'     "$(cesc $S "$D/c18.o")" stack-escape
    lacks 'osi-arity'   "$(cesc $S --fnptr "$D/c18.o")" stack-escape
    has  'osi-a0'       "$(cesc $S --fnptr "$D/c19.o")" stack-escape
    # memcpy into the frame (shared path): the copied pointer is in the slot
    has  'copy base' "$(writers --field node:40:4 "$D/c7.o")" caller
    has  'copy'      "$(writers --field node:40:4 $S "$D/c7.o")" caller
}
out=$(checks ..); echo "$out"
fail=0; grep -q '^FAIL' <<<"$out" && fail=1
# mutants: each must fail at least one check
mutant() {   # $1 name, $2 file, $3 python expression applied to the source text s
    local M="$D/m_$1"; mkdir -p "$M"; cp ../*.py "$M/"
    python3 - "$M/$2" "$3" <<'PY' || { echo "FAIL mutant $1: did not apply"; return 1; }
import sys; p, expr = sys.argv[1], sys.argv[2]; s = open(p).read(); t = eval(expr)
assert t != s, 'no change'; open(p, 'w').write(t)
PY
    local n; n=$(checks "$M" | grep -c '^FAIL')
    if [[ $n -gt 0 ]]; then echo "ok   mutant $1: $n check(s) fail"; else echo "FAIL mutant $1: every check passes"; return 1; fi
}
mutant no-store-retain stackuse.py "s.replace(\"retain(i, 'stored at ' + site)\", 'None')" || fail=1
mutant no-read-escape  ptsto.py    "s.replace(\"for k, gn in rk: esc_add(M[k], 'stack-read:' + gn)\", 'pass')" || fail=1
mutant no-write-join   ptsto.py    "s.replace('for k in range(lo_ - 3, hi_): M[k] = join(M.get(k, frozenset({X})), wv)', 'pass')" || fail=1
mutant no-copy-slots   ptsto.py    "s.replace('for k in range(x[1] - 3, x[1] + n_): M[k] = join(M.get(k, frozenset({X})), cv)', 'pass')" || fail=1
mutant dead-ret        stackuse.py "s.replace('return s.LA.get(id(f), {}).get(a, (True, True))', 'return (False, False)')" || fail=1
mutant ind-calls-nothing stackuse.py "s.replace('r2 = apply_callee(g, R, site); rets = (rets[0] | r2[0], rets[1] | r2[1])', 'pass')" || fail=1
mutant no-ind-report   ptsto.py    "s.replace('if SU.note_indirect(f, a, r_): bump((\\'SU\\',))', 'pass')" || fail=1
mutant callees-read-nothing stackuse.py "s.replace('return S.USE[id(g)], S.PASS[id(g)]', 'return frozenset(), frozenset()')" || fail=1
mutant osi-no-retain   stackuse.py "s.replace(\"for i in params(v(r)): retain(i, 'osi %s at %s'\", \"for i in (): retain(i, 'osi %s at %s'\")" || fail=1
mutant no-ret-stack    ptsto.py    "s.replace('if sref is not True and sref:', 'if False:')" || fail=1
exit $fail
