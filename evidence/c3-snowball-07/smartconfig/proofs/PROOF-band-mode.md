<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Channel band is 1, and band mode is never 3, on the C3: sc_cmp_bssid_crc, sc_recv_completed, TOUCH_Deal_with

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18; revision 2, 2026-12-19, after independent
review 29 (`../infeasible-review-29/`). Archives: the pinned C3 `libsmartconfig.a` and
`libnet80211.a` (`sdk/c3-radio-archives.sha256`). Offsets are from the named function.

**Revision 2.** Review 29 approved 26 of the 29 sites and refuted revision 1's premise (B), "the band
mode word is exactly 1". The word is in {0, 1} on the C3 (see coordinator for the 0 path). These
changes follow:

- `sc_recv_completed` 0x228 and `TOUCH_Deal_with` 0x1388 are taken when the word is 0. They are
  feasible: held (private); see coordinator.
- `sc_recv_completed` 0x3ae is re-proposed as "never falls through" (§3); it is not yet reviewed.
- §2's own write scans are retired. They missed computed-address writers. The review's tools
  (`../infeasible-review-29/reviewer/tools/nvsscan.py`, `loadclamp.py`) replace them.
- §3's 0x1388 target is corrected.
- The archive count is 19, not 17.

## Claim

Two values these bodies branch on are restricted on the pinned C3:

- (A) `chm_get_band_from_chan` returns 1 for every argument;
- (B) the Wi-Fi band-mode word `g_wifi_nvs->+1480` is in {0, 1} on every path, including an
  application that writes the band-mode key into NVS itself. It is never 2 or 3.

Reviewed (review 29, approved):

| Body | Never taken | Never falls through | Not reached at all |
|---|---|---|---|
| `sc_cmp_bssid_crc` (`sc_ieee80211.o`), on (A) | 0x194 | 0x16c, 0x198, 0x1ec | 0x1a4, 0x1b4, 0x1d0, 0x1f2, 0x1fe, 0x20e, 0x222 |
| `sc_recv_completed` (`sc_esptouch_v2.o`) | | | 0x3da, 0x3f8, 0x404, 0x40c |
| `TOUCH_Deal_with` (`sc_esptouch.o`) | | 0x10e0 | 0x10f2, 0x10f6, 0x1104, 0x1116, 0x1126, 0x13b6, 0x13bc, 0x13ca, 0x13de, 0x13ee |

Proposed in revision 2, not yet reviewed: `sc_recv_completed` 0x3ae never falls through.

Held, in domain (no claim): `sc_recv_completed` 0x228, and `TOUCH_Deal_with` 0x1388.

The "not reached" sites come from the function's CFG with the pinned branches given their one
feasible direction (`tools/pinned_cfg.py`; no indirect jumps in any of the three). Regenerate them
with the commands in §5.

## 1. (A) chm_get_band_from_chan

`libnet80211.a`, member `wl_chm.o`: the whole body is `li a0,1` / `ret`. It is the only definition
in the 19 C3 archives. The C3 ROM linker scripts (eco3 and eco7 included) and the rev3/rev101 ROM
symbols don't name it. `tools/stub_retsets.py` derives the same set, {1}. Review 29 confirmed all of
this.

## 2. (B) the band-mode word

`g_wifi_nvs` (`ieee80211_nvs.o`, .data) is set once, by `net80211_data_ptr_init`, to `&s_wifi_nvs`.
`s_wifi_nvs` is a 0x5cc-byte .bss object, so +1480..+1483 is its last word.

