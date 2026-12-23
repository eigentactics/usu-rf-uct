#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Reproduce txcbflow2-ranges-results.txt inputs (espnow-ranges 2026-12-22, review-85 fixes espnow-ranges2). Listings
# are retail disassembly: keep them under an ignored directory.
# usage: run-ranges.sh WORKDIR [DIAG_ELF]  (ESP-IDF v6.1.1 at $IDF_PATH, toolchain on PATH, esp-rom-elfs 20260528;
# DIAG_ELF: a linked default-config application ELF for the R2a/R2b cross-check, e.g. the retail diagnostic image)
# Runs nice'd; each txcbflow2 run takes minutes to tens of minutes and a few hundred MB.
set -euo pipefail
export PYTHONHASHSEED=0   # Ranges memo order (its "cut" count) follows hash order; rows did not differ across unseeded runs
here=$(cd "$(dirname "$0")" && pwd)
W=$1; DIAG=${2:-}
mkdir -p "$W/lst" "$W/ld-rev3" "$W/ld-rev101"
I=$IDF_PATH/components; R=~/.espressif/tools/esp-rom-elfs/20260528
REGI2C=$I/esp_hal_regi2c/esp32c3/rom.regi2c.ld
A="esp_wifi/lib/esp32c3/libpp esp_wifi/lib/esp32c3/libnet80211 esp_wifi/lib/esp32c3/libespnow
   esp_wifi/lib/esp32c3/libmesh esp_coex/lib/esp32c3/libcoexist esp_phy/lib/esp32c3/libphy
   esp_wifi/lib/esp32c3/libcore esp_wifi/lib/esp32c3/libwapi esp_wifi/lib/esp32c3/libsmartconfig
   esp_phy/lib/esp32c3/libbtbb esp_phy/lib/esp32c3/librftest esp_phy/lib/esp32c3/libbttestmode"
F=""
for a in $A; do n=$(basename $a); riscv32-esp-elf-objdump -dr --no-show-raw-insn $I/$a.a > "$W/lst/$n.s"; F="$F $W/lst/$n.s"; done
for r in rev3 rev101; do riscv32-esp-elf-objdump -d --no-show-raw-insn $R/esp32c3_${r}_rom.elf > "$W/lst/rom_$r.s"; done
# ROM linker scripts: a default build (ESP32C3_REV_MIN_FULL 3) links every esp32c3.rom*.ld except the two eco7
# scripts; a rev-min-101 build also links eco7 (esp_rom/CMakeLists.txt). A default build runs on v0.3/v0.4 chips
# (rev3 ROM) and on v1.1 chips (rev101 ROM with the same rev3 scripts; review 85).
cp $I/esp_rom/esp32c3/ld/*.ld "$W/ld-rev101/"; cp $I/esp_rom/esp32c3/ld/*.ld "$W/ld-rev3/"; rm "$W"/ld-rev3/*eco7*
# open-entry census, per ROM image and script set
python3 -I "$here/rangeopen.py" --idf "$IDF_PATH" --objdump riscv32-esp-elf-objdump --nm riscv32-esp-elf-nm \
  --archives $(for a in $A; do echo $I/$a.a; done) --extra-ld "$REGI2C" --names-out "$W/open-names.txt" \
  --readelf riscv32-esp-elf-readelf --labels-out "$W/flash-labels.txt" \
  --rom $R/esp32c3_rev3_rom.elf "$W/lst/rom_rev3.s" "$W/ld-rev3" "$W/open-rom-rev3.txt" \
  --rom $R/esp32c3_rev101_rom.elf "$W/lst/rom_rev101.s" "$W/ld-rev3" "$W/open-rom-v11.txt" \
  --rom $R/esp32c3_rev101_rom.elf "$W/lst/rom_rev101.s" "$W/ld-rev101" "$W/open-rom-rev101.txt"
python3 -B "$here/txcbflow2.py" --self-test
ET=""
if [ -n "$DIAG" ]; then riscv32-esp-elf-nm -n "$DIAG" > "$W/diag-nm.txt"; ET="--elf-text $W/diag-nm.txt"; fi
LD=$I/esp_rom/esp32c3/ld
# run TAG ROM LDSET BIND GLOBAL ELFTEXT: ROM image, the ld scripts the configuration links (roots), the scripts that
# bind flash names to ROM, the PWQ lemma file
run() {
  tag=$1 rom=$2 lds=$3 bind=$4 glob=$5 et=$6
  nice -n 15 python3 -B "$here/txcbflow2.py" --flash $F --rom "$W/lst/rom_$rom.s" --rom-elf $R/esp32c3_${rom}_rom.elf \
    --flash-labels "$W/flash-labels.txt" --rom-ld $bind --osi-arity "$here/../../libnet80211/proofs2/osi_arity.txt" \
    --rom-reach "$W"/ld-$lds/*.ld "$REGI2C" --wifi-log-fixed --no-cells --ranges --wdev-slots \
    --open-names "$W/open-names.txt" --open-rom "$W/open-rom-$tag.txt" \
    --global-ranges "$here/global-ranges-$glob.txt" --rom-elf-clear $R/esp32c3_${rom}_rom.elf $et \
    > "$W/out-$tag.txt"
}
run rev3 rev3 rev3 "$LD/esp32c3.rom.ld $LD/esp32c3.rom.eco3.ld" rev3 "$ET"
run v11 rev101 rev3 "$LD/esp32c3.rom.ld $LD/esp32c3.rom.eco3.ld" rev101 "$ET"
run rev101 rev101 rev101 "$LD/esp32c3.rom.ld $LD/esp32c3.rom.eco3.ld $LD/esp32c3.rom.eco7.ld" rev101 ""
