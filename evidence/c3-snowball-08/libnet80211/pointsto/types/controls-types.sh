#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-types controls (c_fp.S): each option removes exactly the escape it should, and the escapes it must keep
# (unresolved indirect call, a function pointer handed to an external, a return to an outside caller) stay.
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c_fp.o" c_fp.S || exit 1
echo '{"360": ["_wifi_malloc", 1, false], "372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
printf 'f_ret\tcontrol\t-\n' > "$D/refs.txt"
printf 'f_ret\tcontrol\tvoid\n' > "$D/refs_void.txt"
: > "$D/refs_none.txt"
printf 'g_keep\tcontrol\t-\n' > "$D/refs_global.txt"
fail=0
run() { python3 ../ptsto.py --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:0:4 "$@" "$D/c_fp.o" 2>"$D/err"; }
# escape sites (function names) of the run, and the functions with a node+0..3 WRITE
# escape reasons and the functions of their sites, as words
esc() { run "$@" | awk -F'\t' '/^ESCAPE/{print $2; print $4}' | grep -o "^[a-z:_-]*\|'f_[a-z0-9_]*'" | tr -d "'" | sort -u | xargs; }
writes() { run "$@" | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || { echo "FAIL $1: [$2] lacks $3"; fail=1; }; }
lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || { echo "FAIL $1: [$2] has $3"; fail=1; }; }
e=$(esc);                                   has base "$e" f_exact; has base "$e" f_heap
e=$(esc --exact-ret);                       lacks exact-ret "$e" f_exact; has exact-ret "$e" f_heap
e=$(esc --auto-alloc);                      lacks auto-alloc "$e" f_heap; has auto-alloc "$e" f_exact
F="--exact-ret --auto-alloc --fnptr"
e=$(esc $F --entry-refs "$D/refs.txt")
has fnptr "$e" indirect-unresolved; has fnptr "$e" f_unresolved      # target from untracked memory
has fnptr "$e" f_cb2                                                 # address handed to ext_register
has fnptr "$e" return-to-external; has fnptr "$e" f_ret              # f_ret named outside, returns g_keep's node
lacks fnptr "$e" f_exact; lacks fnptr "$e" f_heap; lacks fnptr "$e" f_cb
grep -q 'FN-ESC' "$D/err" || true
e=$(esc $F --entry-refs "$D/refs_void.txt"); lacks fnptr-void "$e" f_ret
e=$(esc $F --entry-refs "$D/refs_none.txt"); lacks fnptr-noref "$e" f_ret
e=$(esc $F --entry-refs "$D/refs_none.txt"); lacks fnptr-noref "$e" global-content-escaped
e=$(esc $F --entry-refs "$D/refs_global.txt"); has fnptr-named-global "$e" global-content-escaped   # g_keep named outside: its node escapes
w=$(writes $F --entry-refs "$D/refs.txt");  has fnptr-resolved "$w" f_cb      # the table call binds f_cb's a0 to the node
# without --fnptr the table call is unresolved and binds every address-taken function: still a writer
w=$(writes);                                has base-indirect "$w" f_cb
exit $fail
