/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"
#include "net80211/vap.h"

/*
 * Record the peer's LR rate element: its ID, then every rate that also
 * appears in the interface's LR rate set (vap->lr_rates).
 */
int ieee80211_setup_lr_rates(struct net80211_node *node, const uint8_t *element)
{
    const struct net80211_vap *vap;
    uint8_t id;

    if (element == NULL)
        return -1;

    node->lr_rates_id = 0;
    node->lr_rate_count = 0;
    node->lr_rates[0] = 0;
    node->lr_rates[1] = 0;

    id = element[0];
    memcpy(&vap, &node->vap, sizeof vap);
    node->lr_rates_id = id;

    /* Re-read both counts: appending a match can affect aliased data. */
    for (unsigned i = 0; i < vap->lr_rate_count; ++i) {
        for (unsigned j = 0; j < element[1]; ++j) {
            uint8_t expected = vap->lr_rates[i];
            uint8_t rate = element[2 + j];

            if (rate == expected) {
                unsigned count = node->lr_rate_count;
                node->lr_rate_count = (uint8_t)(count + 1);
                node->lr_rates[count] = rate;
            }
        }
    }

    return 0;
}
