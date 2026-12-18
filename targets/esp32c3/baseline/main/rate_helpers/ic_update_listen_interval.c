/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wifi_nvs_set_sta_listen_interval(uint32_t);
extern uint32_t pm_is_open(void);
extern uint32_t pm_scale_listen_interval(void);

/* Retail returns a0 to wifi_update_listen_interval_process and so to the public
 * esp_wifi_update_listen_interval(): pm_is_open()'s 0 when power management is not open,
 * otherwise whatever pm_scale_listen_interval() (a tail call) returns. Found by the snowball 07
 * api-sweep round, where the coverage image's counter stores clobbered a0 after a void body. */
uint32_t ic_update_listen_interval(uint32_t listen_interval)
{
    (void)wifi_nvs_set_sta_listen_interval(listen_interval);
    if (pm_is_open() == 0) {
        return 0;
    }
    return pm_scale_listen_interval();
}
