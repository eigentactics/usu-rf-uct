<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-set-gtk: ieee80211_set_gtk +0x6

Author: claude/n80-s-ioctl3 (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed:
infeasible review 58, CONFIRMED (no edits).

Archive: libnet80211.a, sha256 `ce1d11b7…91290` (ieee80211_supplicant.o). The argument uses the
non-NULL rules: review 07 rule (b), the address of a defined object, and review 16, a guarded value
plus a constant.

## The site

```
06: bnez a0,30      # a0 == NULL: log (wifi_log), then `j .`; the taken arm continues
```

Its never-taken arm, the fall-through to 0x08, needs a0 == NULL.

## Callers in the pinned archives

The relocation census of every pinned C3 archive finds one caller:
esp_wifi_set_ap_key_internal +0x2e, in the same member, with `2a: mv a1,s0; 2c: mv a0,s2`.
`reachdef.py`: s2 is `16: mv s2,a1`, the function's own second argument (addr). That call is
reached only when `lbu a5,0(a1); andi a5,a5,1` is non-zero (`10`..`20`), i.e. addr is a group
address. No mask-ROM linker script names either function, and no other archive references them.

## Callers of esp_wifi_set_ap_key_internal

It is declared only in `esp_supplicant/src/esp_wifi_driver.h`, a private header. Its only caller in
ESP-IDF v6.1.1 is `wpa_auth_set_key` (`components/wpa_supplicant/src/ap/wpa_auth.c:195`, a
`static inline` function). Every algorithm except IGTK reaches line 225:
`esp_wifi_set_ap_key_internal(alg, addr, idx, key, key_len)`. The IGTK branch calls
`esp_wifi_set_igtk_internal` instead. wpa_auth_set_key has four call sites:

| Line | addr argument |
|---|---|
| 1480 (wpa_remove_ptk) | `sm->addr` |
| 2291 (SM_STATE(WPA_PTK, PTKINITDONE)) | `sm->addr` |
| 2781 (wpa_group_config_group_keys) | `broadcast_ether_addr`, i.e. the string literal `"\xff\xff\xff\xff\xff\xff"` (`src/utils/common.h:445`) |
| 2789 | `broadcast_ether_addr`, IGTK, so it does not reach this function |

- **The literal** is the address of a defined object (rule (b)), so it is non-NULL.
- **`sm->addr`.** In `struct wpa_state_machine` (`src/ap/wpa_auth_i.h:24`), `addr` follows two
  pointers, so on ILP32 `sm->addr == (u8 *)sm + 8`. Every path to the two `sm->addr` calls passes a
  NULL test of the same `sm`:
  - wpa_remove_ptk has two callers, both in wpa_auth.c (a source-tree grep finds no others):
    - wpa_auth_sm_event, `1561`. It is reached after `if (sm == NULL) return -1;` at `1491`.
    - SM_STATE(WPA_PTK, INITIALIZE), `1588`.
  - The WPA_PTK state functions, INITIALIZE and PTKINITDONE among them, are entered only through
    `SM_ENTER(WPA_PTK, …)` inside `SM_STEP(WPA_PTK)` (lines 2340..2470). Outside that range,
    wpa_auth.c has only `SM_ENTER(WPA_PTK_GROUP, …)`. `SM_STEP(WPA_PTK)` runs only from
    `SM_STEP_RUN(WPA_PTK)` in wpa_sm_step (`2856`). wpa_sm_step starts with
    `if (sm == NULL) return 0;` (`2837`) and passes its own `sm` to the step functions unchanged.

  So sm has been tested non-zero, and the program dereferences it in domain (`sm->in_step_loop`,
  `sm->PTK_valid`). sm + 8 is a pointer plus a constant 0 ≤ 8 < 2048, which is non-NULL by the
  review-16 rule: every C3 memory region lies far below 0xFFFFF800.

## Conclusion

Every in-domain call of ieee80211_set_gtk passes either the address of the broadcast-address literal
or `sm + 8` for an `sm` already tested non-NULL. So `bnez a0` at +0x6 always branches, and the
fall-through arm (log, then `j .`) is infeasible.

The argument depends only on the pointer, not on any frame contents. A station address with the
group bit set (a received-frame field) changes only which of esp_wifi_set_ap_key_internal's arms
runs, not whether a0 is non-NULL.

Reviewer checks:
1. The relocation census for `ieee80211_set_gtk` and `esp_wifi_set_ap_key_internal`.
2. The wpa_auth.c call-site list: the grep for `wpa_auth_set_key(`, `wpa_remove_ptk(` and
   `SM_ENTER(WPA_PTK` over `components/`.
3. `offsetof(struct wpa_state_machine, addr) == 8`.
