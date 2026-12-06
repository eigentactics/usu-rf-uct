#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
#
# Bring your own SDK: fetch (or check) ESP-IDF v6.1.1 at the pinned commits and verify the
# SHA-256 of every prebuilt radio archive this project reconstructs. Refuses on any mismatch.
# This repository ships no Espressif binaries; everything vendor-derived is regenerated
# from the tree this script verifies.
#
#   sdk/fetch-and-verify.sh                 # verify $IDF_PATH (default ~/esp/esp-idf)
#   sdk/fetch-and-verify.sh --fetch DIR     # clone ESP-IDF v6.1.1 into DIR, then verify
#
# After it passes:  "$IDF_PATH/install.sh" esp32c3,esp32s3 && . "$IDF_PATH/export.sh"
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)

if [[ ${1:-} == --fetch ]]; then
    dir=${2:?usage: $0 --fetch DIR}
    if [[ ! -d $dir/.git ]]; then
        git clone --branch v6.1.1 --depth 1 --recurse-submodules --shallow-submodules \
            https://github.com/espressif/esp-idf.git "$dir"
    fi
    export IDF_PATH=$(cd "$dir" && pwd)
fi
IDF_PATH=${IDF_PATH:-$HOME/esp/esp-idf}
[[ -d $IDF_PATH/components ]] || { echo "no ESP-IDF at $IDF_PATH (set IDF_PATH or use --fetch DIR)" >&2; exit 2; }

fail=0
while read -r path commit name; do
    [[ -z $path || $path == \#* ]] && continue
    got=$(git -C "$IDF_PATH/$path" rev-parse HEAD 2>/dev/null || echo missing)
    if [[ $got != "$commit" ]]; then
        echo "MISMATCH $path ($name): have $got, want $commit" >&2
        fail=1
    fi
done < "$here/esp-idf.lock"

for list in c3-radio-archives.sha256 diagnostic-archives.sha256 s3-archives.sha256; do
    if ! (cd "$IDF_PATH" && grep -v '^#' "$here/$list" | sha256sum --quiet -c -); then
        echo "MISMATCH in archives listed by sdk/$list" >&2
        fail=1
    fi
done

if [[ $fail != 0 ]]; then
    echo "ESP-IDF at $IDF_PATH does not match the pins: refusing." >&2
    exit 1
fi
echo "ESP-IDF at $IDF_PATH matches sdk/esp-idf.lock and all pinned archive hashes."
