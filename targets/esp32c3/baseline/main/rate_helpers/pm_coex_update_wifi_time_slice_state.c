/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void pm_coex_recalculate_wifi_time_slice(uint64_t, uint32_t);

/* Request the medium for the rest of the Wi-Fi slice, or release it when
   coex_slice_timer is due within 5 ms. */
void pm_coex_update_wifi_time_slice_state(uint64_t now, uint32_t arg)
{
    const uint32_t now_lo = (uint32_t)now;

    pm_coex_recalculate_wifi_time_slice(now, arg);

    if (g_osi_funcs_p->_coex_status_get() != 0) {
        uint64_t deadline = g_pm.coex_slice_deadline;

        if (now >= deadline || deadline - now <= 4999u)
            goto stop;

        if (g_pm.reserved_21f) {
            /* Retail compares this deadline with the low word of now. */
            uint64_t limit = g_pm.reserved_238;

            if (limit <= now_lo || limit - now_lo <= 4999u)
                goto stop;
        }
    }

    g_osi_funcs_p->_coex_wifi_request(1u, 0u, (uint32_t)g_pm.wifi_slice_end - now_lo);
    return;

stop:
    g_osi_funcs_p->_coex_wifi_release(1u);
}
