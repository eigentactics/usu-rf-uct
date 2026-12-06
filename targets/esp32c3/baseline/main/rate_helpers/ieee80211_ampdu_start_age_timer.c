/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int ieee80211_ampdu_start_age_timer(uint32_t delay)
{
    if (g_ic.ampdu_age_timer_running != 0)
        return 0;

    if (g_ic.ampdu_age_timer_vif_mask == 0) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 1605);
        for (;;) {
        }
    }

    g_osi_funcs_p->_timer_arm_us(g_ic.ampdu_age_timer, delay, false);
    g_ic.ampdu_age_timer_running = 1;
    return 0;
}
