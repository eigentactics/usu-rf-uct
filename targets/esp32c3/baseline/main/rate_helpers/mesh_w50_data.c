/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
/* File-static RW globals for Wave 50 (libmesh.a part 1, 12 members) */
uint8_t MESH_BCAST_ADDR[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
uint8_t MESH_ZERO_ADDR[6] = {0};
uint8_t csa_bssid[6] __attribute__((aligned(4))) = {0};
uint8_t g_is_mesh_inited = 0;
uint8_t is_block_running = 0;
uint8_t is_mesh_tx_started = 0;
uint8_t is_route_inited = 0;
uint8_t is_rx_running = 0;
uint8_t mesh_ack_state_mbox[12] __attribute__((aligned(4))) = {0};
uint32_t mesh_be_xmit_seqno = 0;
uint8_t mesh_new_wnd_mbox[12] __attribute__((aligned(4))) = {0};
uint32_t mesh_nvs_handle = 0xffffffffu;
uint32_t mesh_nvs_settings = 0;
uint32_t mesh_reassign_xseqno = 0;
uint8_t mesh_route_table[80] __attribute__((aligned(4))) = {0};
uint8_t mesh_rx_mbox[12] __attribute__((aligned(4))) = {0};
uint32_t mesh_rx_task = 0;
uint8_t mesh_tx_mbox[168] __attribute__((aligned(4))) = {0};
uint8_t mesh_tx_task[48] __attribute__((aligned(4))) = {0};
uint32_t mesh_w50_look_for_nwk_count_2 = 0;
uint32_t mesh_w50_mesh_tx_fail_cnt_8 = 0;
uint8_t mesh_w50_option_10[7] __attribute__((aligned(4))) = {0};
uint16_t mesh_w50_parent_last_mac_seqno_2 = 0;
uint32_t mesh_w50_rx_bcn_count_0 = 0;
uint32_t mesh_w50_scan_times_3 = 0;
uint32_t mesh_w50_send_null_cnt_1 = 0;
uint8_t mesh_w50_strid_0[16] __attribute__((aligned(4))) = {0};
uint16_t mesh_w50_value_11 = 0;
uint32_t mesh_xmit_sem = 0;
uint32_t mesh_xreq_seqno = 0;
uint32_t mesh_xseqno = 0;
uint8_t rt_change_timer[20] __attribute__((aligned(4))) = {0};
uint32_t s_extra_toDS_qsize = 0;
uint32_t s_extra_toSelf_qsize = 0;
uint32_t s_mesh_active_duty_cycle = 10u;
uint8_t s_mesh_ext_crypto_config[36] __attribute__((aligned(4))) = {0};
uint8_t s_mesh_group_addr[8] __attribute__((aligned(4))) = {0};
uint8_t s_mesh_ie_crypto_plain_key[65] = "ONE WORLD, ONE DREAM.";
uint32_t s_mesh_io_error = 0;
uint8_t s_mesh_is_awake_duty = 0;
uint32_t s_mesh_next_awake_tbtt = 0;
uint32_t send_block_flush_mbox = 0;
uint8_t send_block_mbox[12] __attribute__((aligned(4))) = {0};
uint32_t send_block_task = 0;
