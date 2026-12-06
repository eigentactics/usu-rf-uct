/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"

static uint32_t rc_load_word(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void rc_store_word(uint8_t *p, uint32_t word)
{
    p[0] = (uint8_t)word;
    p[1] = (uint8_t)(word >> 8);
    p[2] = (uint8_t)(word >> 16);
    p[3] = (uint8_t)(word >> 24);
}

int cnx_add_rc(uint8_t *rc)
{
    const unsigned count = NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)];
    if (count > 3)
        return -1;

    uint8_t *const slots = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc);
    unsigned pos = count;

    if (count >= 2) {
        const uint8_t key = rc[offsetof(struct net80211_node, chan)];

        for (unsigned i = 0; i < count; ++i) {
            const uint8_t *entry =
                (const uint8_t *)(uintptr_t)rc_load_word(slots + 4u * i);
            if (entry[offsetof(struct net80211_node, chan)] == key) {
                pos = i + 1;
                break;
            }
        }

        for (unsigned i = count; i > pos; --i)
            rc_store_word(slots + 4u * i,
                          rc_load_word(slots + 4u * (i - 1)));
    }

    rc_store_word(slots + 4u * pos, (uint32_t)(uintptr_t)rc);
    NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)] = (uint8_t)(count + 1);
    return 0;
}
