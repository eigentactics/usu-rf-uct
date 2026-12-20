<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-domain-arms: counted arms reached only by out-of-domain fixture cases

Author: claude/n80-s-ioctl2 (libnet80211 fan-out, strength-ioctl), 2026-12-20. For independent
review.

Archive: libnet80211.a, sha256 `ce1d11b7…91290`.

The per-arm domain check (DOMAIN-NOTES.md) found four counted arms that only out-of-domain fixture
cases reach. The oracle counts these sites as two-way. This file proves each arm infeasible in
domain, so the site can be listed as reviewed-infeasible instead.

| Body | Site | Arm | Reached only by |
|---|---|---|---|
| wifi_set_protocol_process | 0x14 `beqz s1,f6` | taken (s1 == 0) | case 0 (protocol code 0) |
| wifi_set_protocol_process | 0x22 `bltu a4(3),a5,44` | taken (code − 1 > 3) | case 1 (protocol code 5) |
| wifi_set_channel_process | 0x170 `bne s0,a0,c6` | taken (bands differ) | case 5 (band stub returns 2) |
| wifi_station_set_config_local_2.constprop.0 | 0x1ca `bltu a4(1),a5,1d4` | fall-through (authmode 11 or 12) | cases 2, 3 (authmode 11, 12) |

## 1. wifi_set_protocol_process 0x14 and 0x22: the protocol code at message +9 is 1..4

s1 is `09: lbu s1,9(a0)`, and a0 is the ioctl message. 0x14 tests s1 == 0. 0x22 tests
(u8)(s1 − 1) > 3, and it is reached only after 0x14 has fallen through.

**Where the message comes from.** The address of wifi_set_protocol_process is materialised only in
esp_wifi_set_protocol (+0xa4/+0xb0) and esp_wifi_set_protocols (+0x102/+0x10c); this is a relocation
census of every pinned C3 archive. Each wrapper writes +9 from a register s1 and then calls
ieee80211_ioctl. The signal-6 dispatcher census (PROOF-scan-msg-arg.md, review 51) shows that this
handler only ever receives such a message.

- **esp_wifi_set_protocol.**
  - If the stored band mode (`g_wifi_nvs+1480`, `4e`) is not 1, then s1 = 0 (`4c`).
  - Otherwise it uses the jump table `.rodata.esp_wifi_set_protocol` over protocol − 1 ∈ 0..14. That
    table's 15 relocations name only `.L678` (s1 = 1), `.L677` (2), `.L684` (3), `.L679` (4) and
    `.L683` (an error return that posts nothing). Values outside 1..15 also go to `.L683` (`62`).
- **esp_wifi_set_protocols.**
  - If bit 0 of the band mode is clear, then s1 = 0 (`120`, `.L711`).
  - Otherwise the 2.4 GHz bitmap is first checked: it must be non-zero (`52`), and bits 4, 5 (`7c`),
    7 and up (`82`) and 6 (`a4`) must be clear.
  - s1 is then 3, 2 or 1 when bit 2, 1 or 0 is set. Otherwise the bitmap can only be 8, and s1 =
    (bitmap == 8) << 2 = 4 (`b4`..`d4`).

**The band mode is always 1.** `g_wifi_nvs` points at `s_wifi_nvs` (PROOF-sta-list-max-conn.md).
The writers of +1480, anchor-aware, are:
- **Direct stores:** only wifi_set_band_mode_process (`56`, `84`: `sw a1,1480(a5)`, with a1 = message
  +8). That handler is reached only from esp_wifi_set_band_mode. The wrapper accepts only band 1:
  it rejects (band − 1) > 2 at `26`, and any band with bit 1 set at `4e`/`52`. The handler also
  calls `wifi_nvs_set(62, …)` with that same value.
- **Address taken:** only wifi_nvs_cfg_init (`890: addi a7,s0,1480`, s0 = `.LANCHOR6` =
  `s_wifi_nvs`). It registers item 62: u8, min 1, max 1, default 1 (`894`..`89e`).
- **Loading:** wifi_nvs_load stores the loaded value through the item pointer, or the default when
  the value is out of range or NVS is disabled (+0x10c, +0x114, +0x23e). So it stores 1.
  wifi_nvs_set index 62 is called only from wifi_set_band_mode_process.
- **Bulk writes:** no bulk destination range covers +1480 (the census in PROOF-sta-list-max-conn.md).

So neither wrapper takes its s1 = 0 path, and s1 ∈ {1, 2, 3, 4}.

**The message does not change.** Between the wrapper's store and the handler's load at +9, only
ieee80211_ioctl (+1, +12, +16) and ieee80211_ioctl_process (+12) write the message. The handler
loads +9 at its entry, before any call. The only exclusion is the one named in PROOF-msg-reread.md:
the API message's lifetime after an aborted wait, which is UB and out of domain.

Therefore 0x14's taken arm (s1 == 0) and 0x22's taken arm (s1 ∉ 1..4) are infeasible in domain.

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
otherwise unchanged, under the same named exclusion as in §1.

Inside this body, before 0x1c2, callees receive the configuration only as a source: ROM strnlen at
`28`, and memcpy sources at `4e` and `64`. Their destinations are NVS fields.

So the threshold authmode at 0x1c2 is neither 11 nor 12, and the fall-through arm (0x1ce) is
infeasible in domain.

## Reviewer checks

1. The relocation census of the two protocol wrappers, and the jump-table relocations of
   `.rodata.esp_wifi_set_protocol`.
2. The +1480 writer census.
3. That no ROM code or other archive defines or calls the two band helpers.
4. The dominance of wifi_set_config_process 0x136/0x140 over both call sites.
