/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"

void ieee80211_parse_obss_scan_param(struct net80211_node *node,
                                    const uint8_t *ie)
{
    if (node != NULL && ie != NULL)
        memcpy(node->obss_scan_params, ie, sizeof node->obss_scan_params);
}
