#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
commit=$(sed -n '/^[0-9a-f]/p' "$here/simplicity-sdk.lock")
case $#:${1:-} in
    0:) sdk=${SIMPLICITY_SDK_PATH:?set SIMPLICITY_SDK_PATH or pass SDK_DIR} ;;
    1:*) sdk=$1 ;;
    2:--fetch)
        sdk=$2
        mkdir "$sdk"
        git init -q "$sdk"
        git -C "$sdk" lfs install --local
        GIT_LFS_SKIP_SMUDGE=1 git -C "$sdk" fetch --depth 1 https://github.com/SiliconLabs/simplicity_sdk.git "$commit"
        GIT_LFS_SKIP_SMUDGE=1 git -C "$sdk" checkout --detach FETCH_HEAD
        paths=$(awk '!/^#/ {print $2}' "$here/efr32mg21-archives.sha256" | paste -sd,)
        git -C "$sdk" lfs fetch --include="$paths" --exclude="" https://github.com/SiliconLabs/simplicity_sdk.git "$commit"
        git -C "$sdk" lfs checkout "${paths%,*}" "${paths#*,}"
        ;;
    *) echo "usage: $0 [SDK_DIR | --fetch NEW_DIR]" >&2; exit 2 ;;
esac
if [[ $(git -C "$sdk" rev-parse HEAD) != "$commit" ]]; then
    printf 'Simplicity SDK checkout must be at %s\n' "$commit" >&2
    exit 1
fi
(cd "$sdk" && awk '!/^#/' "$here/efr32mg21-archives.sha256" | sha256sum -c -)
