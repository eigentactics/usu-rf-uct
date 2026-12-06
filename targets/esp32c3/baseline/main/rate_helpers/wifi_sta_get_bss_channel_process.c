/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

extern struct net80211_node *cnx_rc_search(uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Request: arg2 the uint8_t channel output, arg3 the BSSID to look up. */
int wifi_sta_get_bss_channel_process(uint8_t *arg)
{
    const struct wifi_ioctl_req *req = (const struct wifi_ioctl_req *)arg;
    uint8_t *out = req->arg2.ptr;
    if (out == NULL)
        return ESP_ERR_INVALID_ARG;
    uint8_t *bssid = req->arg3.ptr;
    if (bssid == NULL)
        return ESP_ERR_INVALID_ARG;
    if (g_ic.sta_vif == NULL) {
        *out = 0;
        return 0;
    }
    struct net80211_node *entry = cnx_rc_search(bssid);
    if (entry == 0) {
        wifi_log(1u, 64u, 4u, "AP bss not found in rc list");
        *out = 0;
    } else {
        *out = entry->chan[0];
    }
    return 0;
}
