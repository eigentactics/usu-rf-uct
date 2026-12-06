/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern void _do_wifi_stop(uint8_t);
extern int _do_wifi_start(uint8_t);
extern int ieee80211_set_phy_mode(uint8_t, int, uint8_t, uint8_t);

/*
 * esp_wifi_set_protocol() packs the request as arg.bytes[0] = interface,
 * [1] = internal protocol mode, [2] = low-rate option.
 */
int wifi_set_protocol_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t iface = req->arg.bytes[0];
    const uint8_t protocol = req->arg.bytes[1];

    if (protocol == 0)
        return 0;
    if (protocol > 4)
        return ESP_ERR_INVALID_ARG;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    const uint8_t mode = nvs->opmode;

    if (iface == WIFI_IF_AP) {
        if ((uint32_t)mode - 2u > 1u) /* not AP or APSTA */
            return ESP_ERR_INVALID_ARG;
    } else if (iface != WIFI_IF_STA || (mode & 0xfdu) != 1u) { /* not STA or APSTA */
        return ESP_ERR_INVALID_ARG;
    }

    const uint8_t option = req->arg.bytes[2];
    uint32_t protocol_cfg = protocol;
    uint8_t option_cfg = option;

    if (iface == WIFI_IF_AP) {
        if (protocol == nvs->ap_phym && option == nvs->ap_lowrate &&
            wifi_nvs_compare_cfg_diff(31, &protocol_cfg) == 0 && /* "ap.phym" */
            wifi_nvs_compare_cfg_diff(72, &option_cfg) == 0)     /* "ap.lowrate" */
            return 0;
    } else {
        if (protocol == nvs->sta_phym && option == nvs->sta_lowrate &&
            wifi_nvs_compare_cfg_diff(10, &protocol_cfg) == 0 && /* "sta.phym" */
            wifi_nvs_compare_cfg_diff(71, &option_cfg) == 0)     /* "sta.lowrate" */
            return 0;
    }

    const uint8_t mask = (uint8_t)(iface + 1);
    _do_wifi_stop(mask);
    const int result = ieee80211_set_phy_mode(iface, 1, protocol, option);
    (void)_do_wifi_start(mask);
    return result != 0;
}
