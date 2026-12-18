<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh callee-return arms (c3-snowball-08; coordinator rulings of 2026-12-18)

Each of these one-way arms tests a callee's return value. The oracle reaches each with a case
from `oracle/rv32/mesh_ret_cases/<body>.json`. A case is one of the twelve generic base cases plus a
`ret_by_cb` script: per-call results of one callee (wave50/wave51 callbacks). Each scripted result is
a value the real callee returns in the domain, under the rule named. `tools/mesh_ret_search.py` found
them, with a causality check: the same base case without the script does not reach the arm.

| body +site | callee (fixture name) | call | value | rule |
|---|---|---|---|---|
| esp_mesh_create_context +0x5c | mesh_malloc | 2nd (data buffer) | NULL | allocation failure (heap exhaustion) |
| esp_mesh_tx_task_init +0xce | esp_mesh_create_mbox | 2nd | -1 | allocation failure (its queue/semaphore create) |
| esp_mesh_tx_task_init +0x154 | esp_mesh_create_mbox | 3rd (first loop mbox) | -1 | allocation failure |
| esp_mesh_tx_tid_flush +0xbe | osi_slot_120 (_queue_msg_waiting) | 2nd | 1 | queue state: any count the queue can hold |
| esp_mesh_tx_tid_flush +0x12a | osi_slot_120 (_queue_msg_waiting) | 3rd | 1 | queue state |
| esp_mesh_ie_monitor +0xbc | osi_slot_264 (_esp_timer_get_time) | 1st | high word 1 | uptime past 2^32 us (about 71.6 minutes) |
| mesh_wifi_event_init +0x94 | esp_event_handler_register | 2nd | ESP_ERR_NO_MEM | allocation failure |

The osi slot names come from `targets/esp32c3/baseline/main/rate_helpers/net80211/osi_funcs.h` (+0x78
`_queue_msg_waiting`, +0x108 `_esp_timer_get_time`).

Negative controls (tools/mesh_ret_search.py):
- Control 1: a reviewed-infeasible log guard (esp_mesh_ap_list_clear +0x2e, NULL `_log_write`). It is
  refused: no in-domain plan exists for osi_slot_332.
- Control 2: a reviewed-infeasible argument NULL test (mesh_select_set_ignore +0x2e; review 16). It is
  not credited through allocation failure. Its first run came back "reached": a generic base case
  already passes NULL there (out of domain, covered by review 16). That exposed the missing causality
  check, which was fixed before the search above.

Not reached from a generic base case, so no shipped case:
- esp_mesh_start +0x188 / +0x1a0, esp_mesh_tx_task_init +0x1ea / +0x204, esp_mesh_init +0xea. These are
  reached only from searched-pool start cases, which are not shipped.
- esp_mesh_ap_enqueue +0xd8 and tx_task_main +0xb6: not reached at all.

## esp_mesh_create_context: partial -> strong

- +0xa (`bnez a0`, a0 = the data size): esp_mesh_send, esp_mesh_send_mgmt, mesh_send_stop_vote and
  esp_mesh_send_xon pass a size + 14 (never 0). esp_mesh_process_bcast and
  mesh_process_mcast_cover_node pass a received header's 16-bit length field (`lhu 4(a0)`), and
  esp_mesh_wifi_recv_cb passes the received length. A peer can send 0, so both arms are in domain
  (received-frame ruling).
- +0x38 and +0x5c: mesh_malloc returns for the context and its data buffer. NULL is allocation failure
  (in domain); non-NULL is the ordinary case.
