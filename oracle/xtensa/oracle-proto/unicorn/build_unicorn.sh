#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the Unicorn Xtensa (ESP32-S3) engine at the pinned commit.  Nothing is installed.
#
#   build_unicorn.sh SOURCE [WORK] [--unit-tests]
#
#   SOURCE  the unicorn-xtensa fork: a git directory (a checkout or a bare repository) or a
#           `git bundle` file made from it.  The engine source is GPLv2 and third-party, so it
#           is never copied into this repository; each host builds it from its own copy.
#   WORK    where to check out and build (default: work/ beside this script, git-ignored).
#           WORK/tree is the checkout, WORK/build the library and its Python binding's target.
#   --unit-tests  also build Unicorn's own unit tests in the same xtensa+riscv configuration
#           (WORK/build-tests) and run test_xtensa and test_riscv, which must pass.
#
# The script fetches from SOURCE into WORK/tree, checks out exactly PIN, verifies that HEAD is PIN
# and the tree is clean, builds libunicorn.so.2 for xtensa and riscv (the C3 harness uses the same
# library) with cmake and ninja from ~/.espressif/tools, and writes WORK/build/UNICORN_COMMIT.
# uxt.py refuses a build whose stamp is not PIN.  A git commit id is a hash of the tree and its
# history, so the checkout cannot differ from the pinned source without the id differing.
set -euo pipefail

PIN=03093ea266a4ca999af08830ff4cdcfd95f0ba2d

here=$(cd "$(dirname "$0")" && pwd)
source="" work="" unit_tests=0
for arg in "$@"; do
  case "$arg" in
    --unit-tests) unit_tests=1 ;;
    -*) echo "unknown option $arg" >&2; exit 2 ;;
    *) if [[ -z "$source" ]]; then source=$arg; elif [[ -z "$work" ]]; then work=$arg; else echo "too many arguments" >&2; exit 2; fi ;;
  esac
done
[[ -n "$source" ]] || { sed -n '2,19p' "$0" >&2; exit 2; }
[[ -e "$source" ]] || { echo "no such fork directory or bundle: $source" >&2; exit 1; }
source=$(realpath "$source")
work=$(realpath -m "${work:-$here/work}")

newest() { ls -d "$1"/*/ 2>/dev/null | sort -V | tail -1; }
cmake_dir=$(newest "$HOME/.espressif/tools/cmake")
ninja_dir=$(newest "$HOME/.espressif/tools/ninja")
[[ -x "${cmake_dir}bin/cmake" && -x "${ninja_dir}ninja" ]] || {
  echo "cmake and ninja are expected under ~/.espressif/tools (ESP-IDF's install.sh puts them there)" >&2; exit 1; }
export PATH="${cmake_dir}bin:${ninja_dir%/}:$PATH"
export PKG_CONFIG=/bin/true      # qemu/configure only checks that a pkg-config binary exists

mkdir -p "$work"
tree=$work/tree
[[ -d "$tree/.git" ]] || git init --quiet "$tree"
# by path, into a private ref namespace: no remote is configured anywhere.  Every ref of the source
# is taken, and its HEAD, so that the pin is found on a branch, under a tag or in a detached checkout.
git -C "$tree" -c fetch.fsckObjects=true fetch --quiet --no-tags "$source" '+refs/*:refs/uxt-source/*'
git -C "$tree" cat-file -e "$PIN^{commit}" 2>/dev/null ||
  git -C "$tree" -c fetch.fsckObjects=true fetch --quiet --no-tags "$source" HEAD 2>/dev/null || true
git -C "$tree" cat-file -e "$PIN^{commit}" 2>/dev/null || {
  echo "the pinned commit $PIN is not in $source" >&2; exit 1; }
git -C "$tree" checkout --quiet --force --detach "$PIN"
git -C "$tree" clean --quiet -fdx
head=$(git -C "$tree" rev-parse HEAD)
[[ "$head" == "$PIN" ]] || { echo "checkout is $head, not the pinned $PIN" >&2; exit 1; }
[[ -z "$(git -C "$tree" status --porcelain)" ]] || { echo "checkout of $PIN is not clean" >&2; exit 1; }
echo "source: $source"
echo "commit: $head ($(git -C "$tree" log -1 --format=%s))"

build() {   # build DIR TESTS(ON|OFF)
  rm -rf "$1"
  cmake -S "$tree" -B "$1" -G Ninja -DCMAKE_BUILD_TYPE=Release -DUNICORN_ARCH="xtensa;riscv" \
        -DUNICORN_BUILD_TESTS="$2" > "$work/$(basename "$1")-cmake.log" 2>&1
  ninja -C "$1" > "$work/$(basename "$1")-ninja.log" 2>&1 || { tail -30 "$work/$(basename "$1")-ninja.log" >&2; exit 1; }
}

start=$(date +%s)
build "$work/build" OFF
echo "$PIN" > "$work/build/UNICORN_COMMIT"
{
  echo "commit $PIN"
  echo "arch xtensa;riscv"
  echo "cmake $(cmake --version | head -1)"
  echo "ninja $(ninja --version)"
  echo "cc $(cc --version | head -1)"
  echo "sha256 $(sha256sum "$work/build/libunicorn.so.2" | cut -d' ' -f1) libunicorn.so.2"
} > "$work/build/BUILD_INFO"
echo "built: $work/build/libunicorn.so.2 in $(( $(date +%s) - start )) s," \
     "$(grep -c 'warning:' "$work/build-ninja.log" || true) compiler warnings"
sed 's/^/  /' "$work/build/BUILD_INFO"

if (( unit_tests )); then
  build "$work/build-tests" ON
  status=0
  for t in test_xtensa test_riscv; do
    if "$work/build-tests/$t" > "$work/$t.log" 2>&1; then
      echo "unit test $t: PASS ($(grep -c 'PASSED\|OK' "$work/$t.log" || true) lines), log $work/$t.log"
    else
      echo "unit test $t: FAIL, log $work/$t.log"; tail -15 "$work/$t.log"; status=1
    fi
  done
  exit $status
fi
