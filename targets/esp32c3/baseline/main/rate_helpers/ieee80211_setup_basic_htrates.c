/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/node.h"

extern void wifi_log(int, uint32_t, int, const char *, ...);

void ieee80211_setup_basic_htrates(uint8_t *rates, const uint8_t *ie)
{
    if (rates == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 2641);
        for (;;) {
        }
    }

    const unsigned int element_id = ie[0];
    if (element_id == 221)
        ie += 4;

    const unsigned int count =
        rates[offsetof(struct net80211_node, ht_rate_count)];
    if (count == 0) {
        wifi_log(1, 32, 2, "mcs set is empty!", (int)element_id);
        return;
    }

    const uint8_t *basic_mcs = ie + 8;
    uint8_t *entries = rates + offsetof(struct net80211_node, ht_rates);

    for (unsigned int mcs = 0; mcs < 127; ++mcs) {
        if ((basic_mcs[mcs / 8] & (1u << (mcs % 8))) == 0)
            continue;

        for (unsigned int i = 0; i < count; ++i) {
            const uint8_t rate = entries[i];
            if ((rate & 0x7fu) == mcs)
                entries[i] = (uint8_t)(rate | 0x80u);
        }
    }
}
