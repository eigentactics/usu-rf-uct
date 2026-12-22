#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Assemble the controls; check guardnn_pmp.py's verdict and plain guardnn.py's verdict for each
# (expected.txt). The plain column shows the new rule is what makes the p_* verdicts NN.
set -euo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/ctl.o" ctl_pmp.S
fail=0
while read -r fn want plain; do
    off=$(riscv32-esp-elf-objdump -dr --disassemble="$fn" "$D/ctl.o" | awk '/R_RISCV_CALL(_PLT)?[ \t]+callee/{sub(":","",$1); print $1}')
    jalr=$(printf '%x' $((0x$off + 4)))
    got=$(python3 ../guardnn_pmp.py "$D/ctl.o" "$fn" "$jalr" a0 | awk '{print $NF}' || true)
    gotp=$(python3 ../../strength-ht/guardnn/guardnn.py "$D/ctl.o" "$fn" "$jalr" a0 | awk '{print $NF}' || true)
    echo "$fn: pmp $got (want $want), plain $gotp (want $plain)"
    [[ $got == "$want" && $gotp == "$plain" ]] || fail=1
done < <(grep -v "^#" expected.txt)
# The original guardnn controls give the same verdicts under the new rule (none of them dereferences
# the tested register before the call except n_clobber, whose load redefines its own base).
G=../../strength-ht/guardnn/controls
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/orig.o" "$G/ctl.S"
while read -r fn want; do
    off=$(riscv32-esp-elf-objdump -dr --disassemble="$fn" "$D/orig.o" | awk '/R_RISCV_CALL(_PLT)?[ \t]+callee/{sub(":","",$1); print $1}')
    jalr=$(printf '%x' $((0x$off + 4)))
    got=$(python3 ../guardnn_pmp.py "$D/orig.o" "$fn" "$jalr" a0 | awk '{print $NF}' || true)
    echo "guardnn control $fn: pmp $got (want $want)"; [[ $got == "$want" ]] || fail=1
done < <(grep -v "^#" "$G/expected.txt")
exit $fail
