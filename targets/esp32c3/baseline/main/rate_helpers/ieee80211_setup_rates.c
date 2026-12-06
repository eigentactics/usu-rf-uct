/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"
#include "net80211/vap.h"

extern int ieee80211_is_support_rate(const uint8_t *, const uint8_t *,
                                     uint8_t);

/*
 * Build the node's rate set from the interface rates that the peer's
 * Supported Rates / Extended Supported Rates elements also list, and record
 * the 11b/11g maxima for ieee80211_set_max_rate().
 */
int ieee80211_setup_rates(struct net80211_node *node, const uint8_t *rates,
                         const uint8_t *extended_rates)
{
    /* rate_count, rates[12] and the three bytes after them. */
    enum { RATESET_CLEAR_SIZE = 16 };

    const struct net80211_vap *vap;
    uint8_t count_b = 0;
    uint8_t count_g = 0;
    uint8_t max_b = 0;
    uint8_t max_g = 0;

    memcpy(&vap, &node->vap, sizeof vap);
    memset(&node->rate_count, 0, RATESET_CLEAR_SIZE);

    for (unsigned int i = 0; i < vap->rate_count; ++i) {
        uint8_t rate = vap->rates[i];

        if (ieee80211_is_support_rate(rates, extended_rates, rate) == 0)
            continue;

        uint8_t old_count = node->rate_count;
        uint8_t new_count = (uint8_t)(old_count + 1u);
        node->rate_count = new_count;
        node->rates[old_count] = rate;

        /* The classification re-reads the byte at the updated count offset. */
        uint8_t selected = (&node->rate_count)[new_count];
        /* Basic rates (bit 7) feed the b candidate, the others g. */
        if ((selected & 0x80u) != 0) {
            uint8_t value = (uint8_t)(selected & 0x7fu);
            if (value > max_b)
                max_b = value;
            count_b = (uint8_t)(count_b + 1u);
        } else {
            if (selected > max_g)
                max_g = selected;
            count_g = (uint8_t)(count_g + 1u);
        }
    }

    node->max_b = max_b;
    node->max_g = max_g;
    if (count_b != 4)
        node->sig_b = 1;
    if (count_g == 1 || max_g != 108)
        node->sig_g = 1;

    return 0;
}
