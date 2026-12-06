/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void pm_update_at_next_beacon(void);
extern void pm_enable_active_timer(void);
extern void pm_disable_active_timer(void);
extern void pm_dream(void);
extern void pm_set_state(uint32_t);
extern void pm_go_to_wake(uint32_t, uint32_t);
/* Void in effect; retail returns the a0 it leaves. */
extern uint32_t pm_coex_pwr_update(void);

/* sleep_type: wifi_ps_type_t (0 WIFI_PS_NONE, 1 MIN_MODEM, 2 MAX_MODEM). */
uint32_t pm_set_sleep_type(uint32_t sleep_type)
{
    struct pm *const pm = &g_pm;
    uint32_t coex = g_osi_funcs_p->_coex_status_get();

    wifi_log(6u, 0x1000u, 3u, "Set ps type: %d, coexist: %d\n", sleep_type, coex);
    if (sleep_type == 0u && g_osi_funcs_p->_coex_status_get() != 0u)
        wifi_log(6u, 0x1000u, 3u, "Coexist!!! Wi-Fi station would only keep waked when available\n");
    if (pm->started && pm->sleep_type != sleep_type)
        pm_update_at_next_beacon();

    uint8_t started = pm->started;
    uint32_t old_type = pm->sleep_type;
    pm->sleep_type = sleep_type;
    if (started && g_osi_funcs_p->_coex_status_get() != 1u) {
        if (old_type == 0u) {
            if (sleep_type == 1u || sleep_type == 2u)
                pm_enable_active_timer();
        } else if (sleep_type == 0u && (old_type == 1u || old_type == 2u)) {
            if (pm->state != PM_STATE_WAKE) {
                pm_dream();
                pm_set_state(PM_STATE_WAKE);
                pm_go_to_wake(0u, 0u);
            }
            pm_disable_active_timer();
        }
    }
    return pm_coex_pwr_update();
}
