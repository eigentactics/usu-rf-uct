/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t wDevCtrl[56];

extern void noise_check_loop(uint32_t, uint32_t);
extern int32_t rom_read_hw_noisefloor(void);

uint32_t pm_noise_check(void)
{
    if (!g_pm.noise_check_enabled)
        return UINT32_MAX - 1u;

    /* The time between wakes: every beacon, DTIM or listen interval. */
    uint32_t period = g_pm.beacon_interval;
    if (g_pm.sleep_type == 1)          /* WIFI_PS_MIN_MODEM */
        period *= g_pm.dtim_period;
    else if (g_pm.sleep_type == 2)     /* WIFI_PS_MAX_MODEM */
        period *= g_pm.listen_interval;

    int32_t count = (int32_t)g_pm.tbtt_count;
    int32_t divisor = (int32_t)period;
    int32_t dividend = (int32_t)(period + UINT32_C(0x40000));

    /* RV32 DIV yields -1 on division by zero; REM yields its dividend. */
    int32_t interval = divisor == 0 ? -1 : dividend / divisor;
    int32_t remainder = interval == 0 ? count : count % interval;

    if (remainder == 0) {
        noise_check_loop(1, 1);
        uint32_t noise = (uint32_t)rom_read_hw_noisefloor();
        /* Only the low byte of the shifted result is stored. */
        wDevCtrl[47] = (uint8_t)((noise + 2u) >> 2);
    }

    return 0;
}
