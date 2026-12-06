/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void *esp_mesh_quick_funcs[];

int wifi_mesh_ps_duty_cycle_get_process(void *arg)
{
    if (g_ic.mesh_enabled == 0)
        return -1;
    typedef int (*duty_cycle_get_fn)(uint32_t, uint32_t);
    duty_cycle_get_fn get_duty_cycle =
        (duty_cycle_get_fn)esp_mesh_quick_funcs[0x98 / 4];
    if (get_duty_cycle == NULL)
        return -1;
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    const uint8_t *request = arg;
    uint32_t first, second;
    memcpy(&second, request + 20, sizeof(second));
    memcpy(&first, request + 12, sizeof(first));
    return get_duty_cycle(first, second);
}
