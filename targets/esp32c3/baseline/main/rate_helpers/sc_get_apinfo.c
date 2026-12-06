/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>

#include "smartconfig/ap_list.h"

/* The scan-list node whose BSSID matches, or NULL. */
struct sc_ap_node *sc_get_apinfo(const uint8_t *bssid)
{
    for (struct sc_ap_node *node = pAPListHead->next; node != NULL; node = node->next) {
        if (memcmp(bssid, node->bssid, sizeof(node->bssid)) == 0)
            return node;
    }
    return NULL;
}
