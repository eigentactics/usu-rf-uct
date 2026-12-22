#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Controls for the ROM jr fix (romjr, 2026-12-22): ../globals/romjr.py and romflow.py's jr handling.
# usage: controls/run-romjr.sh [ROM_LISTING_DIR ROM_ELF_DIR]
#   ROM_LISTING_DIR: rom_rev3.s = objdump -d --no-show-raw-insn esp32c3_rev3_rom.elf (not tracked)
#   ROM_ELF_DIR: holds esp32c3_rev3_rom.elf (esp-rom-elfs 20260528)
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(python3 -B romflow.py controls/romjr-control.s 16 19)
grep -q '^pos_tail_slot .*tail jr t1 with g_ic in a0' <<<"$out" || { echo "FAIL: tail-call row"; exit 1; }
grep -q '^pos_switch_case .*sw g_ic+16' <<<"$out" || { echo "FAIL: case reached behind an unproven table"; exit 1; }
grep -q '^neg_tail_no_gic .*tail jr' <<<"$out" && { echo "FAIL: negative tail row"; exit 1; }
mut=$(ROMJR_MUTANT=1 python3 -B romflow.py controls/romjr-control.s 16 19)
grep -q 'tail jr\|sw g_ic+16' <<<"$mut" && { echo "FAIL: mutant (old jr handling) still finds the rows"; exit 1; }
echo "synthetic: tail row and hidden case found, negative rejected, mutant loses both"
if [ $# -ge 2 ]; then
  o=$(python3 -I ../globals/romjr.py "$2/esp32c3_rev3_rom.elf" "$1/rom_rev3.s" ppTask pm_disable_dream_timer)
  grep -qP '^ppTask\t[0-9a-f]+\ttable\t30 targets' <<<"$o" || { echo "FAIL: ppTask switch not a table"; exit 1; }
  grep -qP '^pm_disable_dream_timer\t[0-9a-f]+\ttail' <<<"$o" || { echo "FAIL: slot tail call not a tail"; exit 1; }
  m=$(ROMJR_MUTANT=1 python3 -I ../globals/romjr.py "$2/esp32c3_rev3_rom.elf" "$1/rom_rev3.s" pm_disable_dream_timer)
  grep -qP '\ttable' <<<"$m" || { echo "FAIL: mutant not applied"; exit 1; }
  echo "ROM rev3: ppTask jump table (30 targets) kept as a switch; pm_disable_dream_timer slot jr is a tail call; mutant flips it"
fi
