/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void pm_on_coex_schm_status_config(uint32_t);
extern uint32_t pm_coex_schm_process_restart(void);
extern void pm_disable_disconnected_sleep_delay_timer(void);
extern uint32_t pm_update_by_connectionless_status(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);

uint32_t pm_disconnected_start(void)
{
    g_pm.wake_refs = 0;
    pm_on_coex_schm_status_config(0);

    uint32_t result = g_osi_funcs_p->_coex_status_get();
    if (result != 0)
        result = pm_coex_schm_process_restart();

    g_pm.wake_refs++;
    if (g_pm.disconnected_state == PM_DISCONNECTED_OFF)
        return result;

    pm_disable_disconnected_sleep_delay_timer();
    g_pm.on_channel = 1;
    g_pm.disconnected_state = PM_DISCONNECTED_AWAKE;
    g_pm.probing = 0;
    g_pm.connectionless_awake = 0;

    wifi_gpio_debug(3, 1);
    wifi_gpio_debug(4, 1);
    wifi_gpio_debug(5, 0);
    return pm_update_by_connectionless_status();
}
