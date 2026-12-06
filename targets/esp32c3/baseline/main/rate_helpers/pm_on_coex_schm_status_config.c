/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint32_t pm_get_connectionless_status(void);

/* _coex_schm_status_bit_set is void; the original returns what it leaves in
   a0 when it skips the interval update. */
typedef uint32_t (*coex_status_a0_fn)(uint32_t type, uint32_t status);

uint32_t pm_on_coex_schm_status_config(uint32_t status)
{
    if (status == 0)
        status = pm_get_connectionless_status() != 0 ? 64u : 0u;

    g_osi_funcs_p->_coex_schm_status_bit_clear(0u, 0xffffu);
    uint32_t result =
        ((coex_status_a0_fn)(void (*)(void))g_osi_funcs_p->_coex_schm_status_bit_set)(
            0u, status);

    g_pm.coex_schm_status = status;

    uint32_t interval;
    switch (status) {
    case 0:
    case 64:
        interval = 1000u;
        break;
    case 1:
        interval = 100u;
        break;
    case 2:
        interval = g_pm.reconnect_policy_clear ? 100u : 240u;
        break;
    case 4:
        interval = g_pm.beacon_interval / 100u;
        break;
    default:
        return result;
    }

    return (uint32_t)g_osi_funcs_p->_coex_schm_interval_set(interval);
}
