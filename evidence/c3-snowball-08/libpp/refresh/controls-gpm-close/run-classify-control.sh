#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Classifier controls (review 81): the argument register of a flash `jr rX (tail or switch) aN` row is aN.
# usage: controls-gpm-close/run-classify-control.sh OSI_ARITY.json   (osi_arity.py output)
set -euo pipefail
cd "$(dirname "$0")"
out=$(python3 -I ../classify_gpm_escapes.py classify-control.json classify-control.dr "$1")
grep -qP '^ESC_IND\tlibpp.a\tctl_jr_a0_disarm\t.*\tsettled:timer-extent$' <<<"$out" || { echo "FAIL: jr a0 to _timer_disarm"; exit 1; }
grep -qP '^ESC_IND\tlibpp.a\tctl_jr_a2_setfn\t.*\tMISSING:timer-arg$' <<<"$out" || { echo "FAIL: jr a2 to _timer_setfn (not a known chain site) must stay open"; exit 1; }
grep -qP '^ESC_IND\tlibpp.a\tctl_call_a5_status\t.*\tnot-passed$' <<<"$out" || { echo "FAIL: call a5 to _coex_status_get(void)"; exit 1; }
echo "classifier: jr a0 -> timer-extent, jr a2 -> setfn parg open, call a5 to a 0-arity slot -> not-passed"
