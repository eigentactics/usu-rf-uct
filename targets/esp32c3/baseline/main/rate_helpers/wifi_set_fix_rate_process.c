/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "core/wifi_menuconfig.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int ic_set_fix_rate(uint8_t, uint8_t, uint32_t);

/* Request: arg.bytes[0] the interface, [1] enable, arg2 the rate. */
int wifi_set_fix_rate_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t iface = req->arg.bytes[0];

    if (iface > 2)
        return ESP_ERR_INVALID_ARG;

    const uint8_t enabled = req->arg.bytes[1] != 0;
    const uint32_t rate = req->arg2.u32;

    if (enabled) {
        if (rate > 42) {
            wifi_log(1, 2, 1, "invalid rate: %d", (int)rate);
            return ESP_ERR_INVALID_ARG;
        }

        if (g_wifi_menuconfig.ampdu_tx_enable != 0) {
            if (iface == WIFI_IF_STA) {
                const struct net80211_vap *sta = net80211_sta_vap();

                if (sta == NULL || sta->connect_status != 5) {
                    wifi_log(1, 2, 1, "can't set fix rate with tx ampdu enabled: sta not connected");
                    return ESP_ERR_WIFI_NOT_CONNECT;
                }
            } else if (iface == WIFI_IF_AP) {
                const struct net80211_vap *ap = net80211_ap_vap();

                if (ap == NULL || (ap->started & NET80211_VAP_AP_STARTED) == 0) {
                    wifi_log(1, 2, 1, "can't set fix rate with tx ampdu enabled: ap not started");
                    return ESP_ERR_WIFI_NOT_STARTED;
                }
            }
        }
    }

    return ic_set_fix_rate(iface, enabled, rate);
}
