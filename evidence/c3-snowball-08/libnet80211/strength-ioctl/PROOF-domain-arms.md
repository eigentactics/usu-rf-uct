<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-domain-arms: counted arms reached only by out-of-domain fixture cases

Author: claude/n80-s-ioctl2 (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed by
infeasible review 57:
- §1 0x14 was REJECTED. The arm is reachable in domain, and case 0 is now an in-domain case
  (DOMAIN-NOTES.md).
- §1 0x22 and §3 were APPROVED WITH CHANGES; the changes are applied here.
- §2 was APPROVED.

Archive: libnet80211.a, sha256 `ce1d11b7…91290`.

The per-arm domain check (DOMAIN-NOTES.md) found three counted arms that only out-of-domain fixture
cases reach. A fourth, 0x14 taken, was first listed here; review 57 showed it is in domain. The oracle counts these sites as two-way. This file proves each arm infeasible in
domain, so the site can be listed as reviewed-infeasible instead.

| Body | Site | Arm | Reached only by |
|---|---|---|---|
| wifi_set_protocol_process | 0x22 `bltu a4(3),a5,44` | taken (code − 1 > 3) | case 1 (protocol code 5) |
| wifi_set_channel_process | 0x170 `bne s0,a0,c6` | taken (bands differ) | case 5 (band stub returns 2) |
| wifi_station_set_config_local_2.constprop.0 | 0x1ca `bltu a4(1),a5,1d4` | fall-through (authmode 11 or 12) | cases 2, 3 (authmode 11, 12) |

## 1. wifi_set_protocol_process 0x22: the protocol code at message +9 is in 0..4

s1 is `09: lbu s1,9(a0)`, and a0 is the ioctl message. 0x22 tests (u8)(s1 − 1) > 3. It is reached
only after 0x14 has fallen through (s1 ≠ 0). So its taken arm needs s1 ≥ 5.

**Where the message comes from.** The address of wifi_set_protocol_process is materialised only in
esp_wifi_set_protocol (+0xa4/+0xb0) and esp_wifi_set_protocols (+0x102/+0x10c), per a relocation
census of every pinned C3 archive. Each wrapper writes +9 from a register s1 and then calls
ieee80211_ioctl. The signal-6 dispatcher census (PROOF-ioctl-null-msg.md) shows that the handler
receives only such a message.

Whatever the stored band-mode word (`g_wifi_nvs+1480`), s1 ∈ {0, 1, 2, 3, 4}:
- **esp_wifi_set_protocol.**
  - If the band mode is not 1, then s1 = 0 (`4c`).
  - Otherwise the wrapper indexes the jump table `.rodata.esp_wifi_set_protocol` by
    protocol − 1 ∈ 0..14. That table's 15 relocations name only `.L678` (s1 = 1), `.L677` (2),
    `.L684` (3), `.L679` (4) and `.L683`, an error return that posts nothing. Values outside 1..15
    also go to `.L683` (`62`).
- **esp_wifi_set_protocols.**
  - If bit 0 of the band mode is clear, then s1 = 0 (`120`, `.L711`).
  - Otherwise the 2.4 GHz bitmap must be non-zero (`52`), and bits 4, 5 (`7c`), 7 and up (`82`)
    and 6 (`a4`) must be clear.
  - s1 is then 3, 2 or 1 when bit 2, 1 or 0 is set. Otherwise the bitmap is 8, and s1 =
    (bitmap == 8) << 2 = 4 (`b4`..`d4`).

The s1 = 0 paths are reachable in domain. wifi_nvs_cfg_init's memset of s_wifi_nvs
(`+0x6a..+0x7c`, 1484 bytes) clears +1480 on every esp_wifi_init, and the value stays 0 until
wifi_nvs_load stores item 62 (review 57). That is why 0x14's taken arm is counted from an in-domain
case. It does not affect 0x22, which needs s1 ≥ 5, and no band-mode value produces that.

**The message does not change.** Between the wrapper's store and the handler's load at +9, only
ieee80211_ioctl writes the message, at +1 and +16 and before it posts. The handler loads +9 at its
entry, before any call. Executions in which the request block is freed before ppTask's last access
are excluded by the **2026-12-20 ruling: API message lifetime UB window** (COORDINATOR-NOTES).

Therefore 0x22's taken arm (s1 ≥ 5) is infeasible in domain.

## 2. wifi_set_channel_process 0x170: both band helpers return the constant 1

```
15c: call chm_get_current_band   -> 164: mv s0,a0
168: call chm_get_band_from_chan -> a0
170: bne  s0,a0,c6
```

`chm_get_current_band` and `chm_get_band_from_chan` (libnet80211.a) are each `li a0,1; ret`. They
are not named in any `components/esp_rom/esp32c3/ld/*.ld` script. No rev0, rev3 or rev101 ROM
instruction references them. No other pinned archive defines either symbol. So s0 = a0 = 1 at
0x170, and the taken arm (to 0xc6) is infeasible. Fixture case 5 stubs `chm_get_band_from_chan` to
return 2, which the real callee cannot do. Under the callee-return ruling, that case is out of
domain.

## 3. wifi_station_set_config_local_2.constprop.0 0x1ca: the caller rejects authmode 11 and 12

```
1c2: lw   a5,120(s2)    # s2 = this body's a0 (0a: mv s2,a0); +120 = sta threshold authmode
1c6: li   a4,1
1c8: addi a5,a5,-11
1ca: bltu a4,a5,1d4     # fall-through only for authmode 11 or 12
```

`reachdef.py`: s2 at 0x1c2 is defined only by `0a`. The body's own store to +120
(`1d0: sw a5,120(s2)`) is inside the never-taken arm, and it cannot reach 0x1c2 or 0x1ca
(`--forward 1d0 1c2 1ca` prints False for both).

**The caller.** The body's only callers are wifi_set_config_process +0x4f0 and +0x54e
(PROOF-strnlen-bound.md), both with a0 = s6 = message + 20. So +120 is message +140, i.e.
`140(s0)` in wifi_set_config_process. That function checks it first:
- `130: lw a4,140(s0)`, then `136: bltu a5(16),a4,144`: an authmode above 16 goes to the error exit.
- `13a`..`140`: an authmode of 11 or 12 also falls to `.L1039` (0x144), the error exit (`100`..`112`
  logs and returns 258).
- With 0x136 cut, or with 0x140 cut, neither call site is reachable from entry
  (`--forward 0 4f0 54e --exit 136` and `--exit 140` print False for both). Neither call site is
  reachable from 0x144 (`--forward 144 4f0 54e`).

The only later store to `140(s0)` is `180: sw a5,140(s0)`, with a5 = 3. Between 0x140 and the
calls, the configuration reaches callees only as a read-only argument (strlen, strnlen, memcmp
sources) or as loaded values (`map_wifi_config_sae_pwe_to_supp(lbu 156(s0))`). The message is
otherwise unchanged. Executions in which the request block is freed before ppTask's last access
are excluded by the **2026-12-20 ruling: API message lifetime UB window** (COORDINATOR-NOTES).

Inside this body, before 0x1c2, callees receive the configuration only as a source: ROM strnlen at
`28`, and memcpy sources at `4e` and `64`. Their destinations are NVS fields.

So the threshold authmode at 0x1c2 is neither 11 nor 12, and the fall-through arm (0x1ce) is
infeasible in domain.

## Reviewer checks

1. The relocation census of the two protocol wrappers, and the jump-table relocations of
   `.rodata.esp_wifi_set_protocol`.
2. (Withdrawn: the +1480 writer census. §1 no longer depends on the band-mode value.)
3. That no ROM code or other archive defines or calls the two band helpers.
4. The dominance of wifi_set_config_process 0x136/0x140 over both call sites.
