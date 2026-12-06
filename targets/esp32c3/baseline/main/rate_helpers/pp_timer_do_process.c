/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/osi_funcs.h"
#include "pp/timer.h"

extern void wifi_log(int, int, int, const char *, ...);

/* Run the handler for one posted timer event, then free it. */
int pp_timer_do_process(struct pp_timer_event *event)
{
    if (event == NULL) {
        wifi_log(6, 0x800, 2, "timer e\n");
        return 0;
    }

    const unsigned int id = (uint8_t)event->id;
    unsigned int index = id;

    /* The table is indexed by ID; search it only if that slot disagrees. */
    if ((uint8_t)g_pp_timer_info[index].id != id) {
        for (index = 0; index < PP_TIMER_COUNT; ++index) {
            if ((uint8_t)g_pp_timer_info[index].id == id)
                break;
        }
    }

    const int handled = index < PP_TIMER_COUNT;
    if (handled) {
        if (g_pp_timer_info[index].handler != NULL)
            (void)g_pp_timer_info[index].handler(event);
    } else {
        wifi_log(6, 0x800, 2, "no timer handle\n");
    }

    g_osi_funcs_p->_free(event);
    return handled;
}
