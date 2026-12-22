#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-arity controls for ptsto.py --ext-table and the indirect-call fix. Positives and negatives with
# ctl_table.json, then each entry of ctl_table_wrong.json swapped in alone: every one of those
# deliberately wrong entries must change the result in the stated way. Then the real table
# (ext_table.json) is validated against the schema. Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for s in ctl_noesc ctl_esc ctl_ind; do riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/$s.o" $s.S || exit 1; done
PT=../ptsto.py
fail=0
ok() { echo "ok   $1"; }
bad() { echo "FAIL $1"; fail=1; }
writers() { awk -F'\t' -v f="## FIELD $2" '/^## /{on=($0 ~ "^"f)} on && /^WRITE/{split($3,x,"+"); print x[1]}' "$1" | sort -u | xargs; }
esc() { grep '^## ESC' "$1" | sed 's/.*://'; }
# swap one entry of the wrong table into the right one
mix() { python3 -c "import json,sys; r=json.load(open('ctl_table.json')); w=json.load(open('ctl_table_wrong.json')); r['functions'][sys.argv[1]]=w['functions'][sys.argv[1]]; json.dump(r,open(sys.argv[2],'w'))" "$1" "$2"; }
run() { local tab=$1 obj=$2; shift 2; python3 $PT --ext-table "$tab" --alloc node=372:1008 --field node:0:4 --field node:20:4 --field node:24:4 "$@" "$D/$obj.o" 2>/dev/null; }
check() { [[ $2 == "$3" ]] && ok "$1: [$2]" || bad "$1: got [$2] want [$3]"; }

run ctl_table.json ctl_noesc > "$D/r.txt"
check "noesc ESC empty" "$(esc "$D/r.txt")" " []"
check "noesc node:0:4" "$(writers "$D/r.txt" 'node \+0')" "n_derive n_xload"
check "noesc node:20:4" "$(writers "$D/r.txt" 'node \+20')" "n_derive n_fill"
check "noesc node:24:4" "$(writers "$D/r.txt" 'node \+24')" "n_derive"
for n in ext_read ext_noargs ext_fill ext_derive ext_xfer; do
    mix $n "$D/w.json"; run "$D/w.json" ctl_noesc > "$D/w.txt"
    case $n in
        # (once the node escapes, the unknown OS-adapter slot at each allocation also writes through the
        # ESC-carrying parameters of these global functions, as in controls/ set b)
        ext_read|ext_noargs) w=" $(writers "$D/w.txt" 'node \+0') "
            check "wrong $n: the node escapes and n_untracked becomes a node:0 writer" \
            "$(esc "$D/w.txt") / $([[ $w == *" n_untracked "* ]] && echo n_untracked)" " [\"('T', 'node', None)\"] / n_untracked" ;;
        ext_fill) check "wrong $n: node+20 is no longer written by n_fill" "$(writers "$D/w.txt" 'node \+20')" "n_derive" ;;
        ext_derive) check "wrong $n: the store through the derived pointer is lost" "$(writers "$D/w.txt" 'node \+0')" "n_xload" ;;
        ext_xfer) check "wrong $n: the node pointer no longer reaches g_xbuf" "$(writers "$D/w.txt" 'node \+0')" "n_derive" ;;
    esac
done
run ctl_table.json ctl_esc > "$D/r.txt"
grep -q $'^ESCAPE\text-retain:ext_keep\t' "$D/r.txt" && ok "esc: ext_keep retains the node" || bad "esc: ext-retain:ext_keep missing"
mix ext_keep "$D/w.json"; run "$D/w.json" ctl_esc > "$D/w.txt"
check "wrong ext_keep: nothing escapes" "$(esc "$D/w.txt")" " []"
# an untabled external: every register escapes
python3 -c "import json; r=json.load(open('ctl_table.json')); del r['functions']['ext_keep']; json.dump(r,open('$D/u.json','w'))"
run "$D/u.json" ctl_esc | grep -q $'^ESCAPE\textern-untabled:ext_keep\t' && ok "untabled external escapes" || bad "untabled external did not escape"
run ctl_table.json ctl_ind > "$D/r.txt"
line=$(grep $'^ESCAPE\tindirect-ext\t' "$D/r.txt")
[[ $line == *i_unknown* && $line != *i_local* ]] && ok "indirect: i_unknown escapes, i_local does not" || bad "indirect: [$line]"
run ctl_table.json ctl_ind --indirect-ext ignore > "$D/w.txt"
check "indirect --indirect-ext ignore: nothing escapes" "$(esc "$D/w.txt")" " []"
# the real table must load (schema asserts in load_ext_table)
python3 -c "import sys; sys.path.insert(0, '..'); import ptsto; t = ptsto.load_ext_table('ext_table.json'); print('ok   ext_table.json loads: %d entries' % len(t))" || fail=1
# ext_check.py against the pinned bodies: committed entries pass, deliberately wrong ones fail
bash check_controls.sh || fail=1
exit $fail
