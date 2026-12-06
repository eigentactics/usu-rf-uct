/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"

extern uint8_t *chm_get_chan_info(uint8_t);

void *cnx_get_next_rc(void)
{
    for (;;) {
        uint8_t next = g_cnxMgr.rc_next;
        if (next >= g_cnxMgr.rc_count)
            return (void *)0;

        uint8_t *rc;
        memcpy(&rc, &g_cnxMgr.rc[next], sizeof rc);
        g_cnxMgr.rc_next = (uint8_t)(next + 1u);

        uint8_t *chan = chm_get_chan_info(
            rc[offsetof(struct net80211_node, chan)]);
        uint32_t flags;
        memcpy(&flags, chan + 8, sizeof flags);
        if ((flags & 0x200u) == 0)
            return rc;
    }
}
