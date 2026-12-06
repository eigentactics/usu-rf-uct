/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "net80211/timer.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int ieee80211_timer_do_process(struct net80211_timer_msg *msg)
{
    if (msg == NULL) {
        wifi_log(1u, 0x10000u, 2u, "timer e\n");
        return 0;
    }

    const uint8_t id = msg->type;
    size_t index = id;

    /* The table is indexed by ID, but the retail code falls back to a search. */
    if (index >= NET80211_TIMER_INFO_COUNT || g_timer_info[index].id != id) {
        for (index = 0; index < NET80211_TIMER_INFO_COUNT; ++index) {
            if (g_timer_info[index].id == id)
                break;
        }
    }

    const int found = index < NET80211_TIMER_INFO_COUNT;
    if (found) {
        net80211_timer_handler_t handler = g_timer_info[index].handler;
        if (handler != NULL)
            (void)handler(msg);
    } else {
        wifi_log(1u, 0x10000u, 2u, "no timer handle\n");
    }

    g_osi_funcs_p->_free(msg);
    return found;
}
