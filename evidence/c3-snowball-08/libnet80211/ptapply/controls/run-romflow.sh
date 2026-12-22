#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Controls for romflow.py (review 68). usage: controls/run-romflow.sh [ROM_LISTING_DIR]
# ROM_LISTING_DIR holds rom_rev0.s / rom_rev3.s / rom_rev101.s (objdump -d of the ROM ELFs; not tracked).
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(python3 -B romflow.py controls/romflow-control.s 16 19)
for f in mut_lw_form mut_addi_form mut_addi_then_zero; do
  grep -q "^$f .*sw g_ic+16" <<<"$out" || { echo "FAIL: positive $f not found"; exit 1; }; done
grep -q '^neg_other_global' <<<"$out" && { echo "FAIL: negative neg_other_global reported"; exit 1; }
echo "synthetic: 3/3 positives, negative rejected"
if [ $# -ge 1 ]; then
  for r in rev0 rev3; do
    o=$(python3 -B romflow.py "$1/rom_$r.s" 582 583)
    grep -q '^wifi_rf_phy_enable .*sb g_ic+582' <<<"$o" || { echo "FAIL: $r wifi_rf_phy_enable +582"; exit 1; }
    grep -q '^ieee80211_ampdu_start_age_timer .*sb g_ic+583' <<<"$o" || { echo "FAIL: $r +583"; exit 1; }
  done
  echo "ROM positives: g_ic+582 and +583 writers found in rev0 and rev3"
fi
