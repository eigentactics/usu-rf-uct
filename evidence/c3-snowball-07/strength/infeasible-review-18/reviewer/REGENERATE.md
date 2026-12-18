<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings (not shipped: no retail disassembly in tracked files)

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf` (`. $IDF_PATH/export.sh`). Archives (pinned in
`sdk/c3-radio-archives.sha256`), under `$IDF_PATH/components/esp_wifi/lib/esp32c3/`:

| Archive | sha256 |
|---|---|
| `libnet80211.a` | `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290` |
| `libespnow.a` | `5e12275896a7d56ca2cef900ad8a0a8a6dc8a0279c58bf4a7bf55f996620c226` |

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p x && (cd x && riscv32-esp-elf-ar x $L/libnet80211.a wl_cnx.o ieee80211_supplicant.o \
      && riscv32-esp-elf-ar x $L/libespnow.a espnow.o manatick.o)
    for s in cnx_connect_op:wl_cnx.o esp_wifi_set_ap_key_internal:ieee80211_supplicant.o \
             esp_wifi_set_key_internal:ieee80211_supplicant.o esp_wifi_set_sta_key_internal:ieee80211_supplicant.o \
             ppInstallKey:ieee80211_supplicant.o mt_add_peer:manatick.o mt_mod_peer:manatick.o; do
      riscv32-esp-elf-objdump -dr --disassemble=${s%%:*} x/${s#*:} > ${s%%:*}.dis
    done
    riscv32-esp-elf-objdump -dr x/espnow.o > espnow.dis

**ESP-IDF supplicant objects** (open-source, generated). This is the reviewer's default build: the
v6.1.1 softAP example with no `sdkconfig.defaults` (`idf.py set-target esp32c3 build`). Then:

    O=build/esp-idf/wpa_supplicant/CMakeFiles/__idf_wpa_supplicant.dir/src/rsn_supp/wpa.c.obj
    riscv32-esp-elf-objdump -dr $O > wpa_obj.dis
    for f in wpa_supplicant_install_ptk wpa_supplicant_activate_ptk wpa_supplicant_install_gtk; do
      riscv32-esp-elf-objdump -dr --disassemble=$f $O > $f.dis; done

The retail build's `wpa.c.obj` gives the same offsets.

`off.s`: `riscv32-esp-elf-gcc -S` of `off.c` with the build's include paths (`inc/` and the ESP-IDF
component includes).
