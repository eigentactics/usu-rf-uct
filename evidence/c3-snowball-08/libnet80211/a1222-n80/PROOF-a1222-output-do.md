<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_wifi_mesh_tx 0x22 and 0x30: ieee80211_output_do's return set (for review)

Author: claude/a1222-n80, 2026-12-22, from the audit fork n80b's derivation, re-checked. Archive:
pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member `ieee80211_output.o`.

## Sites

esp_wifi_mesh_tx calls `ieee80211_output_do` (+0x14) and branches on its result a0:

| Site | Test | Arm claimed infeasible |
|---|---|---|
| 0x22 | `blt 0x3016,a0` | taken (a0 > 0x3016) |
| 0x30 | `beq a0,83` | taken (a0 = 83) |

Fixture cases with output_do results 83, 0x3001, 0x3003, 0x3012 and 0x3017 are labelled beyond
domain. In-domain results 258 and 0x300f were appended as cases (wave27.py).

## The return set

`ieee80211_output_do` (flash body; not ROM-bound) returns, by its epilogue paths:
- 258 (`.L820`: NULL or oversize argument);
- 0x300f (+0xde);
- 257 (+0x122);
- 0 (+0x196);
- the word at sp+12 (+0xba), when `ieee80211_search_node` returns NULL (+0xac).

sp+12 is zeroed at +0x14 and its address is passed only to `ieee80211_search_node` (+0x9e). No other
callee receives a frame address.

`ieee80211_search_node` is ROM-bound (`esp32c3.rom.ld`: 0x40001890, a jump to 0x40043d04 in the
rev3 ROM). The ROM bodies of rev0, rev3 and rev101 store to the out pointer only the constants 0x3002,
0x3004, 0x3006, 0x3007, 0x3015 and 0x3016, each followed by a NULL return. The flash copy stores the
same six constants.

So the result is in {0, 257, 258, 0x300f, 0x3002, 0x3004, 0x3006, 0x3007, 0x3015, 0x3016}. No member
exceeds 0x3016, and 83 is not a member, so both arms are infeasible.

Facts used: the instruction streams of output_do, the three ROM bodies of search_node, and the frame
slot's single escape. No task or callback argument.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=esp_wifi_mesh_tx --disassemble=ieee80211_output_do $A
grep -n ieee80211_search_node $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld
for r in rev0 rev3 rev101; do riscv32-esp-elf-objdump -d --disassemble=ieee80211_search_node \
  ~/.espressif/tools/esp-rom-elfs/*/esp32c3_${r}_rom.elf | grep -E 'lui\s+a5,0x3$|addi\s+a5,a5|sw\s+a5,0\('; done
```
