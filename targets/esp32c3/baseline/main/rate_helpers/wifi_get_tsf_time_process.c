/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern int esp_wifi_get_mode(uint32_t *);
extern uint64_t hal_get_tsf_time(uint32_t);

/* arg.u8 is the wifi_interface_t, arg3 the int64_t output. */
int wifi_get_tsf_time_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    uint8_t *out = req->arg3.ptr;

    if (out == NULL)
        return ESP_ERR_INVALID_ARG;

    uint8_t iface = req->arg.u8;
    uint32_t mode = 0;
    if (esp_wifi_get_mode(&mode) != 0 || mode < 1 || mode > 3)
        return -1;

    uint32_t tsf_index;
    if (iface == 0) { /* WIFI_IF_STA */
        const struct net80211_vap *sta = net80211_sta_vap();
        if (sta == NULL)
            return -1;

        const uint8_t *bss = (const uint8_t *)sta->bss;
        if (bss == NULL || bss[758] == 0)
            return -1;

        tsf_index = 0;
    } else {
        if (iface == 1 && g_ic.ap_vif == NULL) /* WIFI_IF_AP */
            return -1;

        tsf_index = 1;
    }

    uint64_t tsf = hal_get_tsf_time(tsf_index);
    uint32_t low = (uint32_t)tsf;
    uint32_t high = (uint32_t)(tsf >> 32);
    memcpy(out, &low, sizeof low);
    memcpy(out + 4, &high, sizeof high);
    return 0;
}
