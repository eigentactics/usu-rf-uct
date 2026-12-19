<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# g_change_ap is 0 on the C3: sc_get_ssid_passwd, sc_cmp_bssid_crc

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. For review. Archives: the pinned C3
archives (`sdk/c3-radio-archives.sha256`). Offsets are from the named function.

## Claim

`g_change_ap` (one byte, `.bss.g_change_ap` in `libsmartconfig.a` `sc_esptouch_v2.o`, also addressed
there as `.LANCHOR3`) is 0 whenever a libsmartconfig body runs on the pinned C3. So the two bodies
that test it always take its zero arm, and the sites behind the non-zero arm are unreachable:

| Body | Never falls through | Not reached at all |
|---|---|---|
| `sc_get_ssid_passwd` (`sc_esptouch_v2.o`) | 0x474 | 0x484, 0x4a2, 0x4bc, 0xf3a, 0xf56 |
| `sc_cmp_bssid_crc` (`sc_ieee80211.o`) | 0x28 | 0x15c, 0x16c, 0x178, 0x194, 0x198, 0x1a4, 0x1b4, 0x1d0, 0x1ec, 0x1f2, 0x1fe, 0x20e, 0x222 |

Ten of the `sc_cmp_bssid_crc` sites (0x16c, 0x194, 0x198, 0x1a4, 0x1b4, 0x1d0, 0x1ec, 0x1f2, 0x1fe,
0x20e, 0x222, by direction) are already approved one-way or unreached on other grounds
(`PROOF-band-mode.md`, review 29). This proof adds a second, independent reason for them, and new
claims for 0x28, 0x15c and 0x178.

## 1. Every reference (anchor-aware)

`evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_change_ap --archives <the 17 pinned archives>`
resolves references by name and, in the defining member, through every local alias of the section
(`.LANCHOR3`, the section symbol). It reports:

- `sc_recv_completed` 0x3c8/0x3ce: `lui` + `sb s6,0(a5)` through `.LANCHOR3`, the only store
  relocation;
- `sc_get_ssid_passwd` 0x468/0x46c/0x470: `lui`, `lbu` and `mv s6,s6` through `.LANCHOR3`, which
  leaves the object's address in s6;
- `sc_cmp_bssid_crc` 0x12/0x16: `lui` + `lbu` by name.

No other archive member, ROM linker script, ESP-IDF source or header names it.

Stores through the address in `sc_get_ssid_passwd`'s s6: the only store through s6 anywhere in the
body is 0x4ca `sb zero,0(s6)`, which stores 0. s6 is otherwise read only as a load base or passed as
an argument (0xd72, the mode argument of `sc_decode_data`, which only tests it for zero; 0xf16, the
first argument of `sc_printf`, which reads its arguments). Neither callee stores through it.

So the writers are the zero initialiser of `.bss`, `sc_get_ssid_passwd` 0x4ca (0), and
`sc_recv_completed` 0x3ce.

## 2. sc_recv_completed 0x3ce never runs

0x3ac (`.L115`) is `li a4,3`; 0x3ae is `bne a5,a4,.L114`, comparing the band-mode word w with 3.
0x3b2..0x3d6 is straight-line code (a `memset` of the received SSID, then 0x3c8/0x3ce, then the call
of `sc_cmp_bssid_crc`) with no label between 0x3ae and 0x3d6, so 0x3ce runs only when 0x3ae falls
through, that is when w = 3.

`PROOF-band-mode.md` premise (B), approved in review 29, puts w in {0, 1} on every path on the C3.
Review 29 approved this block's sites 0x3da, 0x3f8, 0x404 and 0x40c as unreachable for this reason,
and review 30 approved "0x3ae never falls through". So 0x3ce never runs, and `g_change_ap` is only
ever written with 0.

## 3. The pinned branches

- `sc_get_ssid_passwd` 0x46c loads the byte, and 0x474 `beqz a5,.L448` is always taken.
- `sc_cmp_bssid_crc` 0x16 loads the byte, and 0x28 `beqz a5,.L11` is always taken.

The "not reached" sites come from each body's CFG with that branch given its one feasible
direction (`tools/pinned_cfg.py`; neither body has an indirect jump):

    python3 tools/pinned_cfg.py sc_esptouch_v2.o sc_get_ssid_passwd 474:taken
    python3 tools/pinned_cfg.py sc_ieee80211.o sc_cmp_bssid_crc 28:taken

## 4. Fixture consequence

Wave49 case memory fills `g_change_ap` like any other `.bss` byte, so some fixture cases of these two
bodies hold a non-zero byte. That has no in-domain writer. `targets._w49_stub_domain` labels every
such case beyond domain ("band-mode flag (g_change_ap) set only for band AUTO; out of domain on C3,
review 29") and adds a twin with the byte cleared (coordinator, 2026-12-19). The outcomes those
cases reached no longer count.

## 5. Assumptions

- The pinned default sdkconfig and the pinned archives, as in `PROOF-band-mode.md` §4. A dual-band
  target that accepts WIFI_BAND_MODE_AUTO is outside this claim.
- The Wi-Fi-task premise is not used.
- The writer set is the anchor-aware relocation scan of §1 (the standard set after the anchor audit).
  A write that reaches the byte only by running past the end of another object is not a writer of
  it here; that would be a defect of its own, outside this claim.

## 6. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set:

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch_v2.o sc_ieee80211.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_get_ssid_passwd sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_cmp_bssid_crc sc_ieee80211.o

The reference scan: `evidence/c3-snowball-07/anchor-audit/README.md`. The pinned-branch sites:
§3 (`RD_TOOLS` as in `tools/pinned_cfg.py`).
