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

extern uint8_t wifi_get_negotiated_channel_ic[] __asm__("g_ic");
extern uint8_t *wifi_get_negotiated_channel_nvs __asm__("g_wifi_nvs");

static uint8_t *load_pointer(const void *address)
{
    uint8_t *value;
    memcpy(&value, address, sizeof value);
    return value;
}

int esp_wifi_get_negotiated_channel_local(void *arg)
{
    const uint8_t *request = arg;
    uint32_t selector;
    memcpy(&selector,
           request + offsetof(struct wifi_negotiated_channel_args, interface),
           sizeof selector);
    if (selector > 2)
        return 258;

    unsigned channel =
        request[offsetof(struct wifi_negotiated_channel_args, station_index)];
    if (channel == 0)
        return 258;

    const uint8_t *nvs = wifi_get_negotiated_channel_nvs;
    if (channel > nvs[offsetof(struct wifi_nvs, ap_max_conn)])
        return 258;

    uint8_t *first = load_pointer(
        request + offsetof(struct wifi_negotiated_channel_args, primary));
    uint8_t *second = load_pointer(
        request + offsetof(struct wifi_negotiated_channel_args, secondary));
    unsigned mode = nvs[offsetof(struct wifi_nvs, opmode)];
    uint8_t *node;

    if (selector == 0) {
        if ((mode & 0xfdu) != 1u)
            return 258;

        const uint8_t *sta = load_pointer(
            wifi_get_negotiated_channel_ic +
            offsetof(struct ieee80211com, sta_vif));
        if (sta == NULL)
            return 0x3002;

        node = load_pointer(sta + offsetof(struct net80211_vap, bss));
        if (node == NULL)
            return 0x300f;

        *first = node[offsetof(struct net80211_node, chan)];
        node = load_pointer(sta + offsetof(struct net80211_vap, bss));
    } else {
        if (selector != 1 || mode - 2u > 1u)
            return 258;

        const uint8_t *ap = load_pointer(
            wifi_get_negotiated_channel_ic +
            offsetof(struct ieee80211com, ap_vif));
        if (ap == NULL)
            return 0x3002;

        /* Retail's split VAP table: slots 0..10 at +0xec, 11..15 at +0x230. */
        unsigned offset = channel <= 10
            ? 12u + 4u * (channel + 56u)
            : 4u * (channel + 129u);
        node = load_pointer(ap + offset);
        if (node == NULL)
            return 0x300f;

        uint16_t association;
        memcpy(&association, node + offsetof(struct net80211_node, associd),
               sizeof association);
        if (association == 0)
            return 0x300f;

        *first = node[offsetof(struct net80211_node, chan)];
    }

    *second = node[offsetof(struct net80211_node, chan) + 1];
    return 0;
}
