/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/action.h"
#include "net80211/frame.h"
#include "net80211/node.h"

/*
 * Sanity-check an Action frame body [body, end) before dispatch. Vendor and
 * Public actions pass unchecked; the others must come from the node's own
 * address and be long enough for their action field. Returns 0 or -1.
 */
int ieee80211_parse_action(const struct net80211_node *node,
                          const struct net80211_frame *wh,
                          const uint8_t *body, const uint8_t *end)
{
    const uint32_t len = (uint32_t)((uintptr_t)end - (uintptr_t)body);
    uint8_t category;

    if (len <= 1)
        return -1;

    category = body[0];
    if (category == IEEE80211_ACTION_CAT_VENDOR ||
        category == IEEE80211_ACTION_CAT_PUBLIC)
        return 0;

    if (node != 0 && memcmp(wh->addr2, node->macaddr,
                            sizeof node->macaddr) != 0)
        return -1;

    switch (category) {
    case IEEE80211_ACTION_CAT_BLOCK_ACK:
        switch (body[1]) {
        case IEEE80211_ACTION_BA_ADDBA_REQUEST:
        case IEEE80211_ACTION_BA_ADDBA_RESPONSE:
            return len < 9 ? -1 : 0;
        case IEEE80211_ACTION_BA_DELBA:
            return len < 6 ? -1 : 0;
        default:
            return 0;
        }
    case IEEE80211_ACTION_CAT_HT:
        return body[1] <= 1 && len == 2 ? -1 : 0;
    case IEEE80211_ACTION_CAT_SA_QUERY:
        return body[1] <= IEEE80211_ACTION_SA_QUERY_RESPONSE && len < 4 ? -1 : 0;
    default:
        return 0;
    }
}
