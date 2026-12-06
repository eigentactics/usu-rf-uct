/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void *esp_mesh_quick_funcs[];

int wifi_mesh_ps_duty_ext_get_process(void *arg)
{
    if (g_ic.mesh_enabled == 0)
        return -1;
    typedef int (*get_duty_fn)(void *);
    get_duty_fn get_duty = (get_duty_fn)esp_mesh_quick_funcs[164 / 4];
    if (get_duty == NULL)
        return -1;
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    void *out;
    memcpy(&out, (const uint8_t *)arg + 12, sizeof out);
    if (out == NULL)
        return ESP_ERR_INVALID_ARG;
    return get_duty(out);
}
