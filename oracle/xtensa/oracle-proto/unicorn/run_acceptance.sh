#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Run every check of the Unicorn engine against xtemu, the host and the silicon captures, and keep
# the output under results/unicorn/.  One line per check; exit status 1 if any fails.
#
#   unicorn/run_acceptance.sh CAPTURE_DIR [--idf-app ELF] [--harness CHECKOUT] [--controls]
#
#   CAPTURE_DIR   the silicon captures (local/s3-silicon): s2-run4-iram.log and fp/cap1, fp/held1
#   --idf-app     an ESP-IDF v6.1.1 esp32s3 application ELF, to compare the handler bytes with
#   --harness     a checkout of the S3 harness (agent/s3-harness): run harness_xcheck.py on it
#   --controls    also run negative_controls.py (about ten minutes)
#
# Before: source ~/esp/esp-idf/export.sh; ./build.sh; unicorn/build_unicorn.sh SOURCE.
# The engine is the pinned build in unicorn/work, or $UXT_WORK.
set -uo pipefail
cd "$(dirname "$0")/.."
captures=$(realpath "$1"); shift
idf_app="" harness="" controls=0
while (( $# )); do
  case "$1" in
    --idf-app) idf_app=$(realpath "$2"); shift 2 ;;
    --harness) harness=$(realpath "$2"); shift 2 ;;
    --controls) controls=1; shift ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
export PYTHONPATH=unicorn
out=results/unicorn
mkdir -p "$out"
status=0

run() {   # run NAME COMMAND...: output to $out/NAME.txt, a PASS/FAIL line with the check's own last line
  local name=$1; shift
  local started=$SECONDS
  if "$@" > "$out/$name.txt" 2>&1; then verdict=PASS; else verdict=FAIL; status=1; fi
  printf '%s %-18s %3ds  %s\n' "$verdict" "$name" $((SECONDS - started)) "$(grep -v '^uxt:' "$out/$name.txt" | tail -1 | cut -c1-150)"
}

python3 -B - <<'PY' | tee "$out/engine_build.txt"
import sys
sys.path.insert(0, "unicorn")
import uxt
print(f"engine: pinned commit {uxt.PIN}")
print((uxt.BUILD / "BUILD_INFO").read_text().strip() if (uxt.BUILD / "BUILD_INFO").exists() else f"UNPINNED build in {uxt.BUILD}")
PY
[[ ${PIPESTATUS[0]} -eq 0 ]] || exit 1

run vectors            python3 -B run_vectors.py --engine unicorn
run fp_vectors         python3 -B fp_vectors.py --unicorn
run torture            python3 -B run_torture.py --engine unicorn
run torture_fp         python3 -B run_torture_fp.py --engine unicorn
run torture_fp_x20     python3 -B run_torture_fp.py --engine unicorn --scale 20 --seeds 1,2,3,4,5,6,7,8
run si_probes          python3 -B run_si_probes.py "$captures/s2-run4-iram.log" --engines xtemu,xtemu-noscratch,unicorn
run heldout            python3 -B heldout.py reproduce results/silicon/heldout-predictions.json unicorn
if [[ -d "$captures/fp/cap1" ]]; then
  run fp_silicon       python3 -B unicorn/silicon_direct.py fp "$captures/fp/cap1"
  run fp_silicon_2     python3 -B unicorn/silicon_direct.py fp "$captures/fp/cap2"
  run heldout_silicon  python3 -B unicorn/silicon_direct.py heldout "$captures/fp/held1"
fi
run engine             python3 -B unicorn/test_engine.py
run regions            python3 -B unicorn/test_regions.py "$captures/s2-run4-iram.log"
run handlers           python3 -B unicorn/test_handlers.py $idf_app
run faults             python3 -B unicorn/test_faults.py
run differences        python3 -B unicorn/test_differences.py
run alternatives       python3 -B unicorn/test_alternatives.py
run oracle_demo        python3 -B unicorn/test_oracle_demo.py
run oracle_demo_fast   python3 -B unicorn/test_oracle_demo.py --fast
run oracle_demo_exact  python3 -B unicorn/test_oracle_demo.py --exact
run threads            python3 -B unicorn/test_threads.py 16 40
if [[ -n "$harness" ]]; then
  run harness_xcheck   python3 -B unicorn/harness_xcheck.py "$harness"
fi
if (( controls )); then
  run negative_controls python3 -B unicorn/negative_controls.py "$captures/s2-run4-iram.log" ${harness:+--harness "$harness"}
fi
exit $status
