<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# WITHDRAWN: `g_offchan_packet_lifetime` is always 0 (`ppProcessLifeTime` 0x84 not-taken infeasible)

**Withdrawn 2026-12-19. The claim is false.** The "Relocations" and "Stores" evidence below
searched for relocations naming the symbol. Inside its defining member, `wl_offchan.o`, the object
is addressed through the section anchor `.LANCHOR18` (section `.bss.g_offchan_packet_lifetime`),
and those references don't name it. Lane 1 found it; `../../anchor-audit/anchordiff.py` reproduces
it. The writers are:

| Writer (libnet80211 `wl_offchan.o`) | Store | Value |
|---|---|---|
| `offchan_action_tx_req` 0x22e | `sw s8,0(s9)` (s9 = `.LANCHOR18`, 0x212/0x216) | the requested off-channel lifetime |
| `offchan_action_tx_req` 0x2ec | `sw zero,0(s9)` | 0 |
| `offchan_txop_end` 0x10a | `sw zero,0(a5)` (`.LANCHOR18`) | 0 |

So the word is non-zero during an off-channel action TX, and 0x84's not-taken arm is reachable.
The `tools/infeasible_sites.json` entry for `ppProcessLifeTime` 0x84 is removed in lane 1's libpp
batch, together with a case for that arm. The original text is kept below unchanged, as the record
of what was claimed.

---

# (original) `g_offchan_packet_lifetime` is always 0: `ppProcessLifeTime` 0x84 not-taken infeasible

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. No lemma, priority
or sdkconfig dependency.

## Site

`ppProcessLifeTime` (libpp `pp.o`, sha256 `cc2a0cf5…6333`):

    7c: lui  a4,%hi(g_offchan_packet_lifetime)
    80: lw   a4,%lo(g_offchan_packet_lifetime)(a4)
    84: beqz a4,.L1094          # 0x6a

The not-taken arm (0x86, `slli a5,a4,0xa`) needs the word to be non-zero. Infeasible.

## The word is never written

- **Definition.** It is defined only in libnet80211 `wl_offchan.o` as a 4-byte GLOBAL OBJECT in
  `.bss.g_offchan_packet_lifetime` (`readelf -sW`). `.bss` is zeroed at boot. In the retail link
  map it is at 0x3fc9ab0c.
- **Relocations.** Over all 17 pinned C3 archives (`readelf -rW` of every member), the only
  relocations naming it are the `R_RISCV_HI20`/`R_RISCV_LO12_I` pair of this load in libpp `pp.o`.
  No other member references it, and no data relocation (`R_RISCV_32`) names it, so its address is
  never taken or stored.
- **Stores.** `../lemma-Q/fieldflow.py` (follow mode, with jump-table edges and indirect jumps
  reported) over all 5316 functions of the 14 extracted Wi-Fi/BT archive listings
  (`offlife-scan.json`) finds no store, bulk write or escape of its address.
- **ROM.** No ROM linker script (`esp32c3.rom*.ld`) names it, and no symbol for it exists in
  `esp32c3_rev{0,3,101}_rom.elf`. ROM code reaches flash `.bss` only through published pointers, and
  none points to it (the only reference is the `pp.o` load above).
- **ESP-IDF.** No ESP-IDF C source or header names it. The only mention in the tree is the ESP32-S31
  ROM script `esp32s31.rom.pp.ld`, which is a different chip.

So the load at 0x80 always reads 0, and 0x84 always branches to 0x6a.

## Regenerating the inputs

No listings are shipped. With ESP-IDF v6.1.1's `riscv32-esp-elf` toolchain:

    for a in $IDF_PATH/components/esp_wifi/lib/esp32c3/*.a $IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/*.a; do
      d=x/$(basename $a .a); mkdir -p $d && (cd $d && riscv32-esp-elf-ar x $a)
      riscv32-esp-elf-objdump -dr --no-show-raw-insn $d/*.o > $(basename $a .a).dis
      riscv32-esp-elf-readelf -rW $d/*.o > $(basename $a .a).rel
    done
    python3 -B ../lemma-Q/fieldflow.py --follow $(for f in *.dis; do printf ' %s=g_offchan_packet_lifetime' $f; done) 0 4 --json offlife-scan.json

## Scope

Retail code only; no memory corruption and no debugger writes. Application code that declares the
symbol `extern` and writes it is out of domain: no ESP-IDF header declares it.
