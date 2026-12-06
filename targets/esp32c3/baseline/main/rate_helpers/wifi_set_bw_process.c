/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern int wifi_phy_bw_is_valid(uint32_t, uint32_t, uint32_t);
extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern void _do_wifi_stop(uint8_t);
extern int _do_wifi_start(uint8_t);
extern int wifi_set_bw_nvs(uint32_t, uint32_t);
extern void ieee80211_set_phy_bw(int, int, uint8_t);

int wifi_set_bw_process(void *arg)
{
    const uint8_t *request = arg;
    const uint8_t iface = request[8];
    const uint8_t bw_2g = request[9];
    const uint8_t bw_5g = request[10];
    const uint8_t restart_mask = iface == 0 ? 1 : 2;
    uint32_t nvs_value;
    bool changed_2g = false;
    bool changed_5g = false;
    if (bw_2g != 0) {
        if (wifi_phy_bw_is_valid(iface, bw_2g, 1) == 0)
            return ESP_ERR_INVALID_ARG;
        nvs_value = bw_2g;
        if (bw_2g != (iface == 1 ? g_wifi_nvs->ap_phybw : g_wifi_nvs->sta_phybw)) {
            changed_2g = true;
        } else if (iface == 0 || iface == 1) {
            changed_2g =
                wifi_nvs_compare_cfg_diff(iface == 1 ? 32 : 11, /* "ap.phybw" : "sta.phybw" */
                                          &nvs_value) != 0;
        }
    }
    if (bw_5g != 0) {
        if (wifi_phy_bw_is_valid(iface, bw_5g, 2) == 0)
            return ESP_ERR_INVALID_ARG;
        nvs_value = bw_5g;
        if (bw_5g != (iface == 1 ? g_wifi_nvs->ap_phybw5g : g_wifi_nvs->sta_phybw5g)) {
            changed_5g = true;
        } else if (iface == 0 || iface == 1) {
            changed_5g =
                wifi_nvs_compare_cfg_diff(iface == 1 ? 66 : 65, /* "ap.phybw5g" : "sta.phybw5g" */
                                          &nvs_value) != 0;
        }
    }
    if (changed_2g || changed_5g) {
        _do_wifi_stop(restart_mask);
        if (changed_2g && wifi_set_bw_nvs(iface, bw_2g) == 0)
            ieee80211_set_phy_bw(iface, bw_2g, 1);
        (void)_do_wifi_start(restart_mask);
    }
    return 0;
}
