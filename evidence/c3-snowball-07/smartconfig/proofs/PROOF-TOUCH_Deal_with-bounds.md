<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# TOUCH_Deal_with 0x3a0, 0x4d6 and 0xe10: re-checks of bounds the decoder already enforced

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_esptouch.o`. Offsets are from `TOUCH_Deal_with`.

These three sites were first classified as case-reachable. Tracing the dataflow for the cases showed
that each re-tests a fact an earlier branch on every path already guarantees. Searches did not reach
them either: a 1 h `sc_cases.py` run (508,440 iterations) and 1,500 pipeline chains, plus directed
v1 chains with an empty SSID and with a payload longer than any app sends.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x3a0 | `beqz a5,3d2` (a5 = `ap->ssid[0]`) | taken |
| 0x4d6 | `beqz a4,58c` (a4 = `ap->ssid[0]`) | taken |
| 0xe10 | `bltu a5,a4,168` (a5 = 104, a4 = the datum index byte) | taken |

No input restriction is assumed: the frames and the scan list are arbitrary. The claims rest only
on the instruction semantics below and on `strlen`.

## 0x3a0 and 0x4d6: the SSID length is at least 1 in the completion block

- The code from .L320 (0x33a) is entered only from 0x2c0 `blt a4,a5,33a`, taken. 0x3f4 is a further
  branch target, but only from inside that code. In that branch:
  - a5 is `total − 9` (0x2be `addi a5,a5,-9`, with the total byte loaded at 0x28e);
  - a4 is the password-length byte (0x2a6 `lbu a4,119(s0)`).

  So .L320 runs only when `pwd < total − 9` (signed; both are bytes zero-extended into registers).
  Before that:
  - 0x29e bounds total to 10..105 (`total − 10 ≤ 95`, unsigned);
  - 0x2ae bounds pwd to `g_pwd_max_len`;
  - 0x2ba rejects `total − pwd > 41`.
- 0x33a/0x340 compute `s6 = zext.b((total − 9) − pwd)`. Under these conditions that is 1..32: no
  byte wrap.
- Reaching definitions (review 05's `rd.py`): the only definition of `s6` reaching 0x398 and 0x4ce
  is 0x340.
- 0x398 `bne s6,a0,3d2` with `a0 = strlen(ap + 51)` (0x390), where `ap` is the scan-list node in
  s3. So at 0x39c..0x3a0, `strlen(ap->ssid) == s6 ≥ 1`. By the definition of `strlen`, the first byte
  is then non-zero, and 0x3a0 `beqz` (a5 = `lbu 51(s3)`, 0x39c) is never taken.
- 0x4ce/0x4d6 repeat the same test on the next loop's node (s0, `strlen` at 0x4c4, `lbu a4,51(s0)` at
  0x4d2) with the same `s6`, so 0x4d6 is never taken either.
- **The SSID bytes cannot change between the `strlen` and the reload.** Everything that touches a
  scan-list node runs on the Wi-Fi task:
  - node contents are written only in `sc_add_bss`, from the scan-done callback, before the node is
    linked;
  - the list is freed only by `esp_smartconfig_stop_local`, which runs through the IPC queue;
  - `TOUCH_Deal_with` runs only from `sc_PackCallback`, the promiscuous RX callback.

  These are serialised on that task, so nothing writes `ap->ssid` between 0x390 and 0x39c, or between
  0x4c4 and 0x4d2. Between each pair the only call is `strlen`, which only reads.

## 0xe10: the datum index was bounded at 0xdbc

- At 0xd8c, `a5 = lhu 36(s1)`. It is the only definition of a5 reaching 0xda4 and 0xdda. (The
  argument does not need a5's source: it holds for any 32-bit a5, as review 30 checked.)
- 0xda4..0xdbc computes `a4 = (a5 − 256) & 0xffff` and rejects (to .L296) when `a4 > 104`. Past
  0xdbc, a5 is in [256, 360].
- The CFG predecessors of .L416 (0xdd6) are 0xdc6 and 0xdd2, both after 0xdbc. 0xdc0's only
  predecessor is 0xdbc. So every path to 0xdda passes the bound.
- 0xdda `sb a5,41(sp)` stores a5's low byte, `a5 − 256`, which is 0..104.
- 0xdd6..0xe08 is straight-line code (0xe08's only predecessor is 0xe04). The only call,
  `esp_crc8(sp + 40, 2)` at 0xdfc, reads those two bytes and writes no memory (C3 ROM CRC-8/MAXIM).
  No store to 41(sp) intervenes.
- 0xe08 reloads that byte, so `bltu 104, b` at 0xe10 is never taken.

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
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch.o
    riscv32-esp-elf-objdump -dr --disassemble=TOUCH_Deal_with sc_esptouch.o

Reaching definitions and predecessors: review 05's `rd.py` `analyse()`. The queries are s6 at
0x398/0x4ce, a5 at 0xda4/0xdda, and the predecessors of 0x33a, 0xdd6, 0xdc0 and 0xe08.
