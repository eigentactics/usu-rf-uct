#!/bin/sh
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Replay every listed per-body survivor of the named members through seqdiff
# (survivors.py with results/round3/survivor-labels.json), writing
# $OUT/surv-<member>.json and .log. Through testq:
#   python3 -B tools/testq.py run --jobs 8 --env OUT=local/sv-a --fetch local/sv-a -- \
#     sh tools/seqdiff/survivors.sh M1 M2 ...
# SEQS (default 200) sequences per mutant, MAXLEN (default 50) their length.
set -u
OUT="${OUT:-local/seqdiff3}"
mkdir -p "$OUT"
for m in "$@"; do
  uv run -q --script tools/seqdiff/survivors.py "$m" --labels tools/seqdiff/results/round3/survivor-labels.json \
    --sequences "${SEQS:-200}" --max-length "${MAXLEN:-50}" -j "${TESTQ_JOBS:-8}" \
    --report "$OUT/surv-$m.json" > "$OUT/surv-$m.log" 2>&1
  echo "$m exit $?"
done