Writers of +1480..+1483 (review 29's scan of all members of the Wi-Fi archives, `nvsscan.py`):

1. **NVS load (key 62).** `wifi_nvs_cfg_init` registers NVS key 62 with
   `wifi_nvs_cfg_item_init(name, 62, type 0 (u8), size 1, min 1, max 1, default 1, &s_wifi_nvs+1480)`.
   The descriptor fields are +33 type, +36 min, +40 max, +44 default and +48 pointer. `wifi_nvs_load`
   handles the u8 type as follows:
   - `nvs_get_u8`. On an error it goes to .L160.
   - Otherwise it stores the value with 0x106 `sb`, then tests 0x10c `blt` (value < min) and 0x114
     `bltu` (max < value). Either test goes to .L160.
   - .L160 (0x23a..0x23e) stores the default.

   NVS disabled and the restore path also store the default. So an application that writes any
   value (AUTO = 3 included) to key 62 still gets 1. `loadclamp.py` reports 0 unclamped paths.
   (The raw byte is held at +1480 briefly during the load, on the Wi-Fi task during init, before any
   smartconfig callback can run.)
2. **wifi_nvs_set(62) and wifi_set_band_mode_process (0x56, 0x84).** Every `wifi_nvs_set` call site
   passes a constant key, and only `wifi_set_band_mode_process` passes 62. It is the
   `ieee80211_ioctl` handler of `esp_wifi_set_band_mode`, which on the C3 admits only mode 1:
   - 0 fails `mode − 1 ≤ 2` (unsigned) at 0x20..0x26;
   - 2 and 3 fail `andi a5,s0,2` at 0x4e (0x102).
3. **`wifi_nvs_cfg_init`** `memset(s_wifi_nvs, 0, 1484)`, at init only (0). `wifi_nvs_load` runs next.
4. **A further writer zeroes the word** (0): see coordinator.
5. **No writer of 2 or 3.** Review 29 found no writer of 2 or 3:
   - the other item descriptors end before +1477;
   - the remaining direct stores and bounded bulk writes stay clear of the word;
   - ROM reaches the struct only through its address. No ROM slot names it, and the only
     ROM-bound callees that receive it are the length-checked libc `mem*`/`str*` routines.

So the word the bodies read with `lw` is 0 or 1, and never 2 or 3.

## 3. The pinned branches

**sc_cmp_bssid_crc** (on (A) alone).
- Entry falls to 0x2a..0x30 (`s3 = 0`, `s2 = 0`, `s5 = 2`) and jumps to the node loop 0x150..0x178.
  The only other write of s5 (`li s5,4` at 0x7e) is in the .L14 block (0x6a..0x14e). Every path
  out of that block returns through .L9 or .L22 and never enters 0x150.
- 0x16c `bne a0,s5` compares `chm_get_band_from_chan(node+84)` = 1 with 2: always taken. So
  0x170's `s3++` never runs, and s3 is 0 when the loop ends.
- 0x194 `bne a0,a5` compares the configured channel's band (1) with 1: never taken.
- 0x198 `bne s3,a0` compares 0 with 1: always taken, to .L26. So 0x19c..0x1d4 (0x1a4, 0x1b4,
  0x1d0) is unreachable.
- 0x1ec `bne a0,a5` compares the band (1) with 2: always taken, to .L22. So 0x1f0..0x226 (0x1f2,
  0x1fe, 0x20e, 0x222) is unreachable.

**sc_recv_completed.**
- 0x21e `li s6,1`; 0x220 loads the word w; 0x224 computes `a4 = w − 1`.
- 0x228 `bltu s6,a4` is taken iff `w − 1 > 1` (unsigned): when w = 0 (held), never when w = 1.
- .L115 (0x3ac) is therefore reached only when w = 0. 0x3ae `bne a5,a4` compares w with 3: w is 0
  there, so it is always taken, to .L114 (0x262). It never falls through. This is the re-proposed
  claim.
- The fall-through block 0x3b2.. (0x3da, 0x3f8, 0x404, 0x40c) needs w = 3, so it is unreachable.

**TOUCH_Deal_with.**
- 0x10da loads w, and 0x10e0 `bne a3,a4` compares it with 3: always taken. So the fall-through
  region is unreachable: 0x10e4.., with 0x10f2, 0x10f6, 0x1104, 0x1116 and 0x1126, and .L447
  (0x13b6, 0x13bc, 0x13ca, 0x13de, 0x13ee), which is reached only from 0x10f2 and 0x10f6.
- 0x1382..0x1386 computes `a5 = w − 1`, and 0x1388 `bltu s9,a5` (s9 = 1 from 0xfc4) branches to
  .L432 at 0xffa. That branch is taken when w = 0, so the site is held.

## 4. Assumptions

- Pinned default sdkconfig and the pinned archives. A dual-band target that accepts
  `WIFI_BAND_MODE_AUTO`, or whose `chm_get_band_from_chan` depends on the channel, is outside the claim.
- Flash written by something other than the C3's own Wi-Fi stack or the application's `nvs_*` calls
  is out of domain.

## 5. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set:

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a"
    riscv32-esp-elf-objdump -dr --disassemble=chm_get_band_from_chan wl_chm.o
    riscv32-esp-elf-objdump -dr --disassemble=wifi_nvs_cfg_init ieee80211_nvs.o | grep -B8 'li.*a1,62'
    riscv32-esp-elf-objdump -dr --disassemble=wifi_nvs_load ieee80211_nvs.o
    riscv32-esp-elf-objdump -dr --disassemble=esp_wifi_set_band_mode ieee80211_api.o
    riscv32-esp-elf-objdump -dr --disassemble=wifi_set_band_mode_process ieee80211_ioctl.o
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a"
    riscv32-esp-elf-objdump -dr --disassemble=sc_cmp_bssid_crc sc_ieee80211.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=TOUCH_Deal_with sc_esptouch.o

The writer scan and the load-clamp check: `../infeasible-review-29/reviewer/REGENERATE.md`.

`tools/stub_retsets.py chm_get_band_from_chan` prints {1}. The "not reached" sites, in the
directory holding the extracted libsmartconfig members:

    python3 tools/pinned_cfg.py sc_ieee80211.o sc_cmp_bssid_crc 16c:taken 194:fall 198:taken 1d0:taken 1ec:taken
    python3 tools/pinned_cfg.py sc_esptouch_v2.o sc_recv_completed 3ae:taken     # given w in {0, 1}
    python3 tools/pinned_cfg.py sc_esptouch.o TOUCH_Deal_with 10e0:taken

## Domain boundary for the Wi-Fi-task premise (review 36)

This proof's serialisation premise, that smartconfig's callbacks and handlers run only on the
Wi-Fi task (ppTask), holds in domain. One path runs smartconfig scan code on another task. The
OBSS-scan timer `cnx_obss_scan_timeout` is an esp_timer callback, and it reaches
`scan_cancel` → `chm_cancel_op` → `scan_done` → `sc_wifi_scan_done` on the esp_timer task. It is
gated by `g_ic`+572 bit 0, which only `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)` sets,
and that is declared in `esp_private/wifi.h`. Private headers are not public API, so the path is out of
domain (coordinator ruling, 2026-12-19), and this proof's verdict stands. See
`PROOF-sc_wifi_scan_done-list.md` §3.
