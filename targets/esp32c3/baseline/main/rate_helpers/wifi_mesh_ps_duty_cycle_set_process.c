/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void *esp_mesh_quick_funcs[];

int wifi_mesh_ps_duty_cycle_set_process(void *arg)
{
    if (g_ic.mesh_enabled == 0)
        return -1;
    typedef int (*duty_cycle_set_fn)(bool, bool, bool, uint32_t, uint32_t);
    duty_cycle_set_fn set_duty_cycle =
        (duty_cycle_set_fn)esp_mesh_quick_funcs[39];
    if (set_duty_cycle == 0)
        return -1;
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    const uint8_t *bytes = arg;
    uint32_t value12;
    uint32_t value20;
    memcpy(&value12, bytes + 12, sizeof value12);
    memcpy(&value20, bytes + 20, sizeof value20);
    return set_duty_cycle(bytes[8] != 0, bytes[9] != 0, bytes[10] != 0,
                          value12, value20);
}
