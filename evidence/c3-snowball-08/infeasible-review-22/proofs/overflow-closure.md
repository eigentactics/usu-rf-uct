<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Overflow closure for the follow-up buffer at mesh_nwk_task_main sp+616

Each row is an entry of `followup-616.txt` UNRESOLVED: a call that receives the address of a stack object of mesh_nwk_task_main (frame 864) at distance d = 616 - start below the follow-up buffer, or (d = 0) the buffer itself. A row is closed when no write through that address can reach the buffer's type word. `_log_write` (osi+332) callers only read their arguments: none of the 898 strings in libmesh's string sections contains a `%n` conversion.

| callee | reg | d | site | closed because |
|---|---|---:|---|---|
| esp_mesh_set_router_bssid | a0 | 180 | mesh_nwk_task_main+0x34d0 | libnet80211; posts an ioctl whose progress function (wifi_mesh_router_bssid_set_progress) memcpy-reads 6 bytes from the pointer |
| esp_mesh_send_event_internal | a1 | 308 | mesh_nwk_task_main+0x3456 | ESP-IDF mesh_event.c: esp_event_post(MESH_EVENT, id, data, size, 0) copies the data out (read) |
| ? | a1 | 176 | mesh_encrypt_ie_plain_key@94 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a2 | 0 | esp_mesh_send_rmv_announcement@f2 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| mesh_nwk_remove_conflict_roots | a1 | 256 | mesh_nwk_task_main+0x2fb8 | conflict-roots table at sp+360 (72 bytes: count byte + 10 entries of 7 bytes, memset 71 at +0x68): stores at base + 7i (+0/+1) with i < 10 (`bne i,10`): highest offset 71 |
| ? | a1 | 256 | mesh_nwk_remove_conflict_roots@ee | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| memcpy | a0 | 308 | mesh_nwk_task_main+0x2eb6 | memcpy(sp+308, _, 6); d = 308 |
| ? | a2 | 256 | mesh_nwk_check_conflict_roots@a8 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| mesh_send_roots_gone | a0 | 392 | mesh_nwk_check_conflict_roots@15a | wrapped in {262, ptr} for esp_wifi_vnd_roots_set -> wifi_mesh_roots_ie_set_progress -> ieee80211_vnd_mesh_roots_set(type, ptr, n): the pointer is only memcpy source / memcmp operand there and in its callees, except _mesh_remove_gone, which writes offsets 0 and 1 |
| ? | a1 | 392 | mesh_nwk_check_conflict_roots@a8 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| memcpy | a0 | 392 | mesh_nwk_task_main+0x2dc2 | memcpy(sp+224, _, 12); d = 392 |
| mesh_nwk_process_leaf | a2 | 0 | mesh_nwk_process_conflict_discnx@22 | a1 (sp+208) goes to esp_mesh_remove_children -> esp_mesh_pack_rmv_announcement, which writes only offsets 1..6, and to esp_mesh_send_rmv_announcement, whose esp_mesh_send_mgmt only reads it (mesh_parse_option / mesh_add_option read their first argument); a2 (the follow-up buffer itself, from conflict_discnx) goes to esp_mesh_send_rmv_announcement, where it reaches only osi+340 log calls: no store through it |
| memcpy | a0 | 376 | mesh_nwk_task_main+0x2cfa | memcpy(sp+240, _, 6); d = 376 |
| mesh_nwk_find_conflict_roots.part.0 | a1 | 256 | mesh_nwk_task_main+0x2cc6 | same table; stores at base + 7i + 1 and base + 0, i < 10 |
| mesh_nwk_add_conflict_roots | a2 | 256 | mesh_nwk_task_main+0x2c7e | same table; memcpy(base + 2 + 7i, _, 6) with i <= 9, stores at base + 7i + 1 with i <= 10, base + 0: highest offset 71 |
| mesh_nwk_add_conflict_roots | a2 | 256 | mesh_nwk_task_main+0x2c7e | same table; memcpy(base + 2 + 7i, _, 6) with i <= 9, stores at base + 7i + 1 with i <= 10, base + 0: highest offset 71 |
| mesh_nwk_add_conflict_roots | a2 | 256 | mesh_nwk_task_main+0x2c7e | same table; memcpy(base + 2 + 7i, _, 6) with i <= 9, stores at base + 7i + 1 with i <= 10, base + 0: highest offset 71 |
| mesh_nwk_process_leaf | a1 | 408 | mesh_nwk_task_main+0x2bea | a1 (sp+208) goes to esp_mesh_remove_children -> esp_mesh_pack_rmv_announcement, which writes only offsets 1..6, and to esp_mesh_send_rmv_announcement, whose esp_mesh_send_mgmt only reads it (mesh_parse_option / mesh_add_option read their first argument); a2 (the follow-up buffer itself, from conflict_discnx) goes to esp_mesh_send_rmv_announcement, where it reaches only osi+340 log calls: no store through it |
| esp_mesh_is_roots_found | a2 | 412 | mesh_node_process_healing@a8 | takes no argument (uses its own frame); the pointer is live only |
| ? | a2 | 412 | mesh_node_process_healing@32 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_mesh_clear_parent_candidate | a0 | 312 | mesh_nwk_process_disconnected@2e | takes no argument; the pointer is live only |
| ? | a0 | 180 | mesh_connect_to_candidate@46 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a3 | 0 | mesh_nwk_process_yield_roots_monitor@168 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a2 | 174 | mesh_nwk_process_yield_roots_monitor@168 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a1 | 180 | mesh_nwk_process_yield_roots_monitor@168 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| mesh_nwk_process_yield_roots_monitor | a0 | 256 | mesh_nwk_task_main+0x2604 | same table; store at base + 7i + 1, i <= 10 |
| ? | a1 | 174 | esp_mesh_monitor_nonassociated_children@9e | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| mesh_nwk_process_yield_roots_announce | a1 | 178 | mesh_nwk_task_main+0x2432 | same table; store at base + 7i + 1, i <= 10; other uses are memcmp reads and log calls |
| ? | a1 | 178 | mesh_nwk_process_yield_roots_announce@f8 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| mesh_nwk_process_yield_roots_announce | a0 | 256 | mesh_nwk_task_main+0x2432 | same table; store at base + 7i + 1, i <= 10; other uses are memcmp reads and log calls |
| ? | a0 | 256 | mesh_nwk_process_yield_roots_announce@f8 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a1 | 156 | esp_mesh_monitor_nonassociated_children@9e | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a0 | 178 | esp_mesh_refresh_routing_table@62 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_mesh_nwk_redundant_route | a0 | 184 | mesh_nwk_task_main+0x22bc | reads the message (lbu 6, lhu 8); ptr+10 goes to esp_mesh_get_child_idx, esp_mesh_send_rtable_request and esp_mesh_send_rtable_ack, which only read it or pass it to log calls |
| ? | a0 | 174 | esp_mesh_send_mgmt@50 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a0 | 184 | esp_mesh_nwk_redundant_route@38 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| memcpy | a0 | 304 | mesh_nwk_task_main+0x219e | memcpy(sp+312, _, 6); d = 304 |
| esp_mesh_map_deauth | a0 | 174 | mesh_nwk_task_main+0x212c | libnet80211; copies the 6-byte MAC into its own frame (read); its progress function returns 262 |
| ? | a2 | 420 | esp_mesh_lookup_route@3e | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a1 | 425 | esp_mesh_lookup_route@3e | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_wifi_get_mode | a0 | 412 | mesh_nwk_task_main+0x19f4 | writes one wifi_mode_t (4 bytes) at sp+204, far below 616 |
| esp_wifi_vnd_mesh_set | a2 | 0 | mesh_nwk_process_ie_change@246 | takes two arguments (a0, a1); the pointer is in a2, live only |
| ? | a1 | 408 | mesh_nwk_process_ie_change@1c6 | osi+264 `_esp_timer_get_time(void)`: no argument |
| esp_mesh_set_router_bssid | a0 | 147 | mesh_nwk_task_main+0xf36 | libnet80211; posts an ioctl whose progress function (wifi_mesh_router_bssid_set_progress) memcpy-reads 6 bytes from the pointer |
| esp_wifi_set_mode | a1 | 0 | mesh_nwk_process_allow_switch@13a | takes one argument; the pointer is in a1, live only |
| ? | a1 | 0 | mesh_nwk_process_allow_switch@ee | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a0 | 0 | mesh_nwk_process_allow_switch@ee | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a0 | 408 | mesh_nwk_process_no_parent@48 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a2 | 312 | mesh_nwk_check_no_parent_found@4c | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a1 | 424 | esp_mesh_parent_select@62 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| ? | a1 | 400 | mesh_select_parent_try_rssi@138 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_mesh_send_event_internal | a3 | 416 | mesh_nwk_process_look_for_network@2a8 | ESP-IDF mesh_event.c: esp_event_post(MESH_EVENT, id, data, size, 0) copies the data out (read) |
| ? | a3 | 416 | mesh_nwk_process_look_for_network@22a | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_mesh_scan_done | a1 | 424 | mesh_nwk_task_main+0xc7c | writes through its a1 only at offsets 0 and 1 (+0x5b8, +0x5c0) |
| ? | a0 | 400 | esp_mesh_scan_done@f6 | osi+340 `_log_timestamp(void)`: takes no argument; the pointer is only live in a register |
| esp_mesh_scan_done_get_channel | a0 | 368 | mesh_nwk_process_scan_done@1f6 | reads (lbu 1(a5)) only |
| esp_wifi_scan_start | a0 | 356 | mesh_nwk_task_main+0x776 | const wifi_scan_config_t * (read); a1 is the block flag |
| memset | a0 | 356 | mesh_nwk_task_main+0x714 | memset(sp+260, 0, 44); d = 356 |
| esp_mesh_map_deauth | a0 | 176 | mesh_nwk_task_main+0x484 | libnet80211; copies the 6-byte MAC into its own frame (read); its progress function returns 262 |
| memcpy | a0 | 307 | mesh_nwk_task_main+0x3b6 | memcpy(sp+309, _, 8); d = 307 |
| ? | a1 | 184 | mesh_nwk_task_main+0x162 | osi+116 `_queue_recv(mesh_nwk_mbox, sp+432, -1)`: one item of the mbox item size 184 (esp_mesh_nwk_task_init: create_mbox(.LANCHOR64, 96, 184) -> osi+92 queue_create(96, 184)); writes [432, 616), ends at 616 |
| memset | a0 | 312 | mesh_nwk_task_main+0x152 | memset(sp+304, 0, 56); d = 312 |
| memset | a0 | 180 | mesh_nwk_task_main+0x116 | memset(sp+436, 0, 180): ends at 616; d = 180 |
| memset | a0 | 256 | mesh_nwk_task_main+0x68 | memset(sp+360, 0, 71); d = 256 |
| memset | a0 | 184 | mesh_nwk_task_main+0x4c | memset(sp+432, 0, 184): [432, 616); d = 184 |
