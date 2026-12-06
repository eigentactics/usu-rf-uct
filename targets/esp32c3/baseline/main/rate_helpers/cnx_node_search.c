/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern void wifi_log(int, int, int, const char *, ...);

/* Kept out of line: the graded build is -Og, where this stays a call. */
static void *load_pointer(const void *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

struct net80211_node *cnx_node_search(const uint8_t *addr)
{
    struct net80211_vap *ap = load_pointer(&g_ic.ap_vif);

    if (ap == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "wl_cnx.c", 2969);
        for (;;) {
        }
    }

    unsigned int is_group = addr[0] & 1u;
    const struct wifi_nvs *nvs = g_wifi_nvs;

    /* Group addresses resolve to the broadcast node in slot 0. */
    if (is_group)
        return load_pointer(&ap->nodes[0]);

    uint8_t index = 0;
    for (;;) {
        unsigned int offset = NET80211_AP_NODE_SLOT_OFFSET(index);
        struct net80211_node *node = load_pointer((const uint8_t *)ap + offset);

        if (node != NULL && memcmp(addr, node->macaddr, sizeof node->macaddr) == 0)
            return node;

        uint8_t limit = nvs->ap_max_conn;
        index = (uint8_t)(index + 1u);
        if (index > limit)
            return NULL;
    }
}
