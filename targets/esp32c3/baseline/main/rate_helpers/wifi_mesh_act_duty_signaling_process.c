/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void ieee80211_public_action_send_mesh_awake(void *, uint8_t, uint32_t);

int wifi_mesh_act_duty_signaling_process(void *arg)
{
    if (g_ic.mesh_enabled == 0)
        return -1;
    if (g_ic.sta_vif == NULL)
        return -1;
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    const uint8_t *request = arg;
    uint8_t duty = request[10];
    uint32_t target;
    memcpy(&target, request + 12, sizeof target);
    ieee80211_public_action_send_mesh_awake((void *)(uintptr_t)target, duty, 0);
    return 0;
}
