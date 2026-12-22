#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Convergence control (n80-proofs2). f returns its argument; c0 passes an unknown value, c1..c6 six
# distinct constants, and each caller reads f's result back. The fixpoint must settle in at most 3 passes
# (f, then its callers, then nothing). The mutant (ptsto.py without the "X covers constants" step in
# join) must take longer: its widening drops and re-adds constants, so PARAM(f) and RET(f) keep changing.
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/conv.o" conv.S || exit 1
PT=${PT:-..}
passes() { python3 "$1/ptsto.py" --osi-arity ../controls-chan/osi.json --entry-list entries.txt --channels "${@:2}" --max-passes 40 "$D/conv.o" 2>&1 >/dev/null | grep -c '^# pass'; }
fail=0
for o in "" "--exact-ret"; do
    n=$(passes "$PT" $o)
    if (( n <= 3 )); then echo "ok   fixed${o:+ $o}: $n passes"; else echo "FAIL fixed${o:+ $o}: $n passes (want <= 3)"; fail=1; fi
done
mkdir -p "$D/mut"; cp "$PT/ptsto.py" "$PT/channels.py" "$D/mut/"
sed -i "s/        if X in u and any(isinstance(x, tuple) and ((x\[0\] == 'C' and x\[1\] != 0) or x\[0\] == 'A') for x in u):/        if False:/" "$D/mut/ptsto.py"
if cmp -s "$PT/ptsto.py" "$D/mut/ptsto.py"; then echo "FAIL mutant: sed did not apply"; fail=1
else
    n=$(passes "$D/mut" --exact-ret)
    if (( n > 3 )); then echo "ok   mutant (no X-covers-constants step) caught: $n passes"; else echo "FAIL mutant not caught: $n passes"; fail=1; fi
fi
exit $fail
