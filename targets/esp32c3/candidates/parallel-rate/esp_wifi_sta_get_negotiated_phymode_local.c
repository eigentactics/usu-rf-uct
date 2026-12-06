/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "../../baseline/main/rate_helpers/net80211/ic.h"
#include "../../baseline/main/rate_helpers/net80211/node.h"
#include "../../baseline/main/rate_helpers/net80211/vap.h"
#include "../../baseline/main/rate_helpers/net80211/wifi_defs.h"

static const uint8_t *load_pointer(const uint8_t *address)
{
    uint32_t raw;
    memcpy(&raw, address, sizeof raw);
    return (const uint8_t *)(uintptr_t)raw;
}

int esp_wifi_sta_get_negotiated_phymode_local(uint32_t *out)
{
    const uint8_t *sta = load_pointer(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    if (sta == NULL)
        return 0x3002;

    const uint8_t *peer = load_pointer(
        sta + offsetof(struct net80211_vap, bss));
    if (peer == NULL)
        return 0x300f;

    const uint8_t mode = peer[offsetof(struct net80211_node, phy_mode)];
    switch (mode) {
    case NET80211_PHY_11B:
    case NET80211_PHY_11BG:
        *out = mode;
        break;

    case NET80211_PHY_11BGN: {
        const uint8_t selector =
            peer[offsetof(struct net80211_node, chan[1])];
        uint32_t result = WIFI_PHY_MODE_HT20;

        if (selector == WIFI_SECOND_CHAN_ABOVE) {
            if ((uint8_t)(peer[offsetof(struct net80211_node, chan[0])] - 1) <= 8)
                result = WIFI_PHY_MODE_HT40;
        } else if (selector == WIFI_SECOND_CHAN_BELOW) {
            if ((uint8_t)(peer[offsetof(struct net80211_node, chan[0])] - 5) <= 8)
                result = WIFI_PHY_MODE_HT40;
        }

        *out = result;
        break;
    }

    case NET80211_PHY_LR:
        *out = WIFI_PHY_MODE_LR;
        break;

    default:
        break;
    }

    return 0;
}
