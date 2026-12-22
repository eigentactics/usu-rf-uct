#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ptsto.py controls: the functions with WRITE lines must be exactly those expected.txt names, and set B
# must report the escape to ext_sink.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for s in a b c; do riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/$s.o" $s.S || exit 1; done
fail=0
while read -r set field want; do
    got=$(python3 ../ptsto.py --alloc node=372:1008 --field "$field" "$D/$set.o" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)
    exp=$(echo $want | tr ' ' '\n' | sort -u | xargs)
    echo "$set $field: got [$got] want [$exp]"; [[ $got == "$exp" ]] || fail=1
done < <(grep -v '^#' expected.txt)
python3 ../ptsto.py --alloc node=372:1008 --field node:0:4 "$D/b.o" 2>/dev/null | grep -q '^ESCAPE.*extern:ext_sink' || { echo "set b: escape to ext_sink not reported"; fail=1; }
got=$(python3 ../ptsto.py --gfield g_gctl:8:4 "$D/c.o" 2>/dev/null | awk -F'\t' '/^GWRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)
echo "c g_gctl:8:4: got [$got] want [c_anchor c_byname c_interior]"; [[ $got == "c_anchor c_byname c_interior" ]] || fail=1
exit $fail
