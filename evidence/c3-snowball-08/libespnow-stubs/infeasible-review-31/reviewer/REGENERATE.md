<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating review 31's inputs and controls (not shipped)

These are not shipped, because no retail disassembly, retail objects or instruction encodings are
tracked:
- the extracted members (`espnow/espnow.o`, `espnow/manatick.o`, `net/ieee80211_action_vendor.o`,
  `net/ieee80211_output.o`, `net/wl_chm.o`);
- their listings (`*.dis`);
- the five binary-patched control objects (`mut/*.o`).

`hashes.txt` lists the sha256 of every one of them, so a regenerated copy can be checked byte for
byte. `controls.txt` keeps each control's offset and mnemonic, with the encodings removed.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p espnow net mut
    (cd espnow && riscv32-esp-elf-ar x $L/libespnow.a espnow.o manatick.o)
    (cd net && riscv32-esp-elf-ar x $L/libnet80211.a ieee80211_action_vendor.o ieee80211_output.o wl_chm.o)
    sha256sum espnow/*.o net/*.o                    # compare with hashes.txt
    for o in espnow/*.o net/*.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn "$o"; done > all.dis
    python3 -I tools/retset.py ...                  # as recorded in retset-original.txt

Each control mutant is one instruction patched by `tools/patch.py SRC DST OFFSET OLDHEX NEWHEX`, at
the offset and to the mnemonic `controls.txt` names. Take OLDHEX from the regenerated listing at that
offset, and assemble NEWHEX from the mnemonic. The return set the tool then derives must change as
`controls.txt` shows; all five controls are caught.
