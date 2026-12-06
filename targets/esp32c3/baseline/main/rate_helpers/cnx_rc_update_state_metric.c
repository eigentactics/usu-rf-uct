/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"

extern void cnx_remove_rc(void *);

void cnx_rc_update_state_metric(uint8_t *rc, int value, int mode)
{
    volatile uint8_t *metric =
        rc + offsetof(struct net80211_node, rc_state_metric);

    if (mode == 1)
        *metric = (uint8_t)((uint32_t)*metric + (uint32_t)value);
    else if (mode == 0)
        *metric = (uint8_t)value;

    if (*metric >= 128u)
        *metric = 0;

    uint32_t current_rc;
    memcpy(&current_rc, NET80211_CNX_BYTES + NET80211_CNX_OFFSET(current_bss),
           sizeof current_rc);

    int is_current = current_rc == (uintptr_t)rc;
    int limit = is_current ? 15 : 10;
    int state = *metric;
    if (state >= 128)
        state -= 256;

    if (state > limit)
        *metric = (uint8_t)limit;
    else if (state == 0 && !is_current)
        cnx_remove_rc(rc);
}
