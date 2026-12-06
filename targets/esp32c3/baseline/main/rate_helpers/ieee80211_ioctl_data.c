/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern int wifi_ioctl_ht2040_set(void *);
extern int wifi_ioctl_ht2040_get(void *);

uint8_t g_mac_sleep_en = 0;
uint8_t g_mesh_root_conflicts_allowed = 1;
uint8_t g_rmac_scan_saved = 0;
uint8_t g_rmac_scan_saved_mac[6] __attribute__((aligned(4))) = {0};
struct wifi_menuconfig g_wifi_menuconfig = {0};
void *mac_list_lock = 0;
uint32_t map_assoc_expire = 10;
void *s_wifi_task_hdl = 0;

struct ioctl_entry {
    uint32_t cmd;
    int (*fn)(void *);
};

struct ioctl_entry s_ioctl_table[3] = {
    {1, wifi_ioctl_ht2040_set},
    {2, wifi_ioctl_ht2040_get},
    {3, 0},
};

/* Static-in-TU globals shared across split function C files */
void *g_rmac_original_scan_cb = 0;
uint8_t mesh_router_bssid[6] __attribute__((aligned(4))) = {0};
uint8_t s_rmac_was_enabled = 0;
uint8_t s_wpa2_start = 0;
uint8_t s_wps_start = 0;
uint8_t overwrite_save_ap_id_0 = 0;
