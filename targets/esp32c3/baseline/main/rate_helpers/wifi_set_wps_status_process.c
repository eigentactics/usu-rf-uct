/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern uint32_t *g_misc_nvs;
extern void wifi_log(int, int, int, const char *, ...);

int wifi_set_wps_status_process(void *arg)
{
    uint8_t status = ((const uint8_t *)arg)[8];

    if (status > 3u) {
        wifi_log(1, 2, 1, "invalid wps status %d", (int)status);
        return ESP_ERR_INVALID_ARG;
    }

    g_misc_nvs[2] = status;
    return 0;
}
