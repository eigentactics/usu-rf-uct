/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wifi_nvs_set_sta_listen_interval(uint32_t);
extern uint32_t pm_is_open(void);
extern uint32_t pm_scale_listen_interval(void);

void ic_update_listen_interval(uint32_t listen_interval)
{
    (void)wifi_nvs_set_sta_listen_interval(listen_interval);
    if (pm_is_open() != 0) {
        (void)pm_scale_listen_interval();
    }
}
