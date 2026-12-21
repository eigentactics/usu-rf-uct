#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# callers.py MID control (mid.S): t_mid must fail with a MID line, t_clean must pass.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/mid.o" mid.S && riscv32-esp-elf-ar rc "$D/mid.a" "$D/mid.o"
fail=0
out=$(python3 ../callers.py t_mid a0 "$D/mid.a"); rc=$?; echo "$out"
[[ $rc -ne 0 && $out == *MID* ]] || { echo "t_mid: expected MID and failure"; fail=1; }
out=$(python3 ../callers.py t_clean a0 "$D/mid.a"); rc=$?; echo "$out"
[[ $rc -eq 0 ]] || { echo "t_clean: expected pass"; fail=1; }
exit $fail
