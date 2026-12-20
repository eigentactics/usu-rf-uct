<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh chain harness P4a: the disconnect-reason model, for independent review (corrected after review 44)

P4 adds STA connect and disconnect to the chain harness (coordinator design approval 2026-12-19).
P4a is its first part: `DISCONNECT_REASON_MODEL` in `oracle/rv32/mesh_chain.py`. It gives the
`WIFI_EVENT_STA_DISCONNECTED` reason byte that libmesh's `mesh_wifi_event_cb` reads (+39) when a peer
chooses a 16-bit code. The connect and disconnect steps that use it come in later P4 batches.

## 1. Where a peer's code enters
- **Deauthentication.** `sta_recv_mgmt` +0x7a0 handles subtype 0xC0 when the station state (`+152`) is
  5 or 2..3. It reads the frame body's u16 reason (+0x81a) and calls
  `ieee80211_sta_new_state(g_ic, 0, reason << 8 | 0xC0)` (+0x836).
- **Disassociation.** `sta_recv_mgmt` +0x894 handles subtype 0xA0 under the same state gate (+0x8a6). It
  reads the u16 reason (+0x93a) and reaches the same call with `reason << 8 | 0xA0` (+0x956, +0x83e).
- **Failed association response.** `sta_recv_mgmt` passes the frame to `sta_recv_assoc` only in state 3.
  That function reads the status (frame+26, +0x5a). For every non-zero status it calls
  `ieee80211_sta_new_state(g_ic, 0, status << 8 | 0x10)` (+0x202). Status 18 is logged first. Status 30
  reaches the call only when its comeback handling does not apply.
- **Posting.** `ieee80211_sta_new_state` takes the code as `arg >> 8` (+0x1e) and its low byte
  (`zext.b`, +0x3c). It posts the event from +0xa04 (`wifi_event_sta_disconnected_t`, 41 bytes; reason
  at +39).

## 2. How the table is made (corrected after review 44)

> Review 44 rejected the first table:
> - it was swept with mesh off, and every libmesh chain has mesh on;
> - its "no event" rows were a stub artefact;
> - its knobs missed members that matter.
>
> Its claims that "no event is retail behaviour" and that "the knobs vary the members new_state branches on"
> are withdrawn. The table below replaces it.

`oracle/rv32/reason_sweep.py` links `ieee80211_sta.o` with a stub for every outside function, and runs
`ieee80211_sta_new_state` alone in Unicorn. It uses `--no-relax`, so offsets match the archive, and
`--discard-none`, so the `.LANCHOR` slots can be found.

- **Arguments and state:**
  - a0 = g_ic, which is what both retail callers pass;
  - mesh is on (g_ic+116 = 1);
  - g_ic+16 is the station (+152 the old state, +228 a BSS node).
- **Callees:** every callee is a stub that records its arguments and returns 0. Page 0 is
  execute-only, so a call through NULL is recorded while a data read through NULL faults.
  - The exception is `ieee80211_send_mgmt`, whose result is an axis.
  - `memcpy` is a stub too, so the deferred event's copy is read from its source at the call.
- **Isolation:** before every run, memory (`.bss` included) is restored and every register is zeroed.
- **Context axes,** each swept both ways (`CONTEXTS`, 16 contexts):
  - `root`: g_mesh_is_root;
  - `next_ap`: g_cnxMgr+0xfde, the count of further AP candidates, with one candidate node at +0xfc8;
  - `send`: `ieee80211_send_mgmt`'s result;
  - `pending`: a deferred event already waiting (.LANCHOR1 = 1).
- **Sweep:** every code 0..65535, for every context, in each case:
  - deauth and disassoc in states {2, 3, 5};
  - assoc_resp in state 3.

  It stops on any fault, or if two codes with the same low byte disagree. Neither happened.

**An outcome** is three things:
- the events posted now, in order ("stale" is the pending event, posted first at the INIT entry,
  +0x16e..0x192);
- a deferred event, when `ieee80211_send_mgmt` returns 0 (the deauthentication was queued; it returns 1 on
  failure, +0x9c, and the event is then posted at once). new_state copies it to .LANCHOR2 and sets .LANCHOR1 (+0x4c0).
  It is posted later by the TX-done callback, `wifi_station_stop`, or the next new_state(INIT);
- whether new_state went to the next AP candidate (+0x45e..0x462, `cnx_connect_next_ap`, no event).

**Result** (`oracle/rv32/mesh_disconnect_reasons.json`, 14 distinct rows by the code's low byte):

| Context | Old state, frame | Outcome |
|---|---|---|
| root and next_ap | any | no event; next AP |
| otherwise | 5, deauth/disassoc | the low byte |
| otherwise | 2, deauth/disassoc | 0→3, 2→2, 5→5, 17→5, 100..111 kept, else 202 |
| otherwise | 3, deauth/disassoc | 4→4, 5→5, 100..111 kept, else 202; 0→3 and 39→39, deferred when the send is queued (returns 0) |
| otherwise | 3, assoc_resp | 17→5, 53→49, 208→208, else 203; 0 and 39 → 203, deferred when the send is queued (returns 0) |

In every row, a pending event is posted first. `root` alone and `next_ap` alone change nothing. This
matches review 44's hand derivation; `tools/test_mesh_chain_models.py` `expected_disconnect` encodes it
independently and compares every row in every context.

## 3. Assumptions and robustness

- **Assumption.** Beyond the axes, the old state and a BSS node, the rig's members are zero:
  - the NVS configuration blocks;
  - the g_ic+436 callback table;
  - other pointer members, which are NULL.
- **Robustness.** `reason_sweep.py knobs` varies these, in every context, against every low byte of
  every case:
  - the station's +320 byte and the BSS node's +164 byte, over 0..7, 0x80 and 0xFF;
  - the miscellaneous NVS block's +8 word, over 1 and 0xFFFFFFFF;
  - every other callee's result (1 instead of 0).

  No value changes an outcome. The claim is limited to these members and values.

## 4. Tests

- **Tier 1:** `tools/test_mesh_chain_models.py` `disconnect_outcome`. It compares every row in all 16
  contexts with the hand derivation, checks high bytes including above 0x7FFF, and rejects the cases
  net80211 never passes. Its negative control replaces `code & 0xFF` with `code % 0xFF`.
- **Mutation suite:**
  - review 44's N18–N20 are tracked mutants;
  - its retail-correct N21 and N22 are tracked controls, which the suite requires to survive.
- **Tier 2:** `tools/test_mesh_chain.py` `ReasonSweep`. It re-sweeps every low byte and one high byte
  (512 codes) in every context and compares the result with the stored rows, and it requires `knobs`
  to report nothing.

## 5. Not covered here
- Disconnect events from other sources: local `esp_wifi_disconnect`, beacon timeout, handshake failure,
  and timeouts. These come with the steps in a later P4 batch.
- How the P4 steps use an outcome:
  - a deferred event is posted only by a later step;
  - the next-AP path ends the chain as unmodelled.
- The event's other fields: SSID, BSSID, and RSSI from the BSS node.
