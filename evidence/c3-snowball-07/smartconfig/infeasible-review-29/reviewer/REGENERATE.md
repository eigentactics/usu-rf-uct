<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings and controls (not shipped)

Not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`all/<archive>/`) and their listings (`dis/`, `*.dis`);
- the parsed NVS item table (`items.txt`);
- the scan output (`scan-all*.tsv`);
- the binary-patched control objects (`controls/mutA_*.o`, `mutB*.o`, built from retail
  `ieee80211_nvs.o`).

The hand-written control `controls/mutC.S` is shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    for a in net80211 pp core mesh espnow smartconfig wapi; do
      mkdir -p all/lib$a && (cd all/lib$a && riscv32-esp-elf-ar x $L/lib$a.a)
    done
    mkdir -p dis
    for o in all/*/*.o; do
      riscv32-esp-elf-objdump -dr --no-show-raw-insn "$o" > "dis/$(basename "$(dirname "$o")")-$(basename "$o" .o).dis"
    done
    for f in dis/*.dis; do python3 -I tools/nvsscan.py "$f"; done > scan-all.tsv   # writes into s_wifi_nvs
    # ieee80211_nvs.o reaches the struct through its own anchors (REVIEW.md, Method):
    python3 -I tools/nvsscan.py --alias .LANCHOR5=g_wifi_nvs --alias .LANCHOR6=s_wifi_nvs \
      dis/libnet80211-ieee80211_nvs.dis --all
    # options: --getter NAME=OFF (a function returning a pointer into the struct; ? = unknown offset),
    #          --entry FUNC=REG:OFF (seed a register holding the struct pointer, for callee triage)
    python3 -I tools/loadclamp.py dis/libnet80211-ieee80211_nvs.dis                 # 0 unclamped paths
    riscv32-esp-elf-as -march=rv32imc controls/mutC.S -o mutC.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn mutC.o > mutC.dis
    python3 -I tools/nvsscan.py mutC.dis                                           # six idioms flagged

The patched controls (mutA: one store retargeted to +1480; mutB, mutB2: the range checks in
`wifi_nvs_load` replaced by `nop`) are described in REVIEW.md, and can be rebuilt by patching the
named instructions in an extracted `ieee80211_nvs.o`.

Archive hashes are pinned in `sdk/c3-radio-archives.sha256`.
