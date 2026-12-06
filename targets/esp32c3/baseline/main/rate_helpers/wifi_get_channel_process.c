/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/wifi_defs.h"

extern uint8_t *chm_get_current_channel(void);

/* WIFI_IOCTL_GET_CHANNEL: arg2 and arg3 point at the primary and secondary outputs. */
int wifi_get_channel_process(void *arg)
{
    const struct wifi_ioctl_req *request = arg;
    uint8_t *primary;
    uint8_t *secondary;

    memcpy(&primary, &request->arg2, sizeof primary);
    if (primary == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&secondary, &request->arg3, sizeof secondary);
    if (secondary == NULL)
        return ESP_ERR_INVALID_ARG;

    const uint8_t *channel = chm_get_current_channel();
    *primary = channel[0];
    *secondary = channel[1];
    return 0;
}
