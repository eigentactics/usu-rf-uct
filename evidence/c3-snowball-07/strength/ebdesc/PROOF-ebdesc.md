<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma D: a TX buffer's descriptor pointer (`eb+44`) is never NULL

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. It settles
`rcReachRetryLimit` 0xa taken: `bnez a0` with `a0 = desc` reaches the `wifi_log`/`wifi_assert`
block at 0xc only when desc is NULL. That arm is infeasible.

`rcReachRetryLimit` 0x44 (the schedule pointer `desc+28`) is **open** and not covered here.

## The site

- `lmacProcessShortRetryFail` 0xb8 and `lmacProcessLongRetryFail` 0x94 call `rcReachRetryLimit` with
  `a0 = lw 44(s1)`, where `s1` is the TX `esf_buf` being retried.
- These are its only callers (audit D). It has no ROM table slot and no ROM copy.

## Every `esf_buf` gets a non-NULL `+44` when it is created

- **`esf_buf_alloc_dynamic` (libpp):**
  - 0xbe allocates the buffer; 0xc2 `beqz a0` leaves on NULL.
  - 0xd6 computes `a5 = eb+60`, the embedded descriptor, and 0xde stores `sw a5,44(s0)`.
  - The ROM copy, bound only by `esp32c3.rom.eco7.ld`, does the same in every revision:
    `addi …,60` then `sw …,44(…)` (rev0 0x40040108/0x40040114, rev3 0x40040ba8/0x40040bca, rev101
    0x4004313e/0x40043142).
- **`esf_buf_setup` (libpp):** the static pools. The loop at `.L124` 0x1ac stores `sw s1,44(s2)`,
  where `s1` walks a static descriptor array (`.LANCHOR6`, `addi s3,s1,144` …). That is a non-NULL
  data address.
- **No other creator.**
  - `esf_buf_alloc`, `esf_buf_setup_static` and the type dispatch hand out only buffers from these
    two paths (`../PROOF-esf-types.md`).
  - `rom.ld` binds neither creator. `esp32c3.rom.eco7.ld` binds the ROM `esf_buf_alloc` and
    `esf_buf_alloc_dynamic`, checked above.

## Nothing stores NULL or another value into an `esf_buf`'s `+44` afterwards

`offset44-stores.tsv` lists every non-stack `sw rX,44(rY)` in the Wi-Fi archives (libpp,
libnet80211, libespnow, libmesh, libwapi, libsmartconfig, libcore, libcoexist) and in ROM rev0, rev3
and rev101: 196 sites. By base object:

| Group | Sites | Why it is not `esf_buf`+44 |
|---|---|---|
| Creators | `esf_buf_setup`, `esf_buf_alloc_dynamic` (flash and ROM) | non-NULL, above |
| Receive hardware descriptor | `ppRxFragmentProc` 0x31a, `wDev_ProcessRxSucData` 0xe0, and their ROM copies | bitfield read-modify-write (`and`/`or` on the loaded word) through `lw s5,16(s4)` (`eb+16` = the hardware descriptor; `esf_buf_alloc_dynamic` sets it to `eb+96`) and the rx list element. Not the buffer itself. |
| Function tables | `wdev_funcs_init`, `net80211_funcs_init`, `esp_mesh_quick_funcs_init`, `pm_beacon_offset_funcs_*init` | table slot 44 |
| Counters and state structures | `ieee80211_output_do` (`g_hmac_cnt`), `rc*` (`trc`), `pm_*` and `hal_*` (`g_pm`, MAC state), `wifi_nvs_cfg_item_init`, `ieee80211_parse_beacon`, `esp_wifi_internal_set_baw`, `ieee80211_add_mesh_duty_signaling`, the ESP-NOW `mt_*`, `esp_now_switch_channel_tx`, the smartconfig callbacks | other structure types |
| ROM, not Wi-Fi | BT `r_*`, UART, `tdefl`/`tinfl`, `rom_*` PHY, cache, SPI, `setjmp`, `jd_prepare`, ECC | other subsystems |

`esf_buf_recycle` and `esf_buf_free_static` do not store at +44. A buffer keeps its descriptor
across reuse.

## Conclusion

Every `esf_buf` passed to the retry-fail handlers has a non-NULL `+44`, so `rcReachRetryLimit` 0xa
always takes `bnez` and the 0xc block never runs.

## Scope and limits

- Retail code only; no memory corruption.
- The classification of the "other structure types" rows is by base-register provenance for the
  buffer-handling functions (creators, receive path). For the rest it rests on each function's
  object, which a reviewer should spot-check from the TSV.
- The sweep covers `sw` only, since a 32-bit pointer can't be written by `sb`/`sh` alone. It covers
  direct stores, not stores through `memset`/`memcpy` onto a live buffer; none is known.
