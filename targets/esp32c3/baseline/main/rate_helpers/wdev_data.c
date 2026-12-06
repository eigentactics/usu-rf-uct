/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

/* Reconstructed data/bss objects for libpp.a(wdev.o) */
uint32_t BcnInterval = 0x00019000u;
uint32_t BcnSendTick = 0u;
struct wdev_ctrl wDevCtrl = {
    .rssi_offset = 0x60u,
    .noise_floor = 0x17u,
    .promis_filter = WDEV_PROMIS_FILTER_MGMT | WDEV_PROMIS_FILTER_DATA,
};
struct wdev_mac_sleep wDevMacSleep;
struct wdev_rx_record s_record_list[WDEV_RX_RECORD_NUM];
void *g_wdev_csi_rx_ctx = 0;
void *g_wdev_csi_rx = 0;
void *g_wdev_set_t1t4_cb = 0;
void *g_wdev_record_t2t3_cb = 0;
void *g_wdev_record_t1t4_cb = 0;
uint32_t g_wdev_last_desc_reset = 0u;
