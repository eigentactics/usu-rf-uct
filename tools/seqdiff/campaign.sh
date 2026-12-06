#!/bin/sh
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Run 20,000-sequence half-grammar seqdiff campaigns for the named members, one
# after another, writing $OUT/<member>-20k.json and .log. Through testq:
#   python3 -B tools/testq.py run --jobs 8 --env OUT=local/seqdiff3-a --fetch local/seqdiff3-a -- \
#     sh tools/seqdiff/campaign.sh M1 M2 ...
# GRAMMAR (default 0.5; 0 for a member without one), MAXLEN (default 50) bounds the sequence length, SEQS the count, SEED the seed.
set -u
OUT="${OUT:-local/seqdiff3}"
mkdir -p "$OUT"
for m in "$@"; do
  uv run -q --script tools/seqdiff/seqdiff.py "$m" --sequences "${SEQS:-20000}" --grammar "${GRAMMAR:-0.5}" --max-length "${MAXLEN:-50}" --seed "${SEED:-0}" \
    --report "$OUT/$m-${SEQS:-20000}.json" -j "${TESTQ_JOBS:-8}" > "$OUT/$m-${SEQS:-20000}.log" 2>&1
  echo "$m exit $?"
done
