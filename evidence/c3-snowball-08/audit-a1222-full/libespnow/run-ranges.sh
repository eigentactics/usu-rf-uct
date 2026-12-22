#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Reproduce txcbflow2-ranges-results.txt inputs (espnow-ranges, 2026-12-22). Listings are retail
# disassembly: keep them under an ignored directory. usage: run-ranges.sh WORKDIR  (ESP-IDF v6.1.1 at
# $IDF_PATH, toolchain on PATH, esp-rom-elfs 20260528). Each txcbflow2 run takes 10-20 minutes and
# about 300 MB; run them nice'd on a build host.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
W=$1; mkdir -p "$W/lst" "$W/ld-rev3" "$W/ld-rev101"
I=$IDF_PATH/components; R=~/.espressif/tools/esp-rom-elfs/20260528
A="esp_wifi/lib/esp32c3/libpp esp_wifi/lib/esp32c3/libnet80211 esp_wifi/lib/esp32c3/libespnow
   esp_wifi/lib/esp32c3/libmesh esp_coex/lib/esp32c3/libcoexist esp_phy/lib/esp32c3/libphy
   esp_wifi/lib/esp32c3/libcore esp_wifi/lib/esp32c3/libwapi esp_wifi/lib/esp32c3/libsmartconfig
   esp_phy/lib/esp32c3/libbtbb esp_phy/lib/esp32c3/librftest esp_phy/lib/esp32c3/libbttestmode"
F=""
for a in $A; do n=$(basename $a); riscv32-esp-elf-objdump -dr --no-show-raw-insn $I/$a.a > "$W/lst/$n.s"; F="$F $W/lst/$n.s"; done
for r in rev3 rev101; do riscv32-esp-elf-objdump -d --no-show-raw-insn $R/esp32c3_${r}_rom.elf > "$W/lst/rom_$r.s"; done
# ROM linker scripts a default build links: every esp32c3.rom*.ld except eco7 (ESP32C3_REV_MIN_FULL 3);
# a rev-min-101 build also links eco7 (esp_rom/CMakeLists.txt)
cp $I/esp_rom/esp32c3/ld/*.ld "$W/ld-rev101/"; cp $I/esp_rom/esp32c3/ld/*.ld "$W/ld-rev3/"; rm "$W"/ld-rev3/*eco7*
python3 -I "$here/rangeopen.py" --idf "$IDF_PATH" --objdump riscv32-esp-elf-objdump --nm riscv32-esp-elf-nm \
  --archives $(for a in $A; do echo $I/$a.a; done) --rom-elf $R/esp32c3_rev3_rom.elf $R/esp32c3_rev101_rom.elf \
  --rom-lst "$W/lst/rom_rev3.s" "$W/lst/rom_rev101.s" --names-out "$W/open-names.txt" --rom-out "$W/open-rom.txt"
python3 -B "$here/txcbflow2.py" --self-test
for r in rev3 rev101; do
  for cells in --no-cells ""; do
    python3 -B "$here/txcbflow2.py" --flash $F --rom "$W/lst/rom_$r.s" \
      --rom-ld $I/esp_rom/esp32c3/ld/esp32c3.rom.ld $I/esp_rom/esp32c3/ld/esp32c3.rom.eco3.ld \
      --osi-arity "$here/../../libnet80211/proofs2/osi_arity.txt" --rom-reach "$W"/ld-$r/*.ld --wifi-log-fixed \
      $cells --ranges --wdev-slots --open-names "$W/open-names.txt" --open-rom "$W/open-rom.txt" \
      --global-ranges "$here/global-ranges-$r.txt" --rom-elf-clear $R/esp32c3_${r}_rom.elf \
      > "$W/out-$r${cells:+-nc}.txt"
  done
done
