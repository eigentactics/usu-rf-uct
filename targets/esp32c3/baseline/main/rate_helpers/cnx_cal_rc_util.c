/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"

int cnx_cal_rc_util(uint8_t *rc)
{
    const unsigned int flags = g_cnxMgr.rc_metric_flags;
    const int8_t *signed_rc = (const int8_t *)rc;
    int util = 0;

    if (flags & 1u) {
        util = signed_rc[offsetof(struct net80211_node, rc_state_metric)];
        if (flags & 2u)
            util *= signed_rc[offsetof(struct net80211_node, rssi)];
    } else if (flags & 2u) {
        util = signed_rc[offsetof(struct net80211_node, rssi)];
    }

    if ((flags & 4u) && util != 0 &&
        rc[offsetof(struct net80211_node, rssi_delta)] != 0)
        util += 2;

    if ((flags & 8u) &&
        rc[offsetof(struct net80211_node, reserved_0a8) + 2] != 0)
        util *= 2;

    return util;
}
