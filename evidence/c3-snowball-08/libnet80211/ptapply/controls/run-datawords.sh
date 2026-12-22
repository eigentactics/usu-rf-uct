#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Control for datawords.py (review 68). Needs riscv32-esp-elf binutils on PATH, pyelftools and $IDF_PATH.
set -euo pipefail
cd "$(dirname "$0")/.."
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
riscv32-esp-elf-as -march=rv32imc -o "$t/mut_desc.o" controls/mut_desc.S
cp "$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a" "$t/mutlib.a"
riscv32-esp-elf-ar q "$t/mutlib.a" "$t/mut_desc.o"
n=$(python3 -B datawords.py 'encap' "$t/mutlib.a" | grep -c '^WORD .* bar_encap')
[ "$n" = 1 ] || { echo "FAIL: datawords.py missed the .text+4 descriptor word"; exit 1; }
g=$(riscv32-esp-elf-readelf -rW "$t/mutlib.a" | grep R_RISCV_32 | grep -c 'bar_encap' || true)
echo "datawords.py finds the hidden word (1); a readelf|grep census finds $g"
