/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"

extern void wifi_log(int, uint32_t, int, const char *, ...);

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

int ieee80211_setup_htrates(uint8_t *node, const uint8_t *element)
{
    const uint8_t *controller = 0;

    if (node != 0) {
        /* The controller pointer is stored at offset zero in the node. */
        unsigned char *repr = (unsigned char *)&controller;
        for (size_t i = 0; i < sizeof controller; ++i)
            repr[i] = NODE_ADDR(node, vap)[i];
    }

    if (controller == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 2586);
        for (;;) {
        }
    }

    unsigned streams = *VAP_ADDR(controller, tx_streams);
    unsigned max_extended_mcs = 0;

    /* Bit 23 of the little-endian controller flags word at offset 332. */
    if ((VAP_ADDR(controller, htcaps)[2] & 0x80u) != 0) {
        if (streams <= 2)
            max_extended_mcs = 38;
        else if (streams == 3)
            max_extended_mcs = 52;
        else
            max_extended_mcs = 76;
    }

    uint8_t *rates = NODE_ADDR(node, ht_rate_count);
    memset(rates, 0, 128);

    if (element == 0)
        return 0;

    if (element[0] == 221)
        element += 4;

    for (unsigned mcs = 0; mcs < 127; ++mcs) {
        if ((element[5 + mcs / 8] & (1u << (mcs % 8))) == 0)
            continue;

        unsigned count = rates[0];
        if (count == 127)
            break;

        if (mcs < 32) {
            if (mcs >= 8 * streams)
                continue;
        } else if (mcs == 32) {
            /* Bit 24 of the flags word, read again after clearing rates. */
            if ((VAP_ADDR(controller, htcaps)[3] & 1u) == 0)
                continue;
        } else if (mcs > max_extended_mcs) {
            continue;
        }

        rates[0] = (uint8_t)(count + 1);
        rates[1 + count] = (uint8_t)mcs;
    }

    return 0;
}

#undef VAP_ADDR
#undef NODE_ADDR
