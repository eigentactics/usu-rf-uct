/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"

struct net80211_cnx_mgr g_cnxMgr __attribute__((aligned(8))) = {0};
uint8_t ap_no_lr = 0;
uint8_t cnx_csa_timer[20] __attribute__((aligned(4))) = {0};
uint8_t g_authmode_incompatible = 0;
uint8_t g_authmode_threshold_failure = 0;
void *g_cnx_probe_rc_list_cb = 0;
uint8_t g_in_blacklist_flag = 0;
uint8_t g_in_blacklist_scanned_again = 0;
uint8_t g_rssi_threshold_failure = 0;
/* Retail wl_cnx.o defines this flag with DRAM_ATTR: initialized PROGBITS in input
   section .dram1.2 (output .dram0.data), not .bss. Keep retail's section name. */
uint8_t g_sta_connected_flag __attribute__((section(".dram1.2"))) = 0;
uint8_t is_connected_sync = 0;
void *s_csa_timer_bss = 0;
uint16_t s_sta_last_start_txseq = 0;
uint8_t sta_con_timer[20] __attribute__((aligned(4))) = {0};
uint8_t join_deny_flag = 4;
