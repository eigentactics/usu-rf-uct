#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate lmk-census.txt (PROOF-mt_get_lmk-a0.md): every relocation naming mt_get_lmk in the 17
# pinned C3 archives; every relocation in libnet80211 ieee80211_action_vendor.o against the anchor
# of .bss.get_key_cb (.LANCHOR0) or that section's own symbol, with the instruction it patches;
# the ROM linker scripts and ROM ELFs (rev0/3/101) for the names involved; ESP-IDF sources for
# mt_get_lmk. Needs ESP-IDF v6.1.1 sourced (IDF_PATH, riscv32-esp-elf binutils).
set -euo pipefail
cd "$(dirname "$0")/../../.."
: "${IDF_PATH:?source ESP-IDF first}"
OD=riscv32-esp-elf-objdump RE=riscv32-esp-elf-readelf NM=riscv32-esp-elf-nm
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# lmk-census.sh output (espnow-refresh)"
echo "## relocations naming mt_get_lmk (17 pinned archives)"
while read -r sha path; do
    a="$IDF_PATH/$path"
    echo "$sha  $a" | sha256sum -c --quiet
    $OD -r "$a" | awk -v A="$(basename "$a")" '/^In archive|file format/{m=$1} /RELOCATION RECORDS FOR/{s=$4} $3=="mt_get_lmk"{print A, m, s, $1, $2, $3}'
done < tools/c3-radio-archives.sha256
N="$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
(cd "$tmp" && ar x "$N" ieee80211_action_vendor.o)
O="$tmp/ieee80211_action_vendor.o"
echo "## ieee80211_action_vendor.o: the slot section and its anchor"
$RE -SW "$O" | awk '$2==".bss.get_key_cb"{print "section", $1, $2, "size", $6}'
$RE -sW "$O" | awk '$8==".LANCHOR0"{print "symbol", $8, "value", $2, "section index", $7}'
echo "## relocations against .LANCHOR0 or .bss.get_key_cb, with the patched instruction"
$OD -dr --no-show-raw-insn "$O" | awk '/^[0-9a-f]+ <[^.>][^>]*>:/{f=$2} /^ +[0-9a-f]+:\t/{ins=$0} /R_RISCV_.*(\.LANCHOR0|\.bss\.get_key_cb)$/{gsub(/\t/," ",ins); print f, $2, $3, "|", ins}'
echo "## ROM linker scripts and ROM ELFs: get_iav_key, *_action_vendor_get_key_cb, get_key_cb, mt_get_lmk"
grep -rn -E "get_iav_key|action_vendor_get_key_cb|get_key_cb|mt_get_lmk" "$IDF_PATH/components/esp_rom/esp32c3/ld/" || echo "ld: none"
for r in rev0 rev3 rev101; do
    e=$(ls "$HOME"/.espressif/tools/esp-rom-elfs/*/esp32c3_${r}_rom.elf | tail -1)
    echo "$r: $($NM "$e" | grep -c -E "get_iav_key|action_vendor_get_key_cb|get_key_cb|mt_get_lmk" || true) matching symbols"
done
echo "## ESP-IDF sources (components/, excluding prebuilt archives) naming mt_get_lmk"
grep -rln --exclude='*.a' mt_get_lmk "$IDF_PATH/components" || echo "none"
