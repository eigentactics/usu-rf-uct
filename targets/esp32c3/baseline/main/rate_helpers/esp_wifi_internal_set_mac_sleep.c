/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t g_mac_sleep_en;
extern void pm_mac_sleep_init(void);
extern void pm_mac_sleep_deinit(void);

int esp_wifi_internal_set_mac_sleep(uint8_t enable)
{
    int (*check)(void) = (int (*)(void))g_osi_funcs_p[1];

    if (check() == 0)
        g_mac_sleep_en = enable;

    if (enable != 0)
        pm_mac_sleep_init();
    else
        pm_mac_sleep_deinit();

    return 0;
}
