<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# SnifGlob+20 is never 2: esp_smartconfig_stop_local 0x286 never falls through, 0x31a not reached

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_sniffer.o`. Offsets are from the named function.

## Claim

| Body | Site | Outcome claimed unreachable |
|---|---|---|
| `esp_smartconfig_stop_local` | 0x286 `bne a5,a3` (a3 = 2) | the fall-through |
| `esp_smartconfig_stop_local` | 0x31a `beqz a0` | both (not reached) |

The basis: the 32-bit word `SnifGlob`+20 (the sniffer's protocol-lock state) only ever holds 0, 1
or 3.

## 1. The word's writers

`SnifGlob` is a 32-byte `.bss` object in `sc_sniffer.o` (zero at boot). Its symbol is referenced
only by libsmartconfig members (`riscv32-esp-elf-nm` over the 17 pinned archives). Inside
`sc_sniffer.o` it is `.LANCHOR1`.

The writer scan uses review 29's `nvsscan.py` with its object range set to +20..+23 (one environment
variable added), over every libsmartconfig member. `SnifGlob` is aliased as the tracked object, plus
`.LANCHOR1` in `sc_sniffer.o`. Callees that receive the pointer were scanned with it seeded
(`--entry`), each in the member that defines it: `TOUCH_Deal_with` and `TOUCH_Find_sync_ht20`
(`sc_esptouch.o`), `KISS_Deal_with` (`sc_airkiss.o`) and `sc_pack_handle` (`sc_esptouch_v2.o`;
`sc_sniffer.o` only references it). `sc_pack_handle` and `KISS_Deal_with` overwrite a4 before any
use. `TOUCH_Deal_with` passes it only to `memcmp` (read-only) and to `TOUCH_Find_sync_ht20`, where it
dies at the `memcmp` call. `memcmp` and `__lshrdi3` only read. The scan reports no bulk write over
the word.

One stack spill: `sc_recv_callback_broadcast` stores `&SnifGlob` to `52(sp)` at 0x326. Its only
reload is at 0x3f8, used only for `lbu 24(a5)` before a5 is overwritten, so the spill adds no
writer.

Every store that overlaps +20..+23, with the value stored (review 05's `rd.py` reaching definitions):

| Writer | Store | Value |
|---|---|---|
| `KISS_Find_channel_direct` 0x310 | `sw s6,20(s3)` | 1 (`li s6,1`, 0x1e8) |
| `KISS_Find_channel_end` 0x14e | `sw s0,20(s2)` | 1 (`li s0,1`, 0xb6) |
| `sc_recv_callback_broadcast` 0xb6 | `sw a3,20(a5)` | 3 (`li a3,3`, 0xb4) |
| `sc_recv_callback_ht40_ctrl` 0xee | `sw a4,20(a5)` | 3 (`li a4,3`, 0xec) |
| `TOUCH_Find_sync_ht20` 0x666 | `sw zero,20(s3)` | 0 |
| `TOUCH_Find_sync_ht20_end.constprop.0` 0xb2 | `sw zero,20(s2)` | 0 |
| `TOUCH_Find_sync_ht40` 0x208 | `sw zero,20(s2)` | 0 |

Width and atomicity: `SnifGlob` is 8-aligned, so +20 is word-aligned. Every writer is a single
aligned 32-bit `sw`; there are no byte, halfword or bulk writes to +20..+23. The read (0xec below) is
a single aligned `lw`. RV32 performs each as one single-copy-atomic access, so no interleaving
produces a torn or mixed value. No writer stores a computed value, so allocation failure and callee
returns don't matter.

So the word is in {0, 1, 3} at every point, whatever the order or interleaving of these writers.

Assumption, outside the claim: no out-of-bounds write from another object lands in `SnifGlob`. That
depends on the whole firmware's memory safety and link layout; the claim covers every defined write
to `SnifGlob`.

## 2. The sites

In `esp_smartconfig_stop_local`, s0 is `&SnifGlob` (0xa0, `.LANCHOR1`). 0xec `lw a5,20(s0)` loads the
word, and it is the only definition of a5 reaching 0x286.
- 0xee `bnez a5,1c4` and 0x1c6 `bne a5,1,284` lead to .L52 (0x284) only when the word is not 0 and
  not 1. 0x1c6 is .L52's only predecessor.
- 0x284 `li a3,2`; 0x286 `bne a5,a3,35a`. The word is 3 here, never 2, so the branch is always taken
  and the fall-through (0x28a..) is unreachable.
- `tools/pinned_cfg.py` with 0x286 pinned taken reports only 0x286 itself, and 0x31a, which lies
  behind that fall-through, as not reached.

## Domain boundary for the Wi-Fi-task premise (review 36)

This proof does not use the Wi-Fi-task premise: its argument holds under any interleaving of the
writers (single aligned word accesses). For the record, that premise holds in domain. Its one
exception, the esp_timer OBSS-scan path gated by the private HT2040-coex ioctl
(`esp_private/wifi.h`), is out of domain. See `PROOF-sc_wifi_scan_done-list.md` §3.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a"
    for o in *.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $o > ${o%.o}.dis; done
    # review 29's nvsscan.py with `LO, HI = 1480, 1484` replaced by 20, 24:
    for o in *.o; do python3 nvsscan-20.py --alias SnifGlob=s_wifi_nvs \
        $( [ $o = sc_sniffer.o ] && echo --alias .LANCHOR1=s_wifi_nvs ) ${o%.o}.dis --all; done | grep -P '\tHIT\t|\tBULK'
    # seeded callees, each in its defining member. Expected: the unseeded loop gives exactly the 7
    # writers; seeded, the only HIT is TOUCH_Find_sync_ht20 0x666 (its own `sw zero`, already listed),
    # plus ARG lines for TOUCH_Deal_with (0xcb0, 0xcc2) and TOUCH_Find_sync_ht20 (0x48, memcmp).
    for f in TOUCH_Deal_with:sc_esptouch KISS_Deal_with:sc_airkiss sc_pack_handle:sc_esptouch_v2 TOUCH_Find_sync_ht20:sc_esptouch; do
      python3 nvsscan-20.py --alias SnifGlob=s_wifi_nvs --entry ${f%%:*}=a4:0 ${f##*:}.dis --all; done
    python3 <repo>/tools/pinned_cfg.py sc_sniffer.o esp_smartconfig_stop_local 286:taken
