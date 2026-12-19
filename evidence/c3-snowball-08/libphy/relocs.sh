#!/usr/bin/env bash
# Every relocation (any type) that names SYMBOL, in every ESP32-C3 prebuilt archive of the pinned ESP-IDF.
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Usage: relocs.sh SYMBOL...   (needs riscv32-esp-elf-objdump on PATH and IDF_PATH)
set -u
mapfile -t archives < <(find "$IDF_PATH/components" -path '*esp32c3*' -name 'lib*.a' | sort)
for sym in "$@"; do
  n=0
  for a in "${archives[@]}"; do
    while read -r line; do echo "$sym <- $(basename "$a"):$line"; n=$((n+1)); done < <(
      riscv32-esp-elf-objdump -dr "$a" 2>/dev/null | awk -v S="$sym" '
        /^[0-9a-f]+ <[^.][^>]*>:/ {fn=$2}
        $0 ~ ("R_RISCV_[A-Z0-9_]+[ \t]+" S "$") {print fn " " $2}' | sort -u)
  done
  echo "$sym: $n relocation(s) in ${#archives[@]} archives"
done
