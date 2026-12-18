<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain notes, group 2 (the next 20 all-A/B bodies), coordinator rule of 2026-12-18

Common arms:
- LOG: `bgeu 2, g_log_level`. esp_wifi_internal_set_log_level (libnet80211 +0xa) sets g_log_level
  from esp_wifi_init's CONFIG_LOG_MAXIMUM_LEVEL, so both arms are in domain.
- STARTED: g_is_mesh_started, set through esp_mesh_start (+0xbc) and cleared by esp_mesh_stop
  (+0x11e). Both arms are in domain.
- PTR: a NULL test of a public API's out-pointer argument. Applications may pass NULL, so both arms
  are in domain.
- Every class A site counted both ways is in review 06's batch.

## Notes written (public API: esp_mesh.h / esp_mesh_internal.h)

- esp_mesh_get_config: 0x8 PTR; 0x14 LOG.
- esp_mesh_get_id: 0x8 PTR; 0x14 LOG.
- esp_mesh_get_router: 0x8 PTR; 0x14 LOG.
- esp_mesh_get_switch_parent_paras: 0x8 PTR; 0x14 LOG.
- esp_mesh_get_tx_pending: 0x10 STARTED; 0x1c LOG.
- esp_mesh_get_group_list:
  - 0x8 PTR; 0x14 LOG;
  - 0x68 `beqz a1`: the num argument is 0 or not (application argument), so both arms are in domain;
  - 0x78 `bge a1, count`: count is the group-list count at .LANCHOR45, which esp_mesh_set_group_id
    (public) writes. Both arms are in domain. The writer is still to be confirmed against the
    disassembly.

## Writers confirmed (step 1, 2026-12-18)

These come from an address-of store scan: addrscan.py (local tool; controls in addrscan-controls/, shipped with the review-07 batch), built on
review 05's rd.analyse. It tracks addresses formed with lui/addi/mv LO12_I through mv/addi/add
chains. The reviewer's storescan.py follows only pointer loads, so it reports nothing for an
address-of anchor.
- .LANCHOR45 is s_mesh_group_addr (mesh.o .bss, 8 bytes: +0 count, +4 list):
  - esp_mesh_set_group_id (public) passes &s_mesh_group_addr to esp_mesh_insert_group_addr, which
    stores the count at +0 (+0xf0 `sw a5,0(s0)`, where s0 is its argument) and the list at +4
    (+0xea);
  - esp_mesh_delete_group_id (public) passes it to esp_mesh_delete_group_addr;
  - esp_mesh_stop +0x69e and +0x6ae zero both words.
  - So get_group_list 0x78 (`num >= count`): both arms are in domain.
- .LANCHOR2 (mesh_schedule.o) is is_mesh_tx_started (1 byte):
  - esp_mesh_tx_task_init +0x206 `sb s0,0(s2)`, where s0 = 1 (sole reaching def `li s0,1` at
    +0x168);
  - mesh_tx_task_deinit +0x1b6 `sb zero`.
  - Both are reached from esp_mesh_start/esp_mesh_stop, so print_txQ_waiting 0x6a has both arms in
    domain.
- .LANCHOR6 is g_mesh_ext_cfg:
  - +188 (non-mesh connections) is written by esp_mesh_set_non_mesh_connections +0x7c
    `sb a5,188(a4)`, and esp_mesh_init +0x21e zeroes it;
  - +189 (ap connections) is written by esp_mesh_set_ap_connections +0x7c `sb a5,189(a4)`.
  - Both setters are reached from the public esp_mesh_set_config/esp_mesh_set_ap_connections, so
    set_ap_connections 0x16 and 0x2e have both arms in domain.
    - Correction to the earlier note: 0x2e is the LOG site.
    - 0x2 (`blez a0`, max_connection <= 0): the app argument, so both arms are in domain.
- Other globals:
  - g_mesh_topology: esp_mesh_set_topology +0x14 stores its argument (public), and esp_mesh_init
    +0x21a zeroes it.
  - g_is_root_fixed: mesh_set_type +0x10c stores its parameter, +0x230 stores 1, and +0x190/+0x222
    store 0. The value also changes in mesh_nwk_manual_networking and mesh_nwk_task_main.
  - g_mesh_manual_nwk: mesh_set_type +0x238 stores 1, +0x114 stores its parameter, +0x198 stores 0.
  (mesh_set_type is the io-process path behind esp_mesh_set_type/esp_mesh_fix_root/
  esp_mesh_set_self_organized.)

