/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern int pm_coex_schm_process_restart(void);

uint32_t pm_coex_restart_timeout_process(void)
{
    uint32_t status = g_osi_funcs_p->_coex_status_get();

    if (status != 0 && g_pm.coex_schm_status == 0)
        return pm_coex_schm_process_restart();
    return status;
}
