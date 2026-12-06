/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern uint8_t wifi_ap_get_sta_aid_ic[] __asm__("g_ic");
extern uint8_t *wifi_ap_get_sta_aid_nvs __asm__("g_wifi_nvs");

static void *load_pointer(const void *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

int esp_wifi_ap_get_sta_aid_local(void *arg)
{
    const uint8_t *nvs = wifi_ap_get_sta_aid_nvs;
    uint8_t mode = nvs[offsetof(struct wifi_nvs, opmode)];

    if (mode != 2 && mode != 3)
        return 0x3005;

    const uint8_t *ap = load_pointer(
        wifi_ap_get_sta_aid_ic + offsetof(struct ieee80211com, ap_vif));
    if (ap == NULL)
        return 0x3007;

    unsigned limit = nvs[offsetof(struct wifi_nvs, ap_max_conn)];
    const unsigned char *request = arg;

    for (uint8_t aid = 1; aid <= limit; ++aid) {
        unsigned offset = aid <= 10 ? 4u * (aid + 56u) + 12u
                                    : 4u * (aid + 129u);
        const uint8_t *sta = load_pointer(ap + offset);
        if (sta == NULL)
            continue;

        uint16_t association;
        memcpy(&association, sta + offsetof(struct net80211_node, associd),
               sizeof association);
        if (association == 0)
            continue;

        if (memcmp(load_pointer(
                       request + offsetof(struct wifi_ap_get_sta_aid_args, mac)),
                   sta + offsetof(struct net80211_node, macaddr),
                   sizeof(((struct net80211_node *)0)->macaddr)) == 0) {
            uint16_t *out = load_pointer(
                request + offsetof(struct wifi_ap_get_sta_aid_args, aid));
            *out = aid;
            return 0;
        }
    }

    return 0x105;
}
