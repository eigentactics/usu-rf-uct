<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings and controls (not shipped)

Left out (no retail disassembly or objects tracked): the extracted `sc_airkiss.o` / `sc_sniffer.o`
members (`ar/`) and their listings, and the patched member copies the controls produce (`mut-*/`).

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ar && (cd ar && riscv32-esp-elf-ar x $L/libsmartconfig.a sc_airkiss.o sc_sniffer.o)
    python3 -I tools/check.py ar                       # the original: no unexpected writer
    for k in skip-reset-one-path timer-writer; do
      python3 -I tools/mutate.py ar mut-$k $k           # a patched copy of the members
      python3 -I tools/check.py mut-$k                  # flagged
    done

Both mutated copies are flagged, as REVIEW.md's control table shows.
Archive hashes are pinned in `sdk/c3-radio-archives.sha256` (`libsmartconfig.a` `ed4b637c…`).
