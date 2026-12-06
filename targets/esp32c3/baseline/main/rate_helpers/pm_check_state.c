/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void pm_dream(void);
extern void pm_set_state(uint32_t state);

uint32_t pm_check_state(void)
{
    if (g_pm.sleep_type != 0 /* WIFI_PS_NONE */ ||
        g_osi_funcs_p->_coex_status_get() != 0 ||
        !g_pm.on_channel) {
        uint32_t started = g_pm.started;
        if (started != 0)
            return started;
    }

    if (g_pm.state != PM_STATE_WAKE) {
        pm_dream();
        pm_set_state(PM_STATE_WAKE);
    }

    return 0;
}
