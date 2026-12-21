#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Assemble the controls and check guardnn.py's verdict for each (expected.txt: fn verdict).
set -euo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/ctl.o" ctl.S
fail=0
while read -r fn want; do
    # the call to `callee`: the jalr after the auipc carrying R_RISCV_CALL callee
    off=$(riscv32-esp-elf-objdump -dr --disassemble="$fn" "$D/ctl.o" | awk '/R_RISCV_CALL(_PLT)?[ \t]+callee/{sub(":","",$1); print $1}')
    jalr=$(printf '%x' $((0x$off + 4)))
    got=$(python3 ../guardnn.py "$D/ctl.o" "$fn" "$jalr" a0 | awk '{print $NF}' || true)
    echo "$fn: $got (want $want)"; [[ $got == "$want" ]] || fail=1
done < <(grep -v "^#" expected.txt)
exit $fail
