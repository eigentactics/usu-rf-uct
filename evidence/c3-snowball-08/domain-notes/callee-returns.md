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

## Second pass (coordinator rulings of 2026-12-18 on Wi-Fi API errors and peer-driven bool callees)

| body +site | callee | call | value | rule |
|---|---|---|---|---|
| mesh_is_new_root_found +0x110 | ieee80211_is_mesh_roots_fixed | 1st | 0 | BOOL: the roots IE's fixed-root flag in a received beacon (peer data; the callee returns only 0 or 1) |

Not reached from a generic base case:
- esp_mesh_set_config +0x4be (esp_wifi_set_mode = ESP_ERR_WIFI_NOT_INIT);
- mesh_set_parent +0x56c (esp_wifi_set_config = ESP_ERR_WIFI_NOT_INIT);
- mesh_remove_myself_from_forwarding +0x126 (esp_mesh_match_self);
- mesh_root_process_roots_ie +0xbc (mesh_is_new_found_conflict_root).

esp_wifi_scan_get_cur_ap_info is not a documented public API, so no plan is used for it.

## memcmp data cases (coordinator ruling: memcmp over in-domain data)

memcmp runs on case memory in the fixture. `tools/mesh_memcmp_search.py`:
1. hooks memcmp's entry and records the operands of the call the site tests (matched by its return
   address);
2. sets the operand that lies in the case arena equal to the other operand, or one byte different;
3. applies the same causality check.

Where the changed operand's bytes come from in domain (coordinator, 2026-12-18):

- **esp_mesh_get_conflict_root_state +0x5c** (memcmp +0x54, made equal; arena 0x2e11). The operand is
  a stored conflict-roots table entry (`s_mesh_conflict_roots` table + 17). Two stack writes produce it:
  - esp_mesh_add_conflict_root +0xf6 memcpy copies its caller's address there (a1+4);
  - esp_mesh_add_conflict_root is called from mesh_is_new_found_conflict_root with addresses from
    received roots / conflict IEs.
  The other operand (a0+4) is likewise an address from a received IE
  (mesh_root_process_roots_ie, esp_mesh_parse_conflict_assoc_ie). Both are peer data, so equal (the
  same root seen again) and unequal both occur.
- **mesh_check_rc_expire +0x108** (memcmp +0xfc, made unequal; arena 0x2800, the a1 buffer). In real
  calls a1 is mesh_process_root_candidate's stack copy of g_mesh_ie+38, the root-candidate address of
  the node's own mesh IE (+0x8e/+0x94 memcpy). It is compared with g_mesh_ie+2.
  mesh_set_root_candidate_ie writes the candidate field from the vote result, the address of another
  node (peer data), so it can differ from +2.
- **mesh_root_process_roots_ie +0xfe** (memcmp +0xf4, made equal; arena 0x2804 = a1+4). a1 is the roots
  IE that mesh_process_roots_ie passes from a received beacon (its param a2, from
  esp_mesh_parse_beacon). Peer-controlled, so any bytes count.
- **mesh_set_router +0x196** (memcmp +0x18e, made equal; arena 0x1a04 = g_mesh_ext_cfg+12 in wave50's
  layout). The operand is the stored router config. mesh_set_router +0x1a2 / +0x1c6 memcpy writes the
  application's router config there; it comes in through the public esp_mesh_set_router /
  esp_mesh_set_config. So "equal" is the app setting the same router again, which the API accepts.

13 of 17 memcmp arms are not reached this way: neither operand is case memory, or no generic base
reaches the call.

No body in this pass becomes strong:
- mesh_set_router reaches 13/16 with no open one-way site, but its +0xa (`bnez a0`) NULL arm is not
  in domain: esp_mesh_set_router NULL-checks first, and mesh_nwk_io_process passes a queued message's
  argument. It stays `partial` (set by hand after ledger_sync) until that arm has a reviewed proof.
- The other four gain one arm each.
