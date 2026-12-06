/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern uint8_t wifi_get_negotiated_bw_ic[] __asm__("g_ic");
extern uint8_t *wifi_get_negotiated_bw_nvs __asm__("g_wifi_nvs");

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

int esp_wifi_get_negotiated_bw_local(void *arg)
{
    const uint8_t *args = arg;
    uint8_t *out = load_ptr(
        args + offsetof(struct wifi_negotiated_bandwidth_args, bandwidth));
    uint32_t iface = load_u32(
        args + offsetof(struct wifi_negotiated_bandwidth_args, interface));

    if (out == NULL || iface > 2)
        return 258;

    uint8_t index =
        args[offsetof(struct wifi_negotiated_bandwidth_args, station_index)];
    if (index == 0)
        return 258;

    const uint8_t *nvs = wifi_get_negotiated_bw_nvs;
    if (index > nvs[offsetof(struct wifi_nvs, ap_max_conn)])
        return 258;

    uint8_t mode = nvs[offsetof(struct wifi_nvs, opmode)];
    const uint8_t *node;

    if (iface == 0) {
        if ((mode & 0xfd) != 1)
            return 258;

        const uint8_t *sta = load_ptr(
            wifi_get_negotiated_bw_ic + offsetof(struct ieee80211com, sta_vif));
        if (sta == NULL)
            return 0x3002;

        node = load_ptr(sta + offsetof(struct net80211_vap, bss));
        if (node == NULL)
            return 0x300f;
    } else {
        if (iface != 1 || (uint32_t)mode - 2u > 1u)
            return 258;

        const uint8_t *ap = load_ptr(
            wifi_get_negotiated_bw_ic + offsetof(struct ieee80211com, ap_vif));
        if (ap == NULL)
            return 0x3002;

        /* Retail's split VAP table: slots 0..10 at +0xec, 11..15 at +0x230. */
        size_t offset = index <= 10
                      ? 4u * (index + 56u) + 12u
                      : 4u * (index + 129u);
        node = load_ptr(ap + offset);
        if (node == NULL ||
            load_u16(node + offsetof(struct net80211_node, associd)) == 0)
            return 0x300f;
    }

    uint8_t channel = node[offsetof(struct net80211_node, chan)];
    uint8_t secondary = node[offsetof(struct net80211_node, chan) + 1];

    if (secondary == 0) {
        *out = 1;
    } else if (secondary == 1) {
        if ((uint8_t)(channel - 1) <= 8)
            *out = 2;
    } else if (secondary == 2) {
        if ((uint8_t)(channel - 5) <= 8)
            *out = 2;
    }

    return 0;
}
