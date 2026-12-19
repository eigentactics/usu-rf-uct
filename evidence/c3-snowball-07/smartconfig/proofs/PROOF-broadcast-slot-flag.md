<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_recv_callback_broadcast 0x69a: the entry slot's flag is still 0

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_broadcast.o` unless named. Offsets are from
`sc_recv_callback_broadcast` unless named.

**Status: for review, conditional.** Review 33 (`../infeasible-review-33/`) approved the argument only
on condition that the NULL-`g_config_data` case stays outside the proof basis. The case arises when
an application log hook (0x428/0x45c) stops smartconfig and the buffer is not reallocated: the hook
doesn't restart it, or the restart fails early, the allocation fails, or the type isn't v2. Then the
reload at 0x4aa gives NULL and the function faults at 0x4b6, before 0x69a. Under the review-27
standard, a faults-first basis needs a fault-outcome case for that faulting path, and no fixture
models the log hook. So 0x69a stays one-way and is not counted. It is listed with the re-entrant
log-hook sites, and this proof applies once such a fixture exists.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x69a | `bnez a3,4e8` (a3 = `lbu 8(a4)`, a4 = `g_config_data` + 20·s5) | taken (flag != 0) |

Premise, stated as the rule requires: execution is serialised on the Wi-Fi task under the pinned
default sdkconfig (§4). No restriction on frame contents, arguments or callee returns is assumed.

## 1. The slot tested is the entry slot X

- s3 is the argument (0x4 `mv s3,a0`), its only definition. The caller is `sc_recv_callback`, which
  passes its own stack struct (`addi a0,sp,8`) after `sc_ieee80211_data_extract` fills it. This
  function never stores through s3, and s3 never reaches a callee. So `lbu 20(s3)` gives the same X
  at 0x26 and at 0x684.
- At 0x688, s0 is defined only at 0x48e (`zext.b s0,s5`). s5 is the loop counter of .L169 (0x486):
  0 from 0x472, 1 from 0x64a, which jumps back to .L169. 0x4f2 leaves the loop after s5 = 1.
- 0x684 `lbu a4,20(s3)`; 0x688 `bne a4,s0,4e8`. So 0x68c..0x69a run only when s5 == X, and only
  for X in {0, 1}. The flag read at 0x696 is entry X's +8 byte: byte 8 (X = 0) or 28 (X = 1) of the
  `g_config_data` buffer.

## 2. The flag is 0 when the region starts

Every path from the function's entry to 0x684 passes .L152 (0x3ca): `cfgq.py --avoid 3ca 684 696`
reports both unreachable from entry once 0x3ca is removed, with no indirect jump on the way. .L152's only predecessor is 0x344 `beqz a5,3ca`, with a5 = `lbu 8(a6)` and
a6 = `g_config_data` + 20·s0 (0x332..0x340).
- On the first visit to .L168, s0 = X (0x26).
- .L168's other predecessor is 0x6a4, after 0x6a0 has stored 1 to that flag. That visit doesn't take
  0x344.

So the flag of entry X is 0 at 0x340 on every path that reaches 0x696.

## 3. Nothing between 0x340 and 0x696 sets it

These are the stores into the `g_config_data` buffer on paths from 0x3ca to 0x696, over both loop
passes. Offsets are bytes from the buffer's start. s11 is zero-extended to 16 bits at 0x2c8, so
4·s11 ≥ 0.

| Store | Where | Offset written |
|---|---|---|
| 0x3f4 `sb` | slot X +7 | 20X+7 |
| 0x3fa `sh` | slot X +10 | 20X+10..11 |
| 0x478 `sb` | slot X +3 | 20X+3 |
| 0x4d4 `sb` | slot s5 +6 | 20·s5+6 |
| 0x6c2 `sb` (.L167, then 0x4e8 into the s5 = 1 pass) | slot s5 +7 | 20·s5+7 |
| 0x4be, 0x656, 0x67e `sb` | record +42 | 1248·s5+4·s11+42 |
| `sc_pkg_save` (0x4e0), only store `sh a4,0(a0)` | a0 = buffer + 32(sp) | 1248·s5+4·s11+40..41 |
| `sc_try_to_replace_same_pos` (0x664), only store 0x68 `sh s2,8(a3)` | a0 = s5, a1 = s11 | 1248·a0+4·a1+40..41 |

None of these overlaps byte 8 or 28. The other callees on the region's paths:
- `sc_pkg_cmp` only reads (`lhu`, `sub`, `snez`, `ret`).
- `sc_get_data_score` receives only scalars and stores nothing into the buffer. The writer scan
  reports no store in it.
- The two indirect calls, 0x428 and 0x45c, are the osi log hook. They run only behind the
  `SnifGlob+24 == 1` guard at 0x3fe..0x416. Their re-entry is covered in §4.

32(sp) is buffer-relative. It is 44(sp) = (s11+10)·4 (0x30e..0x316), copied at 0x47e and increased
by 1248 per loop pass (0x4ea).

## 4. No other code writes the buffer meanwhile

- **Serialisation.** `sc_recv_callback_broadcast` runs only as
  `sc_PackCallback` → `sc_pack_handle` → `sc_sniffer_cb` → `sc_recv_callback` → here. Those are
  every call edge in the archive. `sc_PackCallback` is the promiscuous RX callback, reached from
  `ppProcessRxPktHdr` on `ppTask` (PROOF-KISS_Find_channel_trans-count §4).
- **The only code that frees the buffer.** `g_config_data` is defined in `sc_esptouch_v2.o`
  (`.LANCHOR0` there) and freed only by `TOUCH_v2_free_glob`. That is called only from
  `esp_smartconfig_stop_local`, whose only reference is the function pointer
  `esp_smartconfig_internal_stop` passes to `esp_wifi_ipc_internal`. `ieee80211_ioctl` runs such
  requests inline on the Wi-Fi task, or posts them there (PROOF-glob-null-rechecks).
- So an app-task stop is queued, and runs after this callback returns. This relies on the pinned
  default sdkconfig: one Wi-Fi task on the single-core C3.
- **An application log hook that restarts smartconfig.** The log hook runs on the Wi-Fi task, so a
  stop/start inside it runs inline (review 28: in domain).
  - `TOUCH_v2_free_glob` frees the buffer and stores NULL to `g_config_data` (0x82).
  - `TOUCH_v2_init_glob` allocates a new buffer only when the pointer is NULL (0x7a). It uses osi
    slot 368, `_wifi_calloc(0xb08, 1)`, which zeroes the buffer. (Slot 352 is `_calloc_internal`;
    review 33 corrected the slot name.)
  - The region reloads the pointer at 0x4aa, so if the restart reallocates, the flag read comes from a
    zeroed buffer and is 0.
  - The proof does not cover a restart that leaves the pointer NULL (a hook that only stops, or a
    restart that fails early, fails to allocate, or is not v2). That path faults at 0x4b6, before
    0x69a. See "Status" above.

## 5. Conclusion

At 0x696 the byte read is entry X's flag. It was 0 at 0x340 and nothing writes it before 0x696, so
0x69a `bnez` is never taken.

## Domain boundary for the Wi-Fi-task premise (review 36)

This proof's serialisation premise, that smartconfig's callbacks and handlers run only on the
Wi-Fi task (ppTask), holds in domain. One path runs smartconfig scan code on another task. The
OBSS-scan timer `cnx_obss_scan_timeout` is an esp_timer callback, and it reaches
`scan_cancel` → `chm_cancel_op` → `scan_done` → `sc_wifi_scan_done` on the esp_timer task. It is
gated by `g_ic`+572 bit 0, which only `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)` sets,
and that is declared in `esp_private/wifi.h`. Private headers are not public API, so the path is out of
domain (coordinator ruling, 2026-12-19), and this proof's verdict stands. See
`PROOF-sc_wifi_scan_done-list.md` §3.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a"
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_callback_broadcast sc_broadcast.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_try_to_replace_same_pos sc_broadcast.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_pkg_save --disassemble=sc_pkg_cmp \
        --disassemble=TOUCH_v2_init_glob --disassemble=TOUCH_v2_free_glob sc_esptouch_v2.o
    Q=<repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py
    python3 $Q sc_broadcast.o sc_recv_callback_broadcast 26:s3 684:s3 688:s0 48e:s5 65e:s11 340:s0 4e0:a5 \
        --preds 3ca 332 684 --avoid 3ca 684 696
    # writer scan: infeasible-review-29/reviewer/tools/nvsscan.py with `LO, HI = 1480, 1484` replaced by
    # 8, 9 (saved as nvsscan-8.py); g_config_data is the pointer variable:
    for o in *.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $o > ${o%.o}.dis
      python3 nvsscan-8.py --alias g_config_data=g_wifi_nvs ${o%.o}.dis --all; done | grep -vP '^(load|store)\t'
    # expected (+7..+9 lines): the +8 writers 0x30a, 0x39c, 0x6a0, sc_try_to_replace_same_pos 0x68 and
    # sc_try_to_sync_pos 0x1d0 (sb zero) with its 36-byte memset 0x1e4; +7 stores 0x3f4, 0x6c2 (in §3),
    # 0x5e0 and sc_is_sync_frame 0xd6. sc_try_to_sync_pos, 0x5e0 and sc_is_sync_frame are not on the
    # region's paths: sc_try_to_sync_pos is called at 0x2f4 (before .L168) and 0x5c2 (on the
    # group-frame branch 0x294 -> .L147 -> .L159); no path from 0x3ca to 0x696 passes either.
