<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libsmartconfig global facts: g_SC_Select is in 0..3, g_ET_TimeOut in 15..255

Author: a1222-sc (A-1222 fix fan-out), 2026-12-22. **Approved**: independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22 (`../REVIEW-70.md`). Archives: the 17
pinned C3 radio archives (`tools/c3-radio-archives.sha256`), ESP-IDF v6.1.1. Offsets are from the named
function's section.

These two facts feed `oracle/rv32/w49_global_facts.json`, which the wave49 domain screen
(`targets._w49_global_fields`) uses in place of the census's `non_constant` row for each field. The census
(`w49_global_writers.json`) cannot see either range: each field's only store writes a register, bounded
by a branch or an argument type that a constant-propagation census does not track. A wrong fact can only
label more cases beyond domain (less credit). It cannot admit a value the census rejects.

## 1. g_SC_Select (4 bytes, `.data.g_SC_Select` in `libsmartconfig.a` `sc_sniffer.o`) is in {0, 1, 2, 3}

**Every reference (anchor-aware).**
`evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_SC_Select --archives <the 17 archives>` finds one
definition, `sc_sniffer.o` `.data.g_SC_Select`, with aliases `.LANCHOR2` and the section symbol. Every
reference goes through `.LANCHOR2+0` in `sc_sniffer.o`. None is by name, and no other member refers to it.
- One store: `esp_smartconfig_set_type_local` 0x18/0x1c: an address formation, then a word store of s0.
- Loads (`lui` + `lw`): `sc_PackCallback` 0x12/0x16, `sc_listen_next_channel` 0x8a/0x8e, `sc_add_bss`
  0xae/0xb2, `sc_wifi_scan_done` 0x1a2/0x1a6, `esp_smartconfig_start_local` 0x202/0x206,
  `esp_smartconfig_get_type` 0x0/0x4 and `esp_smartconfig_get_rvd_data` 0x0/0x4.
- Address only: `sc_channel_timer_cb_local` 0x34/0x38/0x40 leaves the address in a4 and s0.
  - a4 is used only by the word load through it at 0x3c and is then overwritten (0x3e sets it to 3).
  - s0 (callee-saved) is used only by the word load through it at 0x64, and is restored at 0x12.
  - So neither register stores to the object.

No ESP-IDF source, header or example names `g_SC_Select`, and no C3 ROM linker script does
(`grep -rl` over `components`, `examples`, `tools` and `components/esp_rom/esp32c3/ld`). The
libsmartconfig census run with `--data` (`tools/mesh_global_writers.py`, anchor- and addend-aware) agrees
that the field has no escape and only one writer, `esp_smartconfig_set_type_local`.

**Values.**
- The linked initial value is 2 (`.data.g_SC_Select` bytes `02 00 00 00`).
- `esp_smartconfig_set_type_local`:
  - 0x6 copies a0 to s0;
  - 0x8 calls `smartconfig_get_status`, and 0x10 branches on a non-zero result and returns -1 without storing;
  - 0x12 sets a5 to 3;
  - 0x14, an unsigned branch when 3 < s0, skips the store when s0 > 3 (unsigned);
  - 0x1c stores s0 as a word. s0 is not written between 0x6 and 0x1c, so the stored word is s0 <= 3.
- The word is aligned and written by one `sw`, and every read is one `lw`, so no reader sees a torn value.
- The field therefore holds 0, 1, 2 or 3 at every point. The bound holds whatever the caller passes
  (`esp_smartconfig_set_type(smartconfig_type_t)`, through IPC), because it is the body's own test.

## 2. g_ET_TimeOut (4 bytes, `.data.g_ET_TimeOut` in `sc_esptouch.o`) is in 15..255

**Every reference.** The same `anchorrefs.py` run gives:
- One store, by name, in another member: `sc_sniffer.o` `esp_esptouch_set_timeout_local` 0x1c/0x20
  (a word store of a0).
- Three loads through `.LANCHOR6+0` in `sc_esptouch.o`: `TOUCH_Find_sync_ht20_end.constprop.0`
  0x1d4/0x1d8, `TOUCH_Find_sync_ht20` 0x5f4/0x5f8 and `TOUCH_Find_sync_ht40` 0x2da/0x2de.

ESP-IDF source and the ROM linker scripts do not name it. The census agrees: no escape, and one writer.

**Values.**
- The initial value is 46 (bytes `2e 00 00 00`).
- `esp_esptouch_set_timeout_local`:
  - 0x6 copies a0 to s0, and 0x10 branches on a non-zero `smartconfig_get_status` result returns without storing;
  - 0x12..0x1a: a0 := s0 if s0 >= 15 (unsigned), else 15;
  - 0x20 stores a0.
- Its only reference is `esp_esptouch_set_timeout` (`sc_sniffer.o` 0x2/0x8, `lui`/`mv`). That function
  passes it to `esp_wifi_ipc_internal` with the caller's a0 as the argument (0x6 saves a0 to the stack).
- `esp_esptouch_set_timeout(uint8_t time_s)` (`esp_smartconfig.h` line 108) is public. Under the RV32
  psABI, the caller passes a `uint8_t` argument zero-extended to XLEN, so a0 is in 0..255. The stored
  value is therefore in 15..255.
- 46 is in that range.

## Use

`w49_global_facts.json`: `g_SC_Select+0:4` values {0, 1, 2, 3}; `g_ET_TimeOut+0:4` range [15, 255].
`tools/test_wave49_globals.py` checks four things:
- each fact overrides only a `non_constant`, non-escaping census row;
- the linked initial value is admitted;
- the fixture's fill pattern in g_SC_Select is labelled;
- removing the fact, or running the census without `--data`, lets that pattern through (mutation controls).

## Regenerating

    . $IDF_PATH/export.sh
    A=$(awk -v p=$IDF_PATH '{print p"/"$2}' tools/c3-radio-archives.sha256)
    python3 evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_SC_Select g_ET_TimeOut --archives $A
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_smartconfig_set_type_local sc_sniffer.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_esptouch_set_timeout_local sc_sniffer.o
    riscv32-esp-elf-objdump -s -j .data.g_SC_Select sc_sniffer.o; riscv32-esp-elf-objdump -s -j .data.g_ET_TimeOut sc_esptouch.o
