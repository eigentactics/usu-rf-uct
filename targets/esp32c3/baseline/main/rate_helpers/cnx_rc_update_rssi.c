/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"

extern uint8_t cnx_rc_update_rssi_ic[] __asm__("g_ic");

void cnx_rc_update_rssi(uint8_t *rc, int8_t rssi, int smooth)
{
    int next = rssi;
    rc[offsetof(struct net80211_node, report_rssi)] = (uint8_t)rssi;

    int previous = (int8_t)rc[offsetof(struct net80211_node, rssi)];
    if (previous != 0) {
        if (smooth != 0)
            next = (13 * previous + 3 * next) / 16;

        int old_delta =
            (int8_t)rc[offsetof(struct net80211_node, rssi_delta)];
        int delta = next - previous;
        if (old_delta != 0)
            delta = (6 * delta + 10 * old_delta) / 16;

        rc[offsetof(struct net80211_node, rssi_delta)] = (uint8_t)delta;
    }

    rc[offsetof(struct net80211_node, rssi)] = (uint8_t)next;
    cnx_rc_update_rssi_ic[
        offsetof(struct ieee80211com, reserved_0d0) + 45] =
        (uint8_t)rssi;
}
