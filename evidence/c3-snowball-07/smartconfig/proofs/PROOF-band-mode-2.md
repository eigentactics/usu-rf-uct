<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Two more band sites: sc_recv_completed 0x3ae and TOUCH_Deal_with 0x135e never fall through

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`). Offsets are from the named function.

## Claim

| Body | Site | Outcome claimed unreachable |
|---|---|---|
| `sc_recv_completed` (`sc_esptouch_v2.o`) | 0x3ae `bne a5,a4` | the fall-through (to 0x3b2) |
| `TOUCH_Deal_with` (`sc_esptouch.o`) | 0x135e `bne a0,a5` | the fall-through (to 0x1362) |

## Bases (both established by review 29)

- (A) `chm_get_band_from_chan` returns 1 for every argument: `li a0,1; ret` in libnet80211
  `wl_chm.o`, the only definition in the 19 C3 archives, and not ROM-bound.
- (B′) the band-mode word `g_wifi_nvs->+1480` is in {0, 1} on the C3, never 2 or 3 (see coordinator
  for the 0 path). This is the corrected basis on which review 29 approved the sites needing the
  word to be 3.

## sc_recv_completed 0x3ae

- 0x3ac (.L115) has a single CFG predecessor, 0x228 `bltu s6,a4,3ac`, by its taken arm.
- At 0x228:
  - `s6` is defined only by 0x21e `li s6,1`;
  - `a4` is defined only by 0x224 `addi a4,a5,-1`, where a5 is the word w loaded at 0x220
    `lw a5,1480(a5)`.

  The branch is taken iff `w − 1 > 1` (unsigned). With w in {0, 1}, that means w = 0.
- At 0x3ae the only reaching definition of a5 is that same load (0x220). a4 is 3 (0x3ac `li a4,3`).
- So whenever 0x3ae executes, it compares w = 0 with 3: `bne` is always taken (to .L114, 0x262), and
  the fall-through is unreachable.

Review 29 rejected "0x3ae not reached", because w = 0 reaches it. It noted that "never falls through"
is the approvable form: this is that claim. The sites behind the fall-through (0x3da, 0x3f8, 0x404,
0x40c) are already approved by review 29.

## TOUCH_Deal_with 0x135e

- At 0x135e:
  - `a0` is defined only by the call at 0x1354 to `chm_get_band_from_chan` (`R_RISCV_CALL`; the
    argument is the AP node's channel byte, +84);
  - `a5` is defined only by 0x135c `li a5,2`.
- By (A), a0 = 1 ≠ 2, so `bne` is always taken (to .L440, 0x1372), and the fall-through
  (0x1362..0x1370: `s8++`, then clearing +111) is unreachable.
- Pinning 0x135e removes no other site's outcome: `tools/pinned_cfg.py` reports only 0x135e itself.
  Nothing here relies on what `s8` never being incremented implies downstream.

## Not claimed: the other one-way sites of TOUCH_Deal_with

These are not offered for review: they are reachable in domain and need cases.
- 0x3a0 and 0x4d6 test `ap->ssid[0] == 0` after `strlen(ap->ssid) == s6`. `s6` is the decoded SSID
  length, `(total − 9) − password length`, and `ap` walks the scan list. Their taken arms need the
  phone to send a zero-length SSID while the scan list holds a hidden network.
- 0xe10 `bltu 104, b` tests a decoded byte (sp+41) right after its CRC check. Its taken arm needs a
  peer frame with b > 104 and a matching CRC.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch_v2.o sc_esptouch.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=TOUCH_Deal_with sc_esptouch.o
    python3 <repo>/tools/pinned_cfg.py sc_esptouch_v2.o sc_recv_completed 3ae:taken
    python3 <repo>/tools/pinned_cfg.py sc_esptouch.o TOUCH_Deal_with 135e:taken

Reaching definitions: review 05's `rd.py` (`analyse`), as `tools/stub_retsets.py` uses it.
