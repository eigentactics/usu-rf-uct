<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# KISS_Find_channel_trans 0x156 (taken): the AirKiss guide count after its increment

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_airkiss.o`; offsets are from `KISS_Find_channel_trans`.

## Claim

0x156 `blez s3,.L312` tests the signed 16-bit count at `pAKGuideGlob+8`, right after this body
increments it (0x136 `lhu a5,8(s0)`, 0x140 `addi a5,a5,1`, 0x146 `sh a5,8(s0)`, 0x152 `lh s3,8(s0)`).
On every path the count is 0 before the increment, so it is exactly 1 at 0x156: the taken arm
(count ≤ 0) is unreachable in the domain. This also bounds the array store at 0x14e
(`sh s3,8(a5)` with a5 = s0 + 2·count) to `pAKGuideGlob+10`, inside the 34-byte guide block
(`KISS_Init_guide_glob`: `_wifi_calloc(34, 1)`; the 216-byte allocation is `pAkTrans`, made by
`KISS_Init_Glob_Trans`).

The coordinator's requirement (2026-12-18) is that a reset or cap bounds the count on every path,
counting what a peer can send. Here the count never reaches 2: every invocation that increments it
also resets it before returning, whatever the frames are.

## 1. s0 is pAKGuideGlob throughout

`.LANCHOR0` in `sc_airkiss.o` is `pAKGuideGlob` (oracle/rv32/packet.py's anchor map). s0 is loaded
from it at 0x38 (`lw s0,0(a5)`) and not reassigned before 0x152; the first reassignment is 0x1bc
(`lw s0,332(a5)`, the log slot), after the test.

## 2. Writers of pAKGuideGlob+8

In the 17 pinned C3 archives, `pAKGuideGlob` is referenced by name only in `sc_sniffer.o`
(`sc_channel_timer_cb_local`, `smartconfig_get_status`). Those functions load it and access only the
bytes at +24..+31: `sb` at +26 and +29, `lbu` at +24, +25, +26, +28 and +31. Through `.LANCHOR0`, it
is referenced by `KISS_Init_guide_glob`, `KISS_Free_guide_glob`, `KISS_Find_channel_end`,
`KISS_Find_channel_trans` and `KISS_Find_channel_direct`. Their stores at +8 are:
- `KISS_Init_guide_glob`: the allocation `_wifi_calloc(34, 1)`, which zero-fills (no explicit store);
- `KISS_Find_channel_end` 0xc0: `sh zero,8(a5)`;
- `KISS_Find_channel_trans` 0x146 (the increment) and 0x212 (`sh zero,8(a5)`, a5 reloaded from
  `.LANCHOR0` at 0x20e). The `sw zero,8(s2)` at 0x21a writes an AP-list node (s2), not the glob;
- `KISS_Free_guide_glob`: none.
- `KISS_Find_channel_direct`: no store at +8 by name, but one variable-index store,
  `sh s0,0(a5)` at 0x12c with a5 = glob + 2·(its own int16 count at +0). It reaches +8 only if
  that count is 4, and direct resets the count at 0x19a on every path past its own `blez`, the same
  invariant as here.
- This body's own variable-index store at 0x14e reaches +8 only with a count of -1 at entry, which
  the invariant excludes.

So outside this body the count is only ever 0 (allocation) or set to 0.

## 3. Every path from the increment resets it before returning

If 0x156 is not taken, execution continues at 0x15a, and every path from there reaches `.L317`
(0x20e/0x212), the reset:
- 0x174 `beqz a0,.L313`:
  - `.L313` (0x2ea) goes to `.L319` (directly, or through 0x2ee..0x302).
  - `.L319` 0x30c goes to `.L317` when the log flag is not 1. Otherwise it runs the logging guards and
    the log call (0x318..0x366) and falls into `.L320`.
  - `.L320` (0x368..0x374) goes to `.L317` from both NULL guards, and after its own log call jumps
    there (0x3ba `j .L317`).
- 0x178 `blt` → `.L314` (0x17e..0x1a4, memcpy) → `.L315`; 0x17c `bnez` → `.L315`; otherwise falls
  into `.L314`.
- `.L315` (0x1a8) goes to `.L317` at 0x1ae / 0x1ba / 0x1c0, or after the log call at 0x20c falls
  into `.L317` at 0x20e.

The window from the increment (0x146) to the reload at 0x152 contains no call. Between 0x152 and
the reset at 0x212 the calls are memcmp, memcpy, the OS log-timestamp slot (+340) and the log writer
(+332). The log writer runs only when `SnifGlob+24 == 1`. Through ESP-IDF's `_log_write` it can run
an application vprintf hook (`esp_log_set_vprintf`) on the Wi-Fi task, and such a hook could call
`esp_smartconfig_stop()` / `esp_smartconfig_start()` inline. Neither outcome reaches the arm:
- stop alone leaves `pAKGuideGlob` NULL, and the reset at 0x20e/0x212 then stores to NULL+8 and
  faults;
- stop then start gives a fresh zero-filled block.
The count at 0x156 was read before any of these calls.

## 4. No interleaving

All five functions with access to `pAKGuideGlob` run on the Wi-Fi task:
- frame processing: the promiscuous RX callback `sc_PackCallback`, reached through
  `ppProcessRxPktHdr`, which is called only from `ppTask`;
- timer callbacks posted through `esp_wifi_ipc_internal`;
- the start/stop IPC handlers. `ieee80211_ioctl` runs them inline when `current_task_is_wifi_task()`
  is true, and posts them to the Wi-Fi task with `pp_post(6, ...)` otherwise.
So no other writer runs between the increment and the reset. This relies on the pinned default
sdkconfig.

Hence the count is 0 when each invocation starts, and 1 at 0x152/0x156. The taken arm needs a count
of 0 or less after the increment, that is −1 or 32767 before it, which never occurs.

## Domain boundary for the Wi-Fi-task premise (review 36)

This proof's serialisation premise, that smartconfig's callbacks and handlers run only on the
Wi-Fi task (ppTask), holds in domain. One path runs smartconfig scan code on another task. The
OBSS-scan timer `cnx_obss_scan_timeout` is an esp_timer callback, and it reaches
`scan_cancel` → `chm_cancel_op` → `scan_done` → `sc_wifi_scan_done` on the esp_timer task. It is
gated by `g_ic`+572 bit 0, which only `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)` sets,
and that is declared in `esp_private/wifi.h`. Private headers are not public API, so the path is out of
domain (coordinator ruling, 2026-12-19), and this proof's verdict stands. See
`PROOF-sc_wifi_scan_done-list.md` §3.

## Regenerate

```sh
. ~/esp/esp-idf/export.sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3
riscv32-esp-elf-objdump -dr --disassemble=KISS_Find_channel_trans $A/libsmartconfig.a
riscv32-esp-elf-objdump -dr $A/libsmartconfig.a | grep -n "pAKGuideGlob"   # by-name references
# .LANCHOR0 references in sc_airkiss.o, and every `sh/sw ...,8(reg)` in those functions:
riscv32-esp-elf-ar x $A/libsmartconfig.a sc_airkiss.o && riscv32-esp-elf-objdump -dr sc_airkiss.o | grep -n "LANCHOR0\|,8("
```
