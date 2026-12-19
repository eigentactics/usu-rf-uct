<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These are left out: the listings (`*.dis`), the extracted archive members (`pp/`, `net/`, `mesh/`,
`other/`), and the three mutant controls (`mutants/*.S`, `*.o`). The mutants transcribe retail
functions, so they count as retail code.

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`) in an empty `reviewer/` directory.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p pp net mesh
    (cd pp && riscv32-esp-elf-ar x $L/libpp.a) && (cd net && riscv32-esp-elf-ar x $L/libnet80211.a) \
      && (cd mesh && riscv32-esp-elf-ar x $L/libmesh.a)
    # other/<archive>/*.o: the remaining pinned C3 archives (libcore, libespnow, libsmartconfig,
    # libwapi, libphy, libbtbb, libcoexist, libbtdm_app), each extracted into its own directory.
    for f in lmacSetTxFrame ppTxPkt ppMapTxQueue ppProcessTxQ ppRxPkt ppRxFragmentProc ppCalTxAMPDULength; do
      riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $L/libpp.a > $f.dis; done
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=wdev_funcs_init $L/libpp.a > wdev_funcs_init.dis
    for m in lmac pp pm wdev; do riscv32-esp-elf-objdump -dr --no-show-raw-insn pp/$m.o > $m.dis; done
    for r in rev0 rev3 rev101; do E=~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf
      riscv32-esp-elf-objdump -d --no-show-raw-insn $E > rom_$r.dis
      riscv32-esp-elf-objdump -d --no-show-raw-insn --disassemble=lmacTxFrame $E > rom_lmacTxFrame_$r.dis; done

`libpp.a` sha256 is `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`.

The mutant controls, rebuilt from their descriptions with `riscv32-esp-elf-gcc -march=rv32imc -c`:
- **A** (`mutA_anchor_store`): a function that stores a byte to its own data object's +46 through
  that object's section anchor, with no symbol relocation naming the object. `writers.py lmacConfMib 46`
  must report it.
- **B** (`mutB_cb_extra`): `esp_mesh_pm_tx_data_process` with a third arm that stores 2 through its
  argument. `constset.py` must report the constant set {0, 1, 2}.
- **C** (`mutC_kick0`): a caller of `ppTxPkt` that passes a1 = 0. The kick scan must flag it.
