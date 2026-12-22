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
printf 'f_ret\tcontrol\t-\nf_unresolved\tcontrol\tvoid\n' > "$D/refs.txt"
printf 'f_ret\tcontrol\tscalar\n' > "$D/refs_void.txt"
: > "$D/refs_none.txt"
printf 'g_keep\tcontrol\t-\n' > "$D/refs_global.txt"
fail=0
run() { python3 ../ptsto.py ${MW:-} --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:0:4 "$@" "$D/c_fp.o" 2>"$D/err"; }
# escape sites (function names) of the run, and the functions with a node+0..3 WRITE
# escape reasons and the functions of their sites, as words
esc() { run "$@" | awk -F'\t' '/^ESCAPE/{print $2; print $4}' | grep -o "^[a-z0-9:_-]*\|'f_[a-z0-9_]*'" | tr -d "'" | sort -u | xargs; }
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
has fnptr-ext "$e" extern:ext_sink2                               # table slot naming an external: that external's escape
grep -q 'FN-ESC' "$D/err" || true
e=$(esc $F --entry-refs "$D/refs_void.txt"); lacks fnptr-void "$e" f_ret
e=$(esc $F --entry-refs "$D/refs.txt");      has zero-init-off "$e" f_zcall; has zero-init-off "$e" f_zblock
e=$(esc $F --zero-init --entry-refs "$D/refs.txt"); lacks zero-init "$e" f_zcall; has zero-init-block "$e" f_zblock
e=$(esc $F --entry-refs "$D/refs_none.txt"); lacks fnptr-noref "$e" f_ret
e=$(esc $F --entry-refs "$D/refs_none.txt"); lacks fnptr-noref "$e" global-content-escaped
e=$(esc $F --entry-refs "$D/refs_global.txt"); has fnptr-named-global "$e" global-content-escaped   # g_keep named outside: its node escapes
w=$(writes $F --entry-refs "$D/refs.txt");  has fnptr-resolved "$w" f_cb      # the table call binds f_cb's a0 to the node
# without --fnptr the table call is unresolved and binds every address-taken function: still a writer
w=$(writes);                                has base-indirect "$w" f_cb
has base-indirect "$w" f_cb3                                          # without --fnptr f_unresolved's call binds every address-taken function
w=$(writes $F --entry-refs "$D/refs.txt"); lacks fnptr-xcall "$w" f_cb3   # with it, only escaped or outside-named ones
# --asub-sites (eb/c_eb.S): c_interior+0x4a adds an unknown amount to a buffer pointer, +0x4c stores through it. With A-SUB refused there it is a
# candidate writer of eb+4; with the site listed (or 'all') it is not, and the ASUB line names the site.
mkdir -p "$D/eb"; riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/eb/esf_buf.o" ../eb/c_eb.S || exit 1
ebrun() { python3 ../ptsto.py --alloc 'ebd=360:*@esf_buf_alloc_dynamic' --layout 'ebd=eb@0,lld@48,txd@60,buf@96' --field ebd:4:4 "$@" "$D/eb/esf_buf.o" 2>/dev/null; }
echo 'c_interior+0x4a' > "$D/asub.txt"
w=$(ebrun --asub-sites /dev/null | awk -F'\t' '/^WRITE/{print $3}' | xargs); has asub-refused "$w" c_interior+0x4c
a=$(ebrun --asub-sites /dev/null | awk -F'\t' '/^ASUB/{print $2 ":" $4}' | xargs); has asub-refused-line "$a" c_interior+0x4a:refused
w=$(ebrun --asub-sites "$D/asub.txt" | awk -F'\t' '/^WRITE/{print $3}' | xargs); lacks asub-listed "$w" c_interior+0x4c
a=$(ebrun --asub-sites "$D/asub.txt" | awk -F'\t' '/^ASUB/{print $2 ":" $4}' | xargs); has asub-listed-line "$a" c_interior+0x4a:applied
w=$(ebrun --asub-sites all | awk -F'\t' '/^WRITE/{print $3}' | xargs); lacks asub-all "$w" c_interior+0x4c
# --copy-exact (c_copy.S): a 4-byte copy of node+0 into untracked memory carries node+8's node only without it
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c_copy.o" c_copy.S || exit 1
cesc() { python3 ../ptsto.py --osi-arity "$D/osi.json" --alloc node=372:1008 --exact-ret "$@" "$D/c_copy.o" 2>/dev/null | awk -F'\t' '/^ESCAPE/{print $2}' | xargs; }
e=$(cesc);              has copy-base "$e" copy-to-untracked
e=$(cesc --copy-exact); lacks copy-exact "$e" copy-to-untracked
exit $fail
