/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/debug.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
/* Retail loads a word from this symbol. */
extern volatile uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");

extern void wifi_rf_phy_enable(uint32_t interface);
extern int32_t esp_wifi_get_mode(uint32_t *mode);
extern uint32_t pm_set_state(uint32_t state);

uint32_t pm_dream(void)
{
    if (g_pm.state == PM_STATE_SLEEP) {
        wifi_rf_phy_enable(0);
        if (g_mesh_is_started != 0 && g_mesh_is_root == 0 &&
            mesh_init_ps_word != 0) {
            uint32_t mode = 0;
            if (esp_wifi_get_mode(&mode) == 0 && mode == 3 /* WIFI_MODE_APSTA */)
                wifi_rf_phy_enable(1);
        }

        uint64_t now = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
        g_pm_cnt.wake++;
        g_pm.wake_start_time = now;

        uint64_t elapsed = now - g_pm.sleep_start_time;
        g_pm_cnt.sleept += elapsed;
        g_pm_cnt.totalt += elapsed;
        g_pm.total_sleep_time += elapsed;
    }

    if (g_pm.coex_pwr_active && g_osi_funcs_p->_coex_status_get() != 0) {
        uint64_t now = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();

        if (now < g_pm.coex_slice_deadline) {
            g_osi_funcs_p->_timer_disarm(&g_pm.coex_slice_timer);
            g_osi_funcs_p->_timer_arm_us(&g_pm.coex_slice_timer,
                                         (uint32_t)g_pm.coex_slice_deadline - (uint32_t)now,
                                         false);
        } else {
            g_pm.wifi_slice = 0;
        }
    }

    return pm_set_state(PM_STATE_DREAM);
}
