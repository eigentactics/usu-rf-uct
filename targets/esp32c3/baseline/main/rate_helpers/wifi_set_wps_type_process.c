/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern uint32_t *g_misc_nvs;
extern void wifi_log(int, int, int, const char *, ...);

int wifi_set_wps_type_process(void *arg)
{
    const uint8_t type = ((const uint8_t *)arg)[8];

    if (type > 8u) {
        wifi_log(1, 2, 1, "invalid wps type %d", (int)type);
        return ESP_ERR_INVALID_ARG;
    }

    g_misc_nvs[1] = type;
    return 0;
}
