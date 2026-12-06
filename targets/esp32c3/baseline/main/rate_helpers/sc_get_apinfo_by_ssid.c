/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>

#include "smartconfig/ap_list.h"

/* The scan-list node whose SSID equals ssid, or NULL. */
struct sc_ap_node *sc_get_apinfo_by_ssid(const char *ssid)
{
    for (struct sc_ap_node *node = pAPListHead->next; node != NULL; node = node->next) {
        if (strcmp(node->ssid, ssid) == 0)
            return node;
    }
    return NULL;
}
