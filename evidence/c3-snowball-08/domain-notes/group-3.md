<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain notes, group 3 (bodies with no unresolved one-way site once review 07 lands)

The candidate list and the mechanical arm tags come from an arm tagger (armtag.py, shipped with review 07: rd.analyse
reaching definitions over the receipts' both-ways sites that no review covers yet). Tags:
- LOG: `bgeu/bltu 2, g_log_level`. Writer: esp_wifi_internal_set_log_level from esp_wifi_init's
  CONFIG_LOG_MAXIMUM_LEVEL, so both arms are in domain.
- MALLOC: a zero-test of the mesh_malloc/os_malloc return. Heap exhaustion is in domain (ruling of
  2026-12-18).
- MEMCMP: a zero-test or sign test of a memcmp/strncmp return over in-domain data (addresses,
  IDs). Equal and unequal both occur.
- STARTED: g_is_mesh_started, set through esp_mesh_start and cleared by esp_mesh_stop.

The census lists 135 candidate bodies, which have 182 LOG, 47 MEMCMP, 7 MALLOC, 7 STARTED and
858 other arms. Hand notes follow, starting with the bodies that have the fewest other arms.

## Notes written

- **mesh_send_roots_gone, mesh_send_roots_stop, mesh_send_roots_fixed**:
  - 0x8 is in review 07;
  - 0x14 is LOG;
  - roots_fixed 0xae is MEMCMP (memcmp against g_mesh_self_map_addr).
  - Promotable once review 07 is approved.
- **esp_mesh_clear_parent.part.0**:
  - 0x24 is MALLOC (ruling);
  - 0x9e (g_mesh_manual_nwk == 1) and 0xda (g_is_root_fixed): mesh_set_type stores 1, 0 and its
    parameter (addrscan), so both arms are in domain;
  - the rest is LOG.
  - Promotable now: no review-07 site.
- **mesh_node_process_cycle**:
  - 0x2a is MALLOC;
  - 0x90 (`bne s1,22`, s1 = param a0): mesh_nwk_task_main calls it with 10 (+0x19ae) and 22
    (+0x1aba), so both arms are in domain.
  - Promotable now.
- **mesh_set_io_process**:
  - 0xa is in review 07;
  - 0x16 is LOG;
  - 0xc2 (esp_mesh_push_to_nwk_queue() != 0): it returns 0x400c when the OS-adapter queue send
    (osi +112, timeout 0) fails, that is when the queue is full. That is in domain by the
    queue-full ruling. It returns 0 on success.
  - Promotable once review 07 is approved.
- **esp_mesh_check_nonassociated_children**:
  - 0x1e (`beq lh 14(sp), -1`): esp_mesh_lookup_route(addr, &sp+11, &sp+12) first stores -1 into
    out+2 (+0x88/+0x8e) and overwrites it with the sub-route index only on a hit (+0x14a). So the
    arms are "the address is in the routing table" and "it is not", and both are in domain.
  - Other arms: LOG.
  - Promotable now.
- **esp_mesh_get_total_node_num**:
  - 0x34 (`beq` cached count .LANCHOR4+20 vs esp_wifi_vnd_mesh_get's fresh count): the counts
    differ on the first call after a change and are equal on a repeat call, so both arms are in
    domain.
  - Promotable now.
- **esp_mesh_is_my_group**:
  - 0x24 (`blt i, count`, count = s_mesh_group_addr+0, written by esp_mesh_insert_group_addr from
    the public esp_mesh_set_group_id): this is the loop test. A count >= 1 gives both arms, and a
    count of 0 gives the exit arm alone. Both are in domain.
  - Other arms: MEMCMP.
  - Promotable now.
- **esp_mesh_get_parent_bssid** (public, esp_mesh.h):
  - 0x8 is PTR (application out-pointer);
  - 0x6e g_mesh_is_root: mesh_set_parent +0x4a4 stores 1, mesh_set_type stores its parameter, 1
    and 0, and esp_mesh_init / clear_parent.part.0 / parent_reselect store 0. Both arms are in
    domain;
  - 0x82 g_is_wifi_connected (mesh_parent.o .bss, through .LANCHOR2): mesh_nwk_task_main +0xf40
    stores 1, and mesh_nwk_process_disconnected +0x4 and nwk_task_main +0x1be/+0x24a/+0x2266 store
    0. Both arms are in domain;
  - the rest is LOG.
  - Promotable now.
- Shared facts for the public setters (mesh.o):
  - INITED: .LANCHOR8 is g_is_mesh_inited. esp_mesh_init +0x222 stores 1, and esp_mesh_stop +0x126
    stores 0. esp_mesh_stop is called from esp_mesh_deinit and from esp_mesh_start's failure path.
  - STARTED: .LANCHOR0 is g_is_mesh_started. esp_mesh_start +0x1e8 stores 1, and esp_mesh_stop
    +0x11e stores 0.
  - NWK-INITED: esp_mesh_is_nwk_inited() returns mesh_parent.o's is_nwk_running byte. Its only
    writer is mesh_nwk_task_main +0xbe (stores 1), and the byte is never cleared. So it is 0 until
    the network task first runs (an API called after esp_mesh_init and before esp_mesh_start) and 1
    afterwards. Both arms are in domain.
  - NWK-TASK: esp_mesh_is_nwk_running(current task) is "the caller runs on the mesh network task".
    Application event handlers never run there: esp_mesh_send_event_internal is
    esp_event_post(MESH_EVENT, ...) (esp_wifi/src/mesh_event.c:22), so they run on the event-loop
    task. The "on the network task" arm is therefore in domain only where an internal caller runs on
    that task.
- **esp_mesh_set_router** (public):
  - 0x8 is PTR;
  - 0x7a is NWK-INITED;
  - 0x9e is NWK-TASK, and both arms are in domain: an application task gives 0 (the io path,
    mesh_set_io_process type 9), and mesh_set_parent (run on the network task through
    mesh_nwk_io_process) calls esp_mesh_set_router, which gives 1;
  - the rest is LOG.
  - Promotable now.
- **esp_mesh_set_capacity_num** (public):
  - 0x8 is INITED;
  - 0x6a is STARTED;
  - 0x74 (`bltu 999, num-1`) is a range check on the application argument, so both arms are in
    domain;
  - the rest is LOG.
  - Promotable now.
- **esp_mesh_set_ap_password** (public):
  - 0x8 is PTR;
  - 0x68 (`bltu 63, len-1`) is the application argument's length;
  - 0x78 (`lw 200(g_mesh_ext_cfg)` == 0): the authmode field, written by the public
    esp_mesh_set_ap_authmode +0x12 `sw a0,200(a5)`. Open and non-open are both in domain;
  - the rest is LOG.
  - Promotable now.
- **esp_mesh_set_type 0x9a, esp_mesh_get_subnet_nodes_num 0xd4, esp_mesh_ps_get_duties 0xd0**
  (NWK-TASK): **in domain**, by the coordinator's ruling of 2026-12-18. Application callbacks that
  run on the network task, such as the IE crypto callbacks, may call public mesh APIs. Retail
  already counts these arms both ways, so the three bodies are promotable once their other arms
  (below) are noted. Background: None of these has an internal caller, so the
  "on the network task" arm needs application code running on that task. The only such code is an
  application-supplied mesh IE crypto callback (esp_mesh_set_ie_crypto_funcs), and nothing documents
  calling these APIs from it. Their other arms are in domain: 0x10 STARTED or INITED, 0x64 PTR,
  0x76 NWK-INITED, and LOG.
- Ruling of 2026-12-18 (MBOX-RACE): a mesh mailbox handle that is NULL because of a deinit race is
  in domain. Concurrency and deinit races are in domain, as in the ESP_ERR_WIFI_NOT_INIT ruling.
  Queue-full returns from the OS adapter (queue send with timeout 0 != pdPASS) are in domain under
  the queue-full ruling.
- **esp_mesh_push_to_ack_state_queue** (mesh_schedule.o):
  - 0x8 is in review 07;
  - 0x70 (`lw` mbox .LANCHOR6, NULL?) is MBOX-RACE: esp_mesh_tx_task_init creates the mbox
    (esp_mesh_create_mbox), mesh_tx_task_deinit +0x16a zeroes it, and the caller is mesh_tx_cb
    (the TX-done callback);
  - 0xb4 (`bne ret,1`, osi +108 queue send with timeout 0): queue full is in domain;
  - the rest is LOG.
  - Promotable once review 07 is approved.
- **esp_mesh_push_to_xmit_state_queue** (mesh.o):
  - 0x8 is in review 07;
  - 0x72 (mesh_xmit_state_mbox, .LANCHOR33) is MBOX-RACE: esp_mesh_start creates it (+0x19c) and
    esp_mesh_stop frees and zeroes it (+0x4a4/+0x4ac);
  - 0xb8: queue full is in domain;
  - the rest is LOG.
  - Promotable once review 07 is approved.
- **esp_mesh_get_subnet_nodes_num, esp_mesh_ps_get_duties** (public):
  - 0x10 is STARTED;
  - 0x64 (`bnez a0`, a0 = the application's out-pointer) is PTR;
  - 0xd4/0xd0 are NWK-TASK (in domain, see above);
  - the rest is LOG.
  - Promotable now.
- **esp_mesh_set_type** (public):
  - 0x10 is INITED;
  - 0x76 is NWK-INITED;
  - 0x9a is NWK-TASK;
  - the rest is LOG.
  - Promotable now.
- **esp_mesh_push_to_rx_queue** (mesh_wifi.o):
  - 0xa is in review 07;
  - 0x76 (rx mbox NULL) is MBOX-RACE;
  - 0xd0: queue full is in domain;
  - 0xbc (`bltu 63, osi+120(mbox)`, messages waiting > 63): esp_mesh_rx_task_init +0x3a creates
    this mbox (.LANCHOR0, mesh_wifi.o) with depth 64, so the arm means "the queue is full". That
    is in domain under the queue-full ruling.
  - Promotable once review 07 is approved.
- More mechanical tags (the arm tagger, extended 2026-12-18):
  - INITED / STARTED: loads of g_is_mesh_inited / g_is_mesh_started, through the local anchor
    resolved by section name;
  - NWK-INITED / NWK-TASK: returns of esp_mesh_is_nwk_inited / esp_mesh_is_nwk_running;
  - PUBLIC-ARG: a zero-test of an entry parameter in a function declared in esp_mesh*.h. Applications
    may pass any value, so both arms are in domain.
- CONFIGURED: g_mesh_ext_cfg byte 0 (mesh.o .LANCHOR6+0) is the "configured" flag.
  esp_mesh_set_config +0x4ae stores 1 (`li a5,1; sb a5,0(s3)`), and esp_mesh_init's memset of
  g_mesh_ext_cfg (+0x11e) clears it. No other store reaches byte 0 (addrscan over every libmesh
  member: the THROUGH/DIRECT stores at offset 0 are only +0x4ae; the escapes are reads, i.e.
  memcpy/memcmp sources, or other offsets). APIs called before or after esp_mesh_set_config give
  both arms.
- MYSELF-MBOX: mesh_myself_mbox (mesh.o .LANCHOR2) is created by esp_mesh_start (create_mbox +0x16c)
  and zeroed by esp_mesh_stop (+0x314). A NULL after the STARTED check is MBOX-RACE, in domain.
- **esp_mesh_set_id** (public): INITED 0x10, PUBLIC-ARG 0x64, MEMCMP 0xce, STARTED 0xd8,
  NWK-INITED 0xfe, NWK-TASK 0x122, and LOG. Promotable.
- **esp_mesh_get_subnet_nodes_list** (public): STARTED 0x10, PUBLIC-ARG 0x64/0xba/0xf4, NWK-TASK
  0x110, and LOG. Promotable.
- **esp_mesh_recv** (public): INITED 0x12, STARTED 0x6c, 0xb4 MYSELF-MBOX, PUBLIC-ARG 0x108/0x13c,
  and LOG. Promotable.
- **esp_mesh_set_parent** (public): INITED 0x14, 0x72 CONFIGURED, PUBLIC-ARG 0xb4, NWK-INITED
  0x122, NWK-TASK 0x14c, and LOG. Promotable.
- **esp_mesh_set_ie_crypto_funcs** (public): INITED 0x12, 0x72 CONFIGURED, NWK-INITED 0x92, NWK-TASK
  0xfa, and LOG.
  - 0xa0 (`beqz a0`, a0 = mesh_set_io_process() on the application-task path or
    mesh_set_ie_crypto_funcs() on the network-task path): mesh_set_io_process returns
    esp_mesh_push_to_nwk_queue's result, which is 0 on success and 0x400c when the queue is full.
    Both arms are in domain.
  - Promotable.
- **esp_mesh_set_ie_crypto_key** (public): INITED 0x14, PUBLIC-ARG 0x6e, NWK-INITED 0x112,
  NWK-TASK 0x138, and LOG.
  - 0xd0 (`bltu 56, len-8`) checks the application's key length;
  - 0xdc is CONFIGURED;
  - 0x14c is the mesh_set_io_process return, as above.
  - Promotable.
- **esp_mesh_switch_channel** (public): NWK-INITED 0xe8, NWK-TASK 0x10c, PUBLIC-ARG 0xd8, and LOG.
  - 0x8 g_mesh_is_root: writers as for get_parent_bssid;
  - 0x1c (`bgeu 13, chan-1`) checks the application's channel;
  - 0x78 (`bgez a2`) is the sign of the application's csa_count.
  - Promotable.
- ROUTER-BIT: g_mesh_ext_cfg+0xc4 bit 1 (value 2). mesh_set_router +0x7a sets it (`ori 2`; reached
  from the public esp_mesh_set_router), and mesh_set_parent +0x5c0 clears it (`andi -3`; reached
  from the public esp_mesh_set_parent). mesh_set_router +0x212..0x216 also rewrites the low 2 bits.
  Both states are in domain.
- **mesh_root_process_connect**: 0x16 is ROUTER-BIT; 0x32 and 0x50 are MEMCMP; 0x36/0x38 are in
  review 07. Promotable.
- **mesh_nwk_remove_conflict_roots** (callers: mesh_nwk_check_conflict_roots and
  mesh_nwk_task_main, table = &stack+360 in mesh_nwk_task_main):
  - 0xa0 (`beqz (entry[1] >> 2) & 1`): the valid bit of each 7-byte entry of the 10-entry
    conflict-roots table. mesh_nwk_add_conflict_roots fills the table from conflict-root
    information received from other mesh nodes, which are in domain, so valid and empty entries
    both occur;
  - 0xfe (`bne i,10`): the loop test, both arms whenever the scan runs to the end without a match;
  - 0xb0 is MEMCMP, and 0x20/0xd0 are LOG;
  - 0x14/0x88 are in review 07.
  - Promotable.
- **esp_mesh_set_non_mesh_connections**:
  - 0xa is in review 08;
  - 0x1e (`bge 10 - ap_connections, num`): num is the application's mesh_cfg byte, and
    ap_connections comes from the public esp_mesh_set_ap_connections. Both arms are in domain;
  - the rest is LOG.
  - Promotable.
- **mesh_set_id**:
  - 0x8 is in review 08;
  - 0x14 is LOG;
  - 0x88 (`bnez` on esp_wifi_vnd_mesh_get's return, libnet80211 ieee80211_api.o, read only): it
    returns 0x3001 ESP_ERR_WIFI_NOT_INIT when wifi_init_completed() is false (deinit race, in
    domain) and 0x101 ESP_ERR_NO_MEM when the OS-adapter allocation fails (heap exhaustion, in
    domain). Otherwise it returns the result of a tail call that completes the request. Its other
    error returns are 0x3002 (mode check), 258 (NULL output, impossible here since the caller
    passes &stack+4) and -1. Both arms are in domain.
  - Promotable.
- TOPO: g_mesh_topology. The public esp_mesh_set_topology +0x14 stores its argument
  (MESH_TOPO_TREE or MESH_TOPO_CHAIN), and esp_mesh_init +0x21a stores 0 (tree). Both arms are in
  domain.
- MAXLAYER: g_mesh_max_layer (mesh.o .data, .LANCHOR7). The public esp_mesh_set_max_layer +0x22
  stores its argument, and esp_mesh_init +0x20a stores the default.
- CONN-SLOT: g_mesh_conn is the 10-slot child-connection array (64 bytes a slot); +6 bit 0 is
  "slot in use". Children connect and disconnect, so used and empty slots both occur.
- **esp_mesh_get_routing_table** (public):
  - 0xf2 (`bltu size, table_size*6`) compares the application's buffer size with the routing-table
    size, so both arms are in domain;
  - 0x156 is CONN-SLOT;
  - 0x1a0 (`bne i,10`) is the loop over the 10 slots. It has no exit inside the loop, so every call
    takes both arms;
  - the rest is LOG.
  - Promotable.
- **mesh_scan_done_process_weak**:
  - 0x1a (`beqz is_mesh_last_parent(addr)`): it returns 0 for NULL, and otherwise
    memcmp(addr, last-parent) == 0 && memcmp(last-parent, current) != 0, which depends on data;
  - 0x48/0x8c are TOPO;
  - the rest is LOG/MEMCMP.
  - Promotable.
- Argument-chain candidates for the next review batch, not notes (they need argaddr v3, which is
  unreviewed):
  - esp_mesh_send_rtable_request 0x8: the argument is slot 44(sp) of esp_mesh_nwk_redundant_route,
    whose only reaching store at the call (+0xcc) is +0x7e `sw a1` with a1 = entry a0 + 10. That a0
    is review 07's non-NULL site 0xc. The stores at +0xfc/+0x17e are log timestamps after the call.
  - mesh_malloc_rmv_announcement 0x2a: the sole caller, mesh_pack_rmv_announcement+0x2a, passes
    its own a1 or &stack+30.
- AP-IE: field +92 of an AP-list record (esp_mesh_ap_enqueue, mesh_common.o) points to the
  record's private copy of the scanned AP's 58-byte vendor mesh IE. +0x17a stores it only when the
  source record has one (allocated, otherwise left NULL), and esp_mesh_ap_list_clear +0x9a zeroes
  it. Plain router APs have no mesh IE and mesh nodes do, so NULL and non-NULL both occur in scans.
- SELECT-NULL: mesh_select_parent, mesh_select_router and mesh_nwk_process_nvs_settings return an
  AP-list record, or an explicit 0 (`li a0,0`) when nothing suitable was found (for example after
  an empty scan). Both are in domain.
- IE17: g_mesh_ie+0x11. mesh_nwk_process_child_event +0x6a stores a value it computes over the
  child table, and mesh_nwk_check_layer / process_conflict_discnx / process_no_parent /
  nwk_task_main / esp_mesh_ie_init store 0. Both zero and nonzero are in domain.
- **esp_mesh_set_parent_candidate_config** (caller: esp_mesh_parent_select, with a0 = the
  selected record):
  - 0x0 is SELECT-NULL;
  - 0x28 is AP-IE;
  - 0x32 is TOPO;
  - the rest is LOG.
  - Promotable.
- **esp_mesh_is_switch_parent** (caller: esp_mesh_parent_select, with a0 = the selected record):
  - 0x28 is AP-IE;
  - 0x96 is is_mesh_last_parent (data, see mesh_scan_done_process_weak);
  - the rest is LOG/TOPO/MEMCMP.
  - Promotable.
- **mesh_update_current_parent**:
  - 0xc (a0 NULL?): mesh_select_router +0x30 passes a literal 0 on one path, and the other callers
    pass records or &stack+84. Both arms are in domain;
  - 0xe0 is AP-IE;
  - 0xfa is TOPO;
  - the rest is LOG.
  - Promotable.
- **mesh_topo_get_ttl** (callers: esp_mesh_wifi_recv_cb, the rx path; esp_mesh_delivery_toSelf;
  mesh_tx_cb):
  - 0x8 is TOPO;
  - 0x22 (option type byte == 6) and 0x34 (16-bit option length == 2): a1 points at the mesh packet
    option header (frame + 42, or + 28 in tx_cb). On the rx path (esp_mesh_wifi_recv_cb) these
    bytes are peer-controlled: a received header, well-formed or malformed, may carry any type and
    any length. So every outcome of both tests is in domain regardless of what local senders build,
    and the oracle cases reach both arms of each (branch_coverage counts them both ways).
  - Promotable.
- **mesh_nwk_check_layer** (callers: mesh_nwk_process_ie_change and mesh_nwk_task_main; a0 = a layer
  from a received IE byte or from the manual network config):
  - 0x1a / 0xac compare it with MAXLAYER, so both arms are in domain;
  - 0x30 is IE17;
  - the rest is LOG.
  - Promotable.
- **esp_mesh_remove_children**:
  - 0x20 (a1 == 0?): esp_mesh_nwk_task_deinit passes 0 (from esp_mesh_deinit), and
    mesh_nwk_task_main passes &stack+208 through mesh_nwk_process_leaf. Both arms are in domain;
  - 0xa0 (esp_mesh_remove_child() != 0): it returns -1 for a CONN-SLOT that is not in use and 0
    after removing a child, so both occur;
  - 0x128 (`bne i,10`) is the loop over the child slots;
  - the rest is LOG.
  - Promotable.

- **mesh_nwk_process_conflict_discnx**:
  - 0x18 tests g_mesh_ie+17. mesh_nwk_process_child_event stores the number of mesh children in the
    AP station list there (esp_wifi_ap_get_sta_list count, +0x6a). mesh_nwk_check_layer (+0x9c) and
    this body (+0x32) store 0. Both values are in domain: a node with and a node without children.
  - 0x46 tests g_mesh_self_organized. The writers are mesh_set_self_organized (from the public
    esp_mesh_set_self_organized, app bool) and esp_mesh_init. Both values are in domain.
  - Promotable.
- **mesh_nwk_check_no_parent_found** (a1 = attempt counter at mesh_nwk_task_main 200(sp)):
  - 0x10 tests a1 == 0. task_main stores 0 at +0x92 (start), +0xd2c and +0xdf8 (resets), and passes
    counter+1 at +0xdd6. mesh_nwk_process_look_for_network passes the counter unchanged (*a3 =
    &stack+200, +0xbe). So both 0 and nonzero arrive.
  - 0x22 tests a1 % g_mesh_cfg_attemps.fail (+8; written by esp_mesh_set_attempts from the app
    config). The counter counts up by 1, so both zero and nonzero remainders occur for any divisor >= 2.
  - Promotable.
- **esp_mesh_ap_list_clear** (list nodes built by esp_mesh_ap_enqueue, which copies +92 / +96 from the
  record it is given):
  - 0x7c is the walk over the list (empty and non-empty lists).
  - 0x88 / 0xa0 test node+92 (mesh IE copy) and node+96. esp_mesh_scan_done sets +92 (208(sp) of its
    record) only when the scanned AP carries the mesh vendor IE (112(sp) > 0) and +96 only for one IE
    length. Both are peer-controlled. mesh_add_invalid_rc enqueues a memset record with both NULL.
    mesh_check_rc_expire sets +92 to a stack buffer. So each field is both NULL and non-NULL.
  - Promotable.
- **esp_mesh_ap_list_clear_expire**:
  - 0x9e is the list walk (a match exits early; no match reaches NULL).
  - 0xa8 tests node+108. esp_mesh_ap_enqueue sets 1 from the peer IE flags,
    esp_mesh_ap_list_find_invalid stores 0 and 1, and this body stores 1. Both values are in domain.
  - 0xb8 is MEMCMP.
  - Promotable.
- **esp_mesh_pm_tx_null_process** (address taken: esp_mesh_quick_funcs+132, installed by
  esp_mesh_quick_funcs_init +0x172). The only reader is libpp pm.o pm_tx_null_data_done_process +0x44
  (read only; libpp is not changed). It calls with a1 = its own a1 (the PS null-frame tx-done status,
  nonzero there) and a2 = the pm byte .LANCHOR0+9 (a failure counter: pm_tx_null_data_done_process
  +0x28c increments it, and +0x16a / +0x2a8 and pm_start clear it).
  - 0x8 tests a1 == 1, that is whether the null frame was acknowledged. Both outcomes depend on the
    radio channel.
  - 0x36 tests a2 > 15: consecutive failures.
  - 0x48 tests this body's own counter (+24, cleared at 0x20 / 0x52) > 23. That is the run of failures
    before pm_stop.
  - All in domain. Promotable.
- **mesh_ps_control_set_awake** (a0 = .LANCHOR19, from esp_mesh_process_ps_awake):
  - 0x8 tests g_mesh_ie+17, the child count (see conflict_discnx).
  - 0x20 tests bit 8 of the child slot word (+36+4i). mesh_child_set_ps_duty sets it and
    mesh_child_clr_ps_duty clears it, as a child's PS duty IE arrives or goes (peer-controlled).
  - 0x46 is the loop over 10 slots.
  - Promotable.
- **mesh_nwk_duty_check_duration_expire** (a0 = duration in minutes; a1:a2 = start time in us):
  - Callers: esp_mesh_ps_duty_cycle_get_process, esp_mesh_root_process_duty_duration_expire and
    mesh_nwk_duty_process_remaining. Each reads the duration from esp_mesh_ps_duty (+3..+6).
  - That field is written by esp_mesh_ps_duty_cycle_set_process. Its callers are
    esp_mesh_parse_ps_ie +0x254 (rx path: the duration a peer sends, any value),
    mesh_nwk_duty_process_remaining, and the address-taken quick-funcs slot (the
    esp_mesh_set_network_duty_cycle path: app value, -1 allowed for the root).
  - 0x0 (`bltz`): -1 versus a non-negative duration.
  - 0x42 / 0x46 / 0x4a: the 64-bit compare of elapsed time against duration*60e6. The high word is
    nonzero from 72 minutes up. Both outcomes of each test are in domain, because the duration is
    peer- or app-chosen and elapsed time grows.
  - Promotable.
- **ieee80211_recv_mesh_duty_signaling** (quick-funcs slot +172, set by esp_mesh_quick_funcs_init
  +0xdc):
  - The only reader is libnet80211 ieee80211_public_action_recv_mesh_awake (read only). It is
    registered by ieee80211_mesh_quick_init as the public-action (4, 9) receive handler, and calls
    with a0 = received action frame + 5. So every byte the body tests is peer-controlled.
  - 0x26 esp_mesh_check_vnd_ie and 0x34 is_esp_mesh_duty_signaling: validity of the peer element.
  - 0x9a / 0xda: the peer's sequence word versus .LANCHOR32, which this body sets to the last
    accepted peer sequence at +0xea. Newer, equal and older all occur.
  - 0xa2: the peer count byte, zero or nonzero.
  - 0x5e is MEMCMP.
  - Promotable.

## Open in this group

- **esp_mesh_set_non_mesh_connections**: 0xa (`bltz` on the lbu argument) needs a hand proof;
  0x1e is in domain (app config).
- **mesh_set_id**: 0x8 needs a hand proof (esp_mesh_set_id's NULL guard; mesh_nwk_io_process
  passes s0+4); 0x88 needs esp_wifi_vnd_mesh_get's return set.
- **esp_mesh_free_context**: 0x8 depends on whether the send-block mbox enqueuer can enqueue a NULL
  context; 0x6e needs the ctx field writer.
- **esp_mesh_get_optlen**: 0x0 needs a hand proof (packet pointer + 14).
- **esp_mesh_send_rtable_request**: 0x8 needs the redundant_route stack slot 44(sp) traced.
- **mesh_nwk_io_process**: 0x6e (`bltu 12, type`) is a jump-table bound. It is infeasible if every
  io message type pushed is <= 12, which makes it a proof candidate.
- **mesh_root_process_connect**: 0x16 (flag bit 2) and two RET arms.
