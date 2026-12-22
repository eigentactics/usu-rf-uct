#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# p39flow.py planted controls (c_p39.S). Needs riscv32-esp-elf binutils on PATH and the pointsto
# osi_arity/ext_table inputs. Every case must produce the stated line; CASE 0 and 7 must not.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TOOL=$HERE/../p39flow.py
EXT=$HERE/../../libnet80211/pointsto/ext/ext_table.json
OSI=${OSI:-$HERE/../osi_arity.json}
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fail=0
run() {   # CASE -> output file
    (cd "$D" && riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$1 -o ctl.o "$HERE/c_p39.S" &&
     riscv32-esp-elf-objdump -dr --no-show-raw-insn ctl.o > ctl.s && riscv32-esp-elf-objdump -r ctl.o > ctl.r) || exit 1
    python3 -B "$TOOL" --lst "$D" --archives ctl --root ctl_root --watch 32:4 --report-push ctl_push \
        --osi-arity "$OSI" --ext-table "$EXT" 2>/dev/null > "$D/out$1.txt"
}
want() { grep -qP -- "$3" "$D/out$1.txt" && echo "ok   CASE $1: $2" || { echo "FAIL CASE $1: $2 (no /$3/)"; fail=1; }; }
lacks() { grep -qP -- "$3" "$D/out$1.txt" && { echo "FAIL CASE $1: $2 (has /$3/)"; fail=1; } || echo "ok   CASE $1: $2"; }
for c in 0 1 2 3 4 5 6 7 8 9 10 11 12; do run $c; done
want 0 'baseline push sees {48,6}' '^PUSH\t.*sp\+32:\{48,6\}$'
lacks 0 'baseline has no escape' 'ESCAPE|FRAME-ESCAPE|UNKNOWN|PTR-IN'
want 0 'transitive callee listed (w_cond via w_chain, offset 8)' '^CALLEE\tw_cond\ta0\tw_chain\+0x'
want 1 'overlapping callee write 39' '^PUSH\t.*sp\+32:\{39,48,6\}$'
want 1 'watched store from w_over' '^STORE\t.*sp\+32\t4\t\{39\}\tw_over'
want 2 'variable-offset writer flagged' '^UNKNOWN\tctl_root\+0x'
want 3 'callee keeps the address' '^FRAME-ESCAPE\tctl_root\+0x.*store-to-global:g_keep'
want 4 'function-pointer call' '^FRAME-ESCAPE\tctl_root\+0x.*indirect-call:a0'
want 5 'frame address in a slot the callee reads' '^PTR-IN-READ-SLOT\tctl_root\+0x.*w_deref'
want 6 'direct store reaches the push' '^PUSH\t.*sp\+32:\{39\}$'
want 7 'killed direct store does not reach the push' '^PUSH\t.*sp\+32:\{48\}$'
want 8 'two-level write with an argument value' '^PUSH\t.*sp\+32:\{39,48,6\}$'
want 9 'untabled external' '^FRAME-ESCAPE\tctl_root\+0x.*extern-untabled:ext_unknown'
want 10 'conditional write joins (weak)' '^PUSH\t.*sp\+32:\{39,48,6\}$'
want 11 'bounded counting loop: exact offsets, no unknown write' '^PUSH\t.*sp\+32:\{48,6\}$'
lacks 11 'bounded counting loop: no unknown write' '^UNKNOWN'
want 12 'counting loop that reaches the word (byte 34)' '^STORE\t.*sp\+34\t1\t\{39\}\tw_count7'
want 12 'the push sees a non-constant word' '^PUSH\t.*sp\+32:\{.*X\}$'
lacks 12 'counting loop: no unknown write' '^UNKNOWN'
exit $fail
