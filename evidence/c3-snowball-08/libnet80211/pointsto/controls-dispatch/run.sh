#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Dispatch (--dispatch) and guard (--ctx-guard) controls (n80-proofs2). See d.S and dbad.S.
#  without either option: h1 is leaky (the message escapes into the unresolved table call), so ext;
#    g_callee is ext (called from the entry c_g); t1/t2 are ext.
#  --dispatch dispatch.json: both sites applied, ESC empty; h1, h2, t1, t2 run only on task_main.
#  with dbad.S (an entry stores X into g_tab+4): the table site is void and t1/t2 are ext again.
#  dispatch-short.json (census lacks h1, which the run observes): the site is void.
#  --ctx-guard c_g+0x12=task:task_main: g_callee only task:task_main; ng_callee (unguarded) stays ext.
#  registration table (dreg.S, reg.json): r1, stored into an escaped table at its census writer, is ext without the
#    census and task:task_reg with it; dregbad.S (a non-writer store of r2) voids the table and r1 leaks again;
#    dregx.S registers an outside handler (X) at a writer site: the dispatcher is applied as an outside call plus r1,
#    so r1 gets task:task_reg and, through the outside call's argument registers (a5 holds the target), ext;
#    reg-tab.json registers g_tab by its exact contents (no writers): t1/t2 task-only; dbad.S's exact-offset X voids it.
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for s in d dbad dreg dregbad dregx; do riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/$s.o" $s.S || exit 1; done
PT=${PT:-..}
run() { python3 "$PT/ptsto.py" --osi-arity osi.json --entry-list entries.txt --alloc msg=372:24 --channels --contexts-out "$D/c.json" "$@" 2>/dev/null; }
ctx() { python3 -c "import json; c=json.load(open('$D/c.json'))['contexts']; print(' '.join('%s=%s' % (n, ','.join(c.get(n, []))) for n in '$1'.split()))"; }
fail=0
check() { if [[ $2 == "$3" ]]; then echo "ok   $1: [$2]"; else echo "FAIL $1: got [$2] want [$3]"; fail=1; fi; }
run "$D/d.o" >/dev/null
check 'plain' "$(ctx 'h1 t1 g_callee ng_callee')" 'h1=ext t1=ext g_callee=ext ng_callee=ext'
out=$(run --dispatch dispatch.json "$D/d.o")
check 'dispatch status' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'd_msg+0x2=applied d_tab+0x12=applied'
check 'dispatch ESC' "$(sed -n 's/^## ESC (tracked atoms that reached untracked memory): //p' <<<"$out")" '[]'
check 'dispatch contexts' "$(ctx 'h1 h2 t1 t2')" 'h1=task:task_main h2=task:task_main t1=task:task_main t2=task:task_main'
out=$(run --dispatch dispatch.json "$D/d.o" "$D/dbad.o")
check 'table void' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'd_msg+0x2=applied d_tab+0x12=void'
check 'table void contexts' "$(ctx 't1 t2')" 't1=ext,task:task_main t2=ext,task:task_main'
out=$(run --dispatch dispatch-short.json "$D/d.o")
check 'census void' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'd_msg+0x2=void'
out=$(run --ctx-guard c_g+0x12=task:task_main "$D/d.o")
check 'guard' "$(awk -F'\t' '/^GUARD/{print $2"="$4}' <<<"$out" | xargs)" 'c_g+0x12=g_callee'
check 'guard contexts' "$(ctx 'g_callee ng_callee')" 'g_callee=task:task_main ng_callee=ext'
out=$(run --alloc reg=372:32 "$D/dreg.o"); check 'reg plain' "$(ctx 'r1')" 'r1=ext'
out=$(run --alloc reg=372:32 --dispatch reg.json "$D/dreg.o")
check 'reg applied' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'task_reg+0xa=applied'
check 'reg contexts' "$(ctx 'r1')" 'r1=task:task_reg'
out=$(run --alloc reg=372:32 --dispatch reg.json "$D/dreg.o" "$D/dregbad.o")
check 'reg void' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'task_reg+0xa=void'
check 'reg void contexts' "$(ctx 'r1 r2')" 'r1=ext r2=ext'
out=$(run --alloc reg=372:32 --dispatch reg-x.json "$D/dreg.o" "$D/dregx.o")
check 'reg outside' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3"="$4}' <<<"$out" | xargs)" 'task_reg+0xa=applied=1 registered, plus outside handlers'
check 'reg outside contexts' "$(ctx 'r1')" 'r1=ext,task:task_reg'
out=$(run --dispatch reg-tab.json "$D/d.o")
check 'reg table' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'd_tab+0x12=applied'
check 'reg table contexts' "$(ctx 't1 t2')" 't1=task:task_main t2=task:task_main'
out=$(run --dispatch reg-tab.json "$D/d.o" "$D/dbad.o")
check 'reg table void' "$(awk -F'\t' '/^DISPATCH/{print $2"="$3}' <<<"$out" | xargs)" 'd_tab+0x12=void'
# mutant: a guard model that lets every context through must fail the guard check
mkdir -p "$D/m"; cp ../ptsto.py ../channels.py "$D/m/"
sed -i 's/                        if c == gc or c == .ext.: add(j, gc, byid\[i\].name)/                        add(j, c, byid[i].name)/' "$D/m/channels.py"
if cmp -s ../channels.py "$D/m/channels.py"; then echo "FAIL mutant: sed did not apply"; fail=1
else PT="$D/m" run --ctx-guard c_g+0x12=task:task_main "$D/d.o" >/dev/null
     got=$(ctx 'g_callee'); [[ $got == 'g_callee=task:task_main' ]] && { echo "FAIL mutant not caught: [$got]"; fail=1; } || echo "ok   mutant (guard passes every context) caught: [$got]"; fi
# mutant: writer stores not registered (the census sees nothing) must fail the reg checks
mkdir -p "$D/m2"; cp ../ptsto.py ../channels.py "$D/m2/"
sed -i "s/s.REGC\[t\].add(id(g)); s.k.bump(('REG', t))/pass/g" "$D/m2/channels.py"
if cmp -s ../channels.py "$D/m2/channels.py"; then echo "FAIL mutant 2: sed did not apply"; fail=1
else PT="$D/m2" run --alloc reg=372:32 --dispatch reg.json "$D/dreg.o" >/dev/null
     got=$(ctx 'r1'); [[ $got == 'r1=task:task_reg' ]] && { echo "FAIL mutant 2 not caught: [$got]"; fail=1; } || echo "ok   mutant 2 (writers not registered) caught: [$got]"; fi
exit $fail
