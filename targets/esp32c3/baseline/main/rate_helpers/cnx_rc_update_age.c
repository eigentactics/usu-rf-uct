/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/node.h"

void cnx_rc_update_age(uint8_t *rc, uint8_t age, int mode)
{
    if (mode == 0)
        rc[offsetof(struct net80211_node, rc_age)] = age;
    else if (mode == 1)
        rc[offsetof(struct net80211_node, rc_age)] = (uint8_t)(
            rc[offsetof(struct net80211_node, rc_age)] + age);
}
