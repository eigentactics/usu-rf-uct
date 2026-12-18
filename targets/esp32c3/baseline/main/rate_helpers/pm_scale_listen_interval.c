/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

extern uint32_t wifi_nvs_get_sta_listen_interval(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t pm_coex_pwr_update(void);
/* Retail ends with pm_coex_pwr_update() (itself a tail call to an OS-adapter slot, so it returns
 * that slot's a0) followed by a tail call to pm_on_sample_beacon with a0 untouched, and
 * pm_on_sample_beacon returns its entry a0 on its early paths. The value reaches
 * ic_update_listen_interval and so esp_wifi_update_listen_interval(), so it is declared and
 * passed (snowball 07 api-sweep round: the coverage image's counter stores between the two calls
 * changed it). It still compiles to a call and a bare tail call. */
extern uint32_t pm_on_sample_beacon(uint32_t);

/*
 * Round the configured listen interval (in 102400 us units) to the nearest
 * multiple or divisor of the DTIM period, in units of the AP's beacon
 * interval.
 */
uint32_t pm_scale_listen_interval(void)
{
    uint32_t configured = wifi_nvs_get_sta_listen_interval();
    uint32_t beacon_interval = g_pm.beacon_interval;
    uint32_t scaled = configured * UINT32_C(102400);

    /* RV32 DIVU returns all ones for a zero divisor. */
    uint16_t target = (uint16_t)(beacon_interval != 0
                                ? scaled / beacon_interval
                                : UINT32_MAX);
    if (target == 0)
        target = 1;

    uint32_t dtim = g_pm.dtim_period;
    uint16_t lower = target;
    uint16_t upper = target;

    if (target >= dtim) {
        /* RV32 REM returns the dividend for a zero divisor. */
        uint32_t remainder = dtim != 0 ? target % dtim : target;
        lower = (uint16_t)(target - remainder);
        upper = (uint16_t)(lower + dtim);
    } else {
        while (dtim % upper != 0)
            ++upper;
        while (dtim % lower != 0)
            --lower;
    }

    int32_t lower_distance = (int32_t)target - (int32_t)lower;
    int32_t upper_distance = (int32_t)upper - (int32_t)target;
    uint16_t selected = lower_distance < upper_distance ? lower : upper;

    if (g_pm.listen_interval != selected) {
        uint32_t current_configured = wifi_nvs_get_sta_listen_interval();
        uint32_t current_beacon_interval = g_pm.beacon_interval;

        wifi_log(6u, 4096u, 3u, "dp: %u, bi: %u, li: %u, scale listen interval from %u us to %u us", dtim, beacon_interval,
                 (uint32_t)selected,
                 current_configured * UINT32_C(102400),
                 (uint32_t)selected * current_beacon_interval);

        uint32_t sleep_type = g_pm.sleep_type;
        g_pm.listen_interval = selected;
        if (sleep_type == 2)   /* WIFI_PS_MAX_MODEM */
            g_pm.tbtt_update_pending = 1;
    }

    return pm_on_sample_beacon(pm_coex_pwr_update());
}
