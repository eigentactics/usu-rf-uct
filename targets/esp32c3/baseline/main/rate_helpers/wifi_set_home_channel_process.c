/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern int wifi_check_chan_param(uint8_t, uint8_t);
extern void chm_set_home_channel(const uint8_t *);

int wifi_set_home_channel_process(void *arg)
{
    const uint8_t *params = arg;
    uint8_t secondary = params[9];
    uint8_t primary = params[8];

    if (wifi_check_chan_param(primary, secondary) == 0)
        return ESP_ERR_INVALID_ARG;

    uint8_t channel[2] = { primary, secondary };
    chm_set_home_channel(channel);
    return 0;
}
