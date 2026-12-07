#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Tier 2: regenerate the S3 port-glue signatures (targets/esp32s3/glue) from ESP-IDF's pinned retail archives
# and a clean build of our S3 MAC, and fail if they differ from the committed files.
#
# Our archives are compiled with the IDF flags of the coex-station app configured for esp32s3 (the app the
# S3 images are built from); the app is only configured, not built. Needs ESP-IDF v6.1.1 sourced.
# usage: tools/check-s3-glue.sh [--write]   (--write: update the committed signatures instead of checking)
set -euo pipefail
: "${IDF_PATH:?needs ESP-IDF v6.1.1: source export.sh first}"
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
app=$work/app
cp -r "$repo/bench/app-ab/apps/coex-station" "$app"
rm -rf "$app/build" "$app/sdkconfig"
{
    sed 's/CONFIG_IDF_TARGET="esp32c3"/CONFIG_IDF_TARGET="esp32s3"/' "$repo/bench/app-ab/sdkconfig.base"
    sed '/CONFIG_IDF_TARGET/d' "$repo/bench/app-ab/apps/coex-station/sdkconfig.defaults"
    echo 'CONFIG_IDF_TARGET="esp32s3"'
    echo 'CONFIG_APP_BLE_NONE=y'
} > "$app/sdkconfig.defaults"
( cd "$app" && SDKCONFIG_DEFAULTS=sdkconfig.defaults idf.py set-target esp32s3 >"$work/configure.log" 2>&1 ) \
    || { tail -20 "$work/configure.log"; exit 1; }
( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$work/mac" --idf-build build -j "${JOBS:-8}" >"$work/build_libs.log" 2>&1 ) \
    || { tail -20 "$work/build_libs.log"; exit 1; }
if [[ ${1:-} == --write ]]; then
    python3 -B "$repo/targets/esp32s3/glue/s3_glue.py" regen --mac-libs "$work/mac"
else
    python3 -B "$repo/targets/esp32s3/glue/s3_glue.py" regen --mac-libs "$work/mac" --check
fi
