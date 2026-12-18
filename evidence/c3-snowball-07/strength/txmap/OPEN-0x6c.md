<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `ppTxPkt` 0x6c → 0x88 (TID ≥ 8): open

Status: **open. The provenance of pending-list frames is unresolved.** No proof is claimed. C3 snowball 07,
2026-12-18.

The arm needs a frame whose tx-descriptor TID nibble (`eb+44` → +4, low 4 bits) is 8 or more. With
TID ≥ 8, 0x8c then requires AC = 4, or the code enters the assert loop at 0xb6.

What is settled:
- **Allocation.** `esf_buf_alloc` 0xd0–0xd4 sets the nibble to 15.
- **`ieee80211_set_tx_desc`** (ROM-bound in `rom.ld`) stores `tid & 15`, with AC 0 for TID ≥ 8.
  - Every management, action, null, probe and beacon caller passes `li a2,7`.
  - The data path `ieee80211_encap_esfbuf` passes `zext(tid)`, from `ieee80211_output_process`: the
    nibble if it is not 15, otherwise `ieee80211_classify`.
- **`ieee80211_classify`** returns only 0–7: `tos >> 5`, `(w >> 25) & 7`, 5, 0, 7, or its WMM table
  bytes {1, 5, 2, 0, 3, 1, 3, 1}. `ieee80211_amsdu_send_check` uses it the same way.
- **The raw and action senders** store 7.
- **The power-save queue** is filled after encap: `ieee80211_pwrsave` at 0x250, after
  `ieee80211_encap_esfbuf` at 0x234 in `ieee80211_output_process`.

What is open:
- **The `g_ic`+420/+424 pending list.** The retail-bound ROM `ieee80211_output_pending_eb` drains it
  into `ppTxPkt` through `pp_wdev_funcs`+172. Flash code also appends to it, and the provenance of
  those frames is not established here.
