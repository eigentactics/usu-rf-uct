/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

extern uint8_t ieee80211_wme_standard_ac_to_esp_ac(uint8_t);

int ieee80211_parse_wmeparams(struct net80211_node *node, const uint8_t *ie)
{
    if (ie[1] <= 23u)
        return -1;

    const uint8_t qos_info = ie[8];
    const uint8_t count = qos_info & 0x0fu;

    if (node->wme_params_valid != 0 && node->wme_param_count == count)
        return 0;

    node->wme_params_valid = 1;
    node->wme_param_count = count;
    node->wme_uapsd = qos_info >> 7;

    for (uint8_t ac = 0; ac < 4; ++ac) {
        const uint8_t mapped_ac = ieee80211_wme_standard_ac_to_esp_ac(ac);
        const uint8_t *src = ie + 10u + 4u * ac;
        uint8_t *dst_bytes = (uint8_t *)node +
            offsetof(struct net80211_node, wme_ac_params) +
            sizeof(struct net80211_wme_ac_params) * mapped_ac;
        struct net80211_wme_ac_params *dst = (void *)dst_bytes;

        dst->acm = (src[0] >> 4) & 1u;
        dst->aifsn = src[0] & 0x0fu;
        dst->cw_min = src[1] & 0x0fu;
        dst->cw_max = src[1] >> 4;
        dst->txop_limit = src[2];
    }

    return 1;
}
