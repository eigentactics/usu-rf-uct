<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh chain harness P4a: the disconnect-reason model, for independent review

P4 adds STA connect and disconnect to the chain harness (coordinator design approval 2026-12-19).
P4a is its first part: `DISCONNECT_REASON_MODEL` in `oracle/rv32/mesh_chain.py`. It gives the
`WIFI_EVENT_STA_DISCONNECTED` reason byte that libmesh's `mesh_wifi_event_cb` reads (+39) when a peer
chooses a 16-bit code. The connect and disconnect steps that use it come in later P4 batches.

## 1. Where a peer's code enters
- **Deauthentication.** `sta_recv_mgmt` +0x7a0 handles subtype 0xC0 when the station state (`+152`) is
  5 or 2..3. It reads the frame body's u16 reason (+0x81a) and calls
  `ieee80211_sta_new_state(conn, 0, reason << 8 | 0xC0)` (+0x836).
- **Disassociation.** `sta_recv_mgmt` +0x894 handles subtype 0xA0 under the same state gate (+0x8a6). It
  reads the u16 reason (+0x93a) and reaches the same call with `reason << 8 | 0xA0` (+0x956, +0x83e).
- **Failed association response.** `sta_recv_mgmt` passes the frame to `sta_recv_assoc` only in state 3.
  That function reads the status (frame+26, +0x5a). For every non-zero status it calls
  `ieee80211_sta_new_state(conn, 0, status << 8 | 0x10)` (+0x202). Status 18 is logged first. Status 30
  reaches the call only when its comeback handling does not apply.
- **Posting.** `ieee80211_sta_new_state` takes the code as `arg >> 8` (+0x1e) and its low byte
  (`zext.b`, +0x3c). It posts the event from +0xa04 (`wifi_event_sta_disconnected_t`, 41 bytes; reason
  at +39).

## 2. How the table is made
`oracle/rv32/reason_sweep.py` links `ieee80211_sta.o` with a stub for every outside function, and runs
`ieee80211_sta_new_state` alone in Unicorn. It uses `--no-relax`, so offsets match the archive.
- **Callees.** Every callee is a stub that records its arguments and returns 0: named functions, OSI
  slots, structure-member pointers, and NULL. Page 0 is mapped execute-only, so a call through NULL is
  recorded while a data read through NULL faults. No other net80211 code runs on a swept code
  (coordinator condition).
- **Isolation.** Before every run, memory (`.bss` included) is restored and every register is zeroed.
- **Sweep.** Every code 0..65535 for each case:
  - deauth in states {2, 3, 5};
  - disassoc in states {2, 3, 5};
  - assoc_resp in state 3.
- **Stops.** The sweep stops on any fault, on more than one event, or if two codes with the same low
  byte disagree. None occurred.

Result (`oracle/rv32/mesh_disconnect_reasons.json`, indexed by low byte; null means no event):

| Old state | Frame | Reason |
|---|---|---|
| 5 | deauth, disassoc | the low byte (0..255) |
| 2 | deauth, disassoc | 0 → 3, 2 → 2, 5 → 5, else 202 |
| 3 | deauth, disassoc | 0, 39 → no event; 4 → 4, 5 → 5, else 203 |
| 3 | assoc_resp | 0, 39 → no event; 17 → 5, 53 → 49, 208 → 208, else 203 |

"No event" is retail behaviour. The model returns `None` and posts nothing; this is not an unmodelled
ending (coordinator 2026-12-19). For assoc_resp, low byte 0 means a non-zero status such as 0x100,
because status 0 is the success path.

## 3. Assumptions and robustness
- **Assumption.** Apart from the old state and a BSS node, the rig's members are zero:
  - g_ic's +16 structure;
  - the Wi-Fi and miscellaneous NVS configuration blocks;
  - the callback table at g_ic+436;
  - pointer members not listed, which are NULL.
- **Robustness.** `reason_sweep.py knobs` varies the members new_state branches on, against every low
  byte in every case:
  - g_ic+16's +320 byte, over 0..255;
  - the BSS node's +164 (RSSI), over 0..255;
  - the miscellaneous NVS block's +8 word, over 0, 1 and 0xFFFFFFFF.

  No value changes a reason byte. The knobs do take effect: +320 and the NVS word change the callee
  path, and +164 moves the event's RSSI byte. So the claim is limited to the swept states: there, the
  reason byte does not depend on the fills.

## 4. Tests
- **Tier 1:** `tools/test_mesh_chain_models.py` `disconnect_reason`. It checks each row above, high-byte
  independence, and the rejected cases (a frame in a state net80211 does not pass, status 0, codes
  above 0xFFFF). Its negative control replaces `code & 0xFF` with `code % 0xFF`.
- **Tier 2:** `tools/test_mesh_chain.py` `ReasonSweep`. It re-runs `table` on the pinned libnet80211 and
  compares the result with the stored table, and requires `knobs` to report nothing.

## 5. Not covered here
- Disconnect events from other sources: local `esp_wifi_disconnect`, beacon timeout, handshake failure,
  and timeouts. These come with the steps in a later P4 batch.
- The event's other fields: SSID, BSSID, and RSSI from the BSS node.
