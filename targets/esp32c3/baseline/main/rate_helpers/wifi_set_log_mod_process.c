/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern uint32_t g_log_mod[6];

int wifi_set_log_mod_process(void *arg)
{
    const unsigned char *request = arg;
    unsigned int module = request[8];

    if (module > 6u)
        return ESP_ERR_INVALID_ARG;

    uint32_t mask = request[9];
    unsigned int enable = request[10];
    uint32_t fill = enable ? UINT32_MAX : 0u;

    if (module == 0u) {
        for (unsigned int i = 0; i < 6u; ++i)
            g_log_mod[i] = fill;
    } else {
        uint32_t *entry = &g_log_mod[module - 1u];

        if (mask == 0u)
            *entry = fill;
        else if (enable)
            *entry |= mask;
        else
            *entry &= ~mask;
    }

    return 0;
}