## Call-site arguments (step 2), from rd.analyse reaching definitions at each real call

The full table is callargs-g2.txt (next to these notes) (callers from census-full.json).

| body / site | tested value | arms |
|---|---|---|
| get_optlen 0x0 `bnez a0` | arg; the sole caller (mesh_process_mcast_cover_node+0x16e) passes s3+14, with s3 = lw 0(a0) @0xde | NULL arm: PROOF candidate (s3 is a packet data pointer, so +14 is not 0) |
| get_optlen 0x70 | g_mesh_topology == 0 | both in domain (esp_mesh_set_topology) |
| send_rtable_request 0x8 | arg; the sole caller (esp_mesh_nwk_redundant_route+0xd0) passes lw 44(sp), which holds a1/a0 at +0x7e/+0xfc/+0x17e | OPEN: trace those three stores |
| set_non_mesh_connections 0xa `bltz a0` | arg; the sole caller (esp_mesh_set_config+0x282) passes `lbu 177(s2)`, which is zero-extended to 0..255 | negative arm: PROOF candidate (clear: lbu cannot yield < 0) |
| set_non_mesh_connections 0x1e | arg vs 10 - ap_connections | both in domain (app config byte, app ap_connections) |
| free_context 0x8 | arg; mesh_send_block_deinit+0x86 passes literal 0, and the other 25 calls pass stored context pointers | NULL arm in domain if mesh_send_block_deinit+0x86 is reachable in domain (callers: esp_mesh_send_block_init, mesh_send_block_main), still to check |
| free_context 0x6e | ctx->first word is NULL | OPEN: name the writer |
| clear_parent.part.0 0x24, node_process_cycle 0x2a | mesh_malloc() == NULL | RULE QUESTION: is heap exhaustion in domain? |
| clear_parent.part.0 0x9e | g_mesh_manual_nwk == 1 | both in domain (mesh_set_type stores 1 and 0) |
| clear_parent.part.0 0xda | g_is_root_fixed | both in domain (mesh_set_type) |
| node_process_cycle 0x90 `bne s1,22` | arg; the callers pass 10 (+0x19ae) and 22 (+0x1aba) | both in domain |
| send_roots_gone 0x8 | arg; the sole caller passes param a1 of mesh_nwk_check_conflict_roots | OPEN: trace mesh_nwk_task_main's argument |
| send_roots_stop/fixed 0x8 | arg; the callers pass s1+4 (s1 = param a1 of check_conflict_roots) and &stack+439 | NULL arm: PROOF candidate (stack address non-NULL; s1+4 non-NULL if s1 is a valid pointer) |
| send_roots_fixed 0xae | memcmp(...) != 0 | both in domain (data) |
| mesh_set_id 0x8 | arg; esp_mesh_set_id calls it only after its own `bnez a0` at +0x64 (a0 = s0 = param), and mesh_nwk_io_process passes s0+4 | NULL arm: PROOF candidate |
| mesh_set_id 0x88 | esp_wifi_vnd_mesh_get() != 0 | OPEN: libnet80211 return set (read only) |
| set_io_process 0xa | arg; all 13 callers pass &stack+12/28 | NULL arm: PROOF candidate (clear) |
| set_io_process 0xc2 | esp_mesh_push_to_nwk_queue() != 0 | OPEN: name its failure returns (queue full is plausible) |

## Open in this group (need a named writer or a caller analysis first)

- esp_mesh_print_txQ_waiting: 0x6a reads a mesh.o .LANCHOR2 byte; writer not named yet.
- esp_mesh_set_ap_connections: 0x16 and 0x2e read .LANCHOR6+188 (a connection count); writer not
  named yet.
- Internal bodies whose argument tests need the real callers: esp_mesh_get_optlen,
  esp_mesh_send_rtable_request, esp_mesh_set_non_mesh_connections, esp_mesh_free_context,
  esp_mesh_clear_parent.part.0, mesh_node_process_cycle, mesh_send_roots_gone/stop/fixed,
  mesh_set_id and mesh_set_io_process.
- mesh_flush_upstream_packets: approved no-c3-caller, so it is not promoted.
