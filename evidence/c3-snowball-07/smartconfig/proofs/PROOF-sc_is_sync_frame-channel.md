<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_is_sync_frame 0x292 (taken) and 0x1b4 (fall-through): an RX channel of 0

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_broadcast.o`; offsets are from `sc_is_sync_frame`.

## Claim

Both one-way sites have their missing arm only when `sc_is_sync_frame`'s fifth argument (a4, kept
in s1), the RX primary channel, is 0. On the C3 that value is 1..14: the driver writes it from the
current channel, and every write of the current channel passes a 1..14 range check. Channel 14 is
valid with country JP (coordinator note, 2026-12-19), so the domain is 1..14 and only 0 and 15 are
excluded. 15 cannot occur for the same reason as 0.

## 1. Both missing arms need s1 == 0

- **0x292** `beqz s1, .L15`: taken iff s1 == 0. Not taken, it stores s1 at 0x298
  (`sb s1,-1482(a5)`, the record's channel byte) and continues at `.L16`.
- **0x1b4** `bnez a5, .L16` tests the channel byte (`lbu a5,-1482(a5)` at 0x1b0). It is reached at
  `.L15` (0x1a8) along three paths:
  - **`.L14`** (fall-through from 0x15a..0x18e, then 0x190..0x1a4) stores the matched AP's channel,
    `lbu a0,84(s2)` / `sb a0,-1482(a5)` (0x194/0x19c). `.L14` is reached only after 0x14e
    `beqz a4,.L11` with a4 = `lbu 84(s2)`, the same byte, was not taken. So the byte is non-zero.
  - **`.L13` → 0x28c** stores s1 (`sb s1,-1482(a4)` at 0x25a). `.L13` is reached only through 0x15a
    `beq s1,a4,.L13` with a4 = that same non-zero AP channel byte. So s1, and the byte, are non-zero.
  - **`.L11` → 0x292 taken** reaches `.L15` without storing, and only with s1 == 0.

  So the byte at 0x1b0 is non-zero on the first two paths, and 0x1b4 falls through only on the third.

The grader agrees: with every in-domain case, 0x292 goes only to 0x294 and 0x1b4 only to 0x29c (4 and
2 cases). The only case with the other arms is the one labelled beyond domain for channel 0
(`targets.sc_extra_cases`; `tools/regress.py --case-edges DIR sc_is_sync_frame`).

## 2. The fifth argument is rx_ctrl's channel field

- `sc_is_sync_frame` has one caller, `sc_recv_callback_broadcast` (call at +0x74). Its a4 is
  `lw a4,36(sp)`, stored at +0x48 from `lbu a5,21(s3)`, where s3 = a0 is the extract struct.
- That struct is `sc_recv_callback`'s stack struct at sp+8, cleared by `memset(sp+8, 0, 24)` at +0x16.
  Byte +21 (sp+29) is written once, at +0x32 `sb a5,29(sp)`, with
  a5 = `lhu 10(frame)` & 15 (+0x1e, +0x28): the low nibble of the promiscuous packet's rx_ctrl
  half-word at +10. `sc_ieee80211_data_extract`, which fills the struct, stores only at +0, +2, +4,
  +8, +12, +16, +20 and +22, never +21. `sc_recv_callback_broadcast` is called only from
  `sc_recv_callback` (+0x46).
- In ESP-IDF's `wifi_pkt_rx_ctrl_t` (C3 layout, `esp_wifi_types_native.h`) that nibble is
  `unsigned channel: 4; /**< primary channel on which this packet is received */`.

## 3. The driver fills it from the current channel, which is always 1..14

- **The rx_ctrl channel byte.** `wDev_ProcessRxSucData` (libpp, on the RX success path of every
  received frame, sniffer included) writes
  `rx[WDEV_RX_CTRL_CHANNEL_BYTE] = (wDevCtrl.second_channel << 4) | (wDevCtrl.channel & 15)`
  before the frame is classified. `WDEV_RX_CTRL_CHANNEL_BYTE` is 10 (our C,
  `rate_helpers/wDev_ProcessRxSucData.c`, graded against retail). `wDev_SnifferRxData` then copies
  the rx_ctrl head into the packet it posts to the promiscuous callback without changing it.
- **`wDevCtrl.channel` has one writer:** `wDev_SetCurChannel` (`wDevCtrl.channel = channel[0]`). In
  the 13 pinned C3 Wi-Fi/PHY/BT archives its only reference is a call from `ic_set_current_channel`
  (libpp), and that function's only reference is a call from `chm_set_current_channel` (libnet80211,
  +0x64). Neither name is bound in the C3 ROM scripts.
- **`chm_set_current_channel`** returns, logging "invalid channel", when `ch_num < 1 || ch_num > 14`,
  before it reaches `ic_set_current_channel`. It has eight callers, all in libnet80211:
  `chm_change_channel`, `chm_init`, `chm_return_home_channel`, `ftm_start_initiator_local`,
  `ieee80211_update_channel`, `wifi_set_band_process`, `wifi_set_channel_process` and
  `wifi_softap_start`. Every one of them goes through that check. So `wDevCtrl.channel` only ever
  holds 1..14, or its zero-initialised value if no channel was ever set.
- **The zero-initialised case cannot reach smartconfig.** `sc_recv_callback` runs only from
  `sc_PackCallback`, the promiscuous RX callback. `sc_wifi_scan_done` registers it, and only from the
  scan-done handler of the promiscuous scan smartconfig itself started
  (`esp_wifi_promiscuous_scan_start`). That scan visits its channels as channel-manager operations:
  `chm_change_channel`'s only caller is `chm_start_op`, and it calls `chm_set_current_channel`.
  `chm_init` also sets one at Wi-Fi start, but it may pass a stored NVS channel, so that alone is not
  relied on. A never-set current channel (0) differs from every scan channel, so a completed scan has
  written a valid 1..14 value before any frame reaches the callback.

## Residuals (stated, not counted)

- A store to `wDevCtrl` through a base register already offset into it would not match the symbol
  scan. The fields are written by name in every reconstructed libpp body that touches them, and no
  ROM-bound C3 name writes `wDevCtrl`. The same residual class as review 05's g_osi_funcs_p scan.
- Section 3's last point relies on the promiscuous scan switching channels as `chm_start_op`
  operations, which reach `chm_set_current_channel` through `chm_change_channel`. If a scan could
  finish without switching away from channel 0, the zero-initialised value would survive. That cannot
  happen on the pinned libraries, since 0 is no scan channel, but it is a property of the scan module
  rather than of smartconfig.

## Regenerate

```sh
. ~/esp/esp-idf/export.sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3
riscv32-esp-elf-objdump -dr --disassemble=sc_is_sync_frame $A/libsmartconfig.a        # §1
riscv32-esp-elf-objdump -dr --disassemble=sc_recv_callback $A/libsmartconfig.a        # §2
riscv32-esp-elf-objdump -dr --disassemble=sc_recv_callback_broadcast $A/libsmartconfig.a
riscv32-esp-elf-objdump -dr --disassemble=chm_set_current_channel $A/libnet80211.a    # §3
for a in $A/*.a; do riscv32-esp-elf-objdump -dr $a | grep -n "wDev_SetCurChannel\|ic_set_current_channel"; done
grep -n "channel: 4" $IDF_PATH/components/esp_wifi/include/local/esp_wifi_types_native.h
```
