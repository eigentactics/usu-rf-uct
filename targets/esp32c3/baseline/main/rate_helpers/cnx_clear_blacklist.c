/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);

static uint8_t *load_pointer(const uint8_t *address)
{
    uint8_t *value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

static void store_pointer(uint8_t *address, uint8_t *value)
{
    __builtin_memcpy(address, &value, sizeof value);
}

void cnx_clear_blacklist(void)
{
    uint8_t *const head = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(blacklist);
    uint8_t *const blacklist_count =
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(blacklist_count);
    void *(*volatile clear_bytes)(void *, int, size_t) = memset;
    uint8_t *node;

    wifi_log(1, 4, 4, "clear blacklist");

    while ((node = load_pointer(head)) != NULL) {
        store_pointer(
            head,
            load_pointer(node +
                         offsetof(struct net80211_blacklist_entry, next)));

        void *cleared =
            clear_bytes(node, 0, sizeof(struct net80211_blacklist_entry));
        void (*release)(void *) = g_osi_funcs_p->_free;
        release(cleared);

        uint8_t count = *blacklist_count;
        if (count != 0)
            *blacklist_count = (uint8_t)(count - 1);
    }

    unsigned int count = NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)];
    store_pointer(head, NULL);

    for (unsigned int i = 0; i < count; ++i) {
        uint8_t *entry = load_pointer(
            NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc) + 4u * i);
        if (entry != NULL)
            entry[offsetof(struct net80211_node, rc_skip)] = 0;
    }
}
