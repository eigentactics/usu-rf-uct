#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-channels controls (ptsto.py --channels). Needs riscv32-esp-elf binutils on PATH.
#  a: the node sent on g_q reaches exactly its two receivers (task_main -> c_handler, and c_rogue, the
#     unexpected consumer, which must be reported); the timer callback t_cb and the resolved indirect
#     target r_cb get it; c_other_q (other queue) and r_other (never called) do not; ESC stays empty;
#     only task_main, c_handler and h_only run only on task_main (h_shared is also called from c_post).
#     The slot table lists g_cb -> r_cb and g_cb2 -> r_other.
#  a without --channels: the old model loses the node into ESC through the OS-adapter slots.
#  b: event data, an unresolved indirect call, a store to a global defined outside and a pointer return
#     to outside callers are escapes; a scalar-declared return is not.
#  mutants: a channels.py whose receive drops the channel contents, and one that delivers a queue's
#     contents to every receiver (no handle identity), must each fail a check above.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for s in ch chb; do riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/$s.o" $s.S || exit 1; done
PT=${PT:-..}
run() { python3 "$PT/ptsto.py" --osi-arity osi.json --entry-list entries.txt --alloc node=372:1008 --field node:0:4 "$@" 2>/dev/null; }
fail=0
check() { if [[ $2 == "$3" ]]; then echo "ok   $1: [$2]"; else echo "FAIL $1: got [$2] want [$3]"; fail=1; fi; }
out=$(run --channels --contexts-out "$D/ctx.json" "$D/ch.o")
check 'a writers' "$(awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' <<<"$out" | sort -u | xargs)" 'c_handler c_rogue r_cb t_cb'
check 'a ESC' "$(sed -n 's/^## ESC (tracked atoms that reached untracked memory): //p' <<<"$out")" '[]'
check 'a only-task' "$(python3 -c "import json,sys; print(' '.join(json.load(open('$D/ctx.json'))['only'].get('task:task_main', [])))")" 'c_handler h_only task_main'
check 'a timer root' "$(python3 -c "import json,sys; print(' '.join(json.load(open('$D/ctx.json'))['roots'].get('esp_timer', [])))")" 't_cb'
check 'a slot table' "$(awk -F'\t' '/^SLOT/{print $3"="$4}' <<<"$(run --channels "$D/ch.o")" | xargs)" 'ch.o:.bss.g_cb+0=r_cb ch.o:.bss.g_cb2+0=r_other'
check 'a with pt-types options' "$(run --channels --exact-ret --auto-alloc --zero-init --copy-exact --merge-writes "$D/ch.o" | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)" 'c_handler c_rogue r_cb t_cb'
check '--channels with --fnptr refused' "$(run --channels --fnptr "$D/ch.o" >/dev/null 2>&1; echo $?)" '2'
out=$(run "$D/ch.o")
check 'a (no channels) ESC' "$(sed -n 's/^## ESC (tracked atoms that reached untracked memory): //p' <<<"$out")" "[\"('T', 'node', None)\"]"
out=$(run --channels "$D/chb.o")
check 'b escapes' "$(awk -F'\t' '/^ESCAPE/{print $2}' <<<"$out" | grep -x 'event-copy\|indirect-ext\|store-to-outside-global\|store-through-untracked' | sort | xargs)" 'event-copy indirect-ext store-through-untracked store-to-outside-global'
check 'b return-to-outside sites' "$(awk -F'\t' '$2=="return-to-outside"{print $4}' <<<"$out" | grep -o "'c_ret[ps]'" | sort -u | xargs)" 'c_retp'
# mutants (run on copies; each must make the a-checks fail)
for m in drop noid; do
    mkdir -p "$D/$m"; cp ../ptsto.py ../channels.py "$D/$m/"
    case $m in
        drop) sed -i 's/for o, w in s.CH\[q\[1\]\].items(): val\[o\] |= w/pass/' "$D/$m/channels.py";;
        noid) sed -i "s/qs = \[x for x in H if isinstance(x, tuple) and x\[0\] == 'Q'\]/qs = [('Q', q) for q in (set(s.CH) | set(s.QSIZE))] if any(isinstance(x, tuple) and x[0] == 'Q' for x in H) else []/" "$D/$m/channels.py";;
    esac
    cmp -s ../channels.py "$D/$m/channels.py" && { echo "FAIL mutant $m: sed did not apply"; fail=1; continue; }
    got=$(PT="$D/$m" run --channels "$D/ch.o" | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)
    if [[ $got == 'c_handler c_rogue r_cb t_cb' ]]; then echo "FAIL mutant $m not caught: [$got]"; fail=1; else echo "ok   mutant $m caught: [$got]"; fi
done
exit $fail
