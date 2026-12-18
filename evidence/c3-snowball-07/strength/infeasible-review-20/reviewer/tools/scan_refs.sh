#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 20 (infeasible-review-20); shipped unchanged otherwise.
# usage: scan_refs.sh archive...   ; reports every relocation (any type, any section) that names
# either target symbol or either target's section symbol, plus defining symbols.
T='pm_coex_(recalculate_wifi_time_slice|update_wifi_time_slice_state)'
for a in "$@"; do
  d=$(mktemp -d); ( cd $d && ar x "$a" ) 2>/dev/null || cp "$a" $d/
  for o in $d/*; do
    riscv32-esp-elf-readelf -rW "$o" 2>/dev/null | awk -v A="$a" -v O="$(basename $o)" -v T="$T" '/^Relocation section/{sec=$3} /R_RISCV/ && $5 ~ T {print A":"O": in "sec" "$0}'
    riscv32-esp-elf-readelf -sW "$o" 2>/dev/null | grep -E "$T" | grep -vE ' SECTION ' | sed "s|^|$a:$(basename $o): SYM |"
  done
  rm -rf $d
done
