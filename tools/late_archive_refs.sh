#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# List C replacements (globals defined in libmain) that archives linked after
# libmain reference; tools/late-archive-refs.txt must cover all of them.
#   tools/late_archive_refs.sh local/cumulative-check/removed
set -euo pipefail
build=${1:?build directory}
nm=$(ls ~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-nm | tail -1)
lib=${IDF_PATH:-$HOME/esp/esp-idf}/components
defs=$("$nm" -g --defined-only "$build/esp-idf/main/libmain.a" 2>/dev/null | awk 'NF==3{print $3}' | sort -u)
undef=$( { for a in "$build"/esp-idf/{esp_wifi,wpa_supplicant,esp_netif,esp_coex,esp_phy}/lib*.a \
                 "$lib"/esp_wifi/lib/esp32c3/lib{pp,core,espnow,mesh,smartconfig,wapi}.a \
                 "$lib"/esp_coex/lib/esp32c3/libcoexist.a "$lib"/esp_phy/lib/esp32c3/libphy.a; do
             [[ -f $a ]] && "$nm" -u "$a" 2>/dev/null | awk '{print $NF}'; done; } | sort -u)
comm -12 <(echo "$defs") <(echo "$undef")
