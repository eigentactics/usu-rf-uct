#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Node-lane ptsto.py controls (smear): the functions with WRITE lines must include those expected.txt names.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c.o" c.S || exit 1
fail=0
while read -r set field want; do
    got=$(python3 ${PTSTO:-../../ptsto.py} --alloc node=372:1008 --field "$field" "$D/$set.o" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)
    exp=$(echo $want | tr ' ' '\n' | sort -u | xargs)
    miss=$(comm -13 <(echo $got | tr ' ' '\n' | sort -u) <(echo $exp | tr ' ' '\n' | sort -u) | xargs)
    echo "$set $field: got [$got] must include [$exp] missing [$miss]"; [[ -z $miss ]] || fail=1
done < <(grep -v '^#' expected.txt)
exit $fail
