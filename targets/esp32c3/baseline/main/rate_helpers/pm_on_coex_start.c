/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_coex_schm_process_restart(void);

/* Capture the RV32 a0 value left by each possible final call. */
extern uint32_t pm_update_status_a0(void)
    __asm__("pm_update_by_connectionless_status");
extern uint32_t wifi_log_a0(unsigned, unsigned, unsigned, const char *, ...)
    __asm__("wifi_log");

uint32_t pm_on_coex_start(void)
{
    if (g_pm.coex_schm_status == 0)
        pm_on_coex_schm_status_config(0);

    pm_coex_schm_process_restart();
    uint32_t result = pm_update_status_a0();

    if (g_pm.sleep_type == 0 /* WIFI_PS_NONE */) {
        result = wifi_log_a0(6, 4096, 3, "Coexist!!! Wi-Fi station would only keep waked when available\n");
        g_pm.wake_after_coex_stop = 0;
    }

    return result;
}
