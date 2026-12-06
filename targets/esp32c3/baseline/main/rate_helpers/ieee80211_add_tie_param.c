/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/frame.h"
#include "net80211/node.h"
#include "pp/mac_regs.h"

/* The association comeback time (TUs) of a refused association: 1500,
   less the time an SA Query on the node has been running (us >> 10). */
uint8_t *ieee80211_add_tie_param(uint8_t *out, uint8_t *state)
{
    uint32_t timeout = 1500u;

    if (state[offsetof(struct net80211_node, sa_query_pending)] != 0) {
        uint32_t now = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
        uint32_t start;
        memcpy(&start, state + offsetof(struct net80211_node, sa_query_started_at), sizeof start);

        uint32_t elapsed = (now - start) >> 10;
        timeout = elapsed > 1500u ? 100u : 1500u - elapsed;
    }

    out[0] = IEEE80211_ELEMID_TIMEOUT;
    out[1] = IEEE80211_TIE_LEN - 2;
    out[2] = IEEE80211_TIE_ASSOC_COMEBACK;
    out[3] = (uint8_t)timeout;
    out[4] = (uint8_t)(timeout >> 8);
    out[5] = (uint8_t)(timeout >> 16);
    out[6] = (uint8_t)(timeout >> 24);

    return out + IEEE80211_TIE_LEN;
}
