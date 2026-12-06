/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *cnx_node_search(const uint8_t *);

int ieee80211_set_gtk(const uint8_t *addr, uint8_t gtk)
{
    if (addr == 0) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_supplicant.c", 428);
        for (;;) {
        }
    }

    uint8_t *node = cnx_node_search(addr);
    if (node == 0)
        return 0;

    node[offsetof(struct net80211_node, gtk_index)] = gtk;
    return 1;
}
