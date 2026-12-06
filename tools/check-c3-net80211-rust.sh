#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Tier-2 proof that the selectable Rust archive reproduces the graded objects,
# links its explicit C bridge, and owns every selected final-image section.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${IDF_PATH:?source the pinned ESP-IDF export.sh first}"

build=local/check-c3-net80211-rust
idf.py -C targets/esp32c3/baseline -B "$build" \
    -D C3_NET80211=rust \
    -D C3_RATE_HELPERS= \
    -D C3_RUST_HELPERS= \
    -D C3_LINK_GROUP=ON \
    -D C3_SCAN_CHANNEL=1 \
    build
"${PYTHON:-python3}" -B tools/audit_c3_net80211.py "$build" --mode rust \
    --json "$build/c3-net80211/ownership.json"
