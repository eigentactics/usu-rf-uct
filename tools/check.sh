#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Repository gate, in tiers (docs/RELEASE.md):
#   1  hermetic: privacy and vendor-bytes scan, SPDX/REUSE metadata, generator --checks, the
#      case-regeneration dry run, and the stdlib unit tests (tools/, oracle/, targets/esp32s3/).
#      Needs only Python 3.10-3.14 (+ requirements.txt for the tests that use them); no SDK.
#   2  ESP-IDF v6.1.1 (sourced export.sh, pinned per sdk/esp-idf.lock): archive pins, retail data
#      regeneration, the C3 diagnostic build and link audits (retail and reconstructed), and the
#      unit tests again with the SDK and toolchain present.
#   3  generated oracle data: the Xtensa oracle suite and the RV32 tests that read case pools
#      or generated tables. Runs what it can; tests whose pools are absent report as skipped.
#   4  hardware and private evidence: not runnable from this tree; reported as skipped.
# usage: tools/check.sh [1|2|3|4|all ...]   (default: 1). The pre-commit hook runs tier 1's
# privacy scan only: git config core.hooksPath tools/git-hooks
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}

step() { printf '\n== tier %s: %s\n' "$1" "$2"; }

tier1() {
    step 1 "privacy and vendor-bytes scan"; $PY -B tools/privacy_check.py .
    step 1 "SPDX / REUSE metadata";        $PY -B tools/spdx_check.py .
    step 1 "ledger: whole needs a reach receipt"; $PY -B tools/reach_receipts.py check --without-evidence
    step 1 "S3 reach: receipts bound to published evidence"; $PY -B tools/s3_reach_check.py
    step 1 "grading receipts bind the published sources"; $PY -B tools/grade_receipts.py check
    step 1 "C3 published sources: every post-grade edit has a rebind record"; $PY -B tools/c3_published_rebinds.py check
    step 1 "C3 strength: no strong body on unproven exemptions; never-executed and unreproduced ratchets"; $PY -B tools/strength_audit.py check
    step 1 "generated linker fragments";   $PY -B tools/gen-wifi-iram-lf.py --check
                                           $PY -B tools/gen-btdm-iram-lf.py --check
    step 1 "case-regeneration planner";    oracle/regenerate-cases.py --dry-run | tail -1
    step 1 "unit tests: oracle/ planner";  $PY -B -m unittest discover -s oracle -p 'test_regenerate_cases.py'
    step 1 "unit tests: S3 relink helpers"; $PY -B -m unittest discover -s targets/esp32s3 -p 'test_linkcmd.py'
    step 1 "unit tests: bench/app-ab";     $PY -B -m unittest discover -s bench/app-ab -p 'test_*.py'
    step 1 "unit tests: tools/";           $PY -B -m unittest discover -s tools
}

tier2() {
    : "${IDF_PATH:?tier 2 needs ESP-IDF v6.1.1: source export.sh first}"
    step 2 "ESP-IDF and archive pins";     sdk/fetch-and-verify.sh
    step 2 "retail data from your SDK";    $PY -B targets/esp32c3/gen/regen-data.py
    # Runs after regen-data.py: the plan links the regenerated libnet80211 data sources.
    # This archive is assembled from one rebuilt object per receipt.  Its hash checks are the
    # current-source reproduction gate as well as the firmware integration test.
    step 2 "C3 Rust receipt-bound libnet80211 build + ownership"
                                           bash tools/check-c3-net80211-rust.sh
    step 2 "C3 diagnostic build + audits"; tools/check-wifi-workloads.sh
    step 2 "C3 rebinds: RV32 objects unchanged by each rebound edit"; $PY -B tools/c3_published_rebinds.py verify-objects
    step 2 "S3 port-glue signatures from the pinned archives"; tools/check-s3-glue.sh
    step 2 "case pools reproducible: pinned samples regenerate byte-identical"; tools/check-case-pools.sh
    # C3_CHECK_TIER=2 marks tests that need tier 2's build products (the C3 diagnostic ELF): gated on it,
    # not on IDF_PATH, so tier 1 run with ESP-IDF sourced (check.sh 1 2) skips them, and here they fail loudly.
    step 2 "unit tests with the SDK";      C3_CHECK_TIER=2 $PY -B -m unittest discover -s tools
}

tier3() {
    step 3 "Xtensa oracle suite"
    (cd oracle/xtensa && $PY -B oracle/catalog.py --rebuild && $PY -B oracle/ledger.py check && $PY -B -m unittest oracle.test_oracle)
    step 3 "RV32 pool-dependent tests (skipped, with the reason, while pools are absent)"
    $PY -B -m unittest discover -s tools -p 'test_*.py' 2>&1 | tail -3
    echo "(regenerate pools: oracle/regenerate-cases.py; generated tables: oracle/README.md)"
}

tier4() {
    step 4 "hardware and private evidence"
    echo "SKIPPED: needs boards, an isolated test AP and the unpublished evidence archive (bench/, docs/boardq.md)."
}

tiers=("${@:-1}")
[[ ${tiers[0]} == all ]] && tiers=(1 2 3 4)
for t in "${tiers[@]}"; do
    case $t in
        1|2|3|4) "tier$t" ;;
        *) echo "usage: $0 [1|2|3|4|all ...]" >&2; exit 2 ;;
    esac
done
printf '\ncheck.sh: tier(s) %s passed\n' "${tiers[*]}"
