/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern int wifi_init_completed(void);

int esp_wifi_eb_tx_status_success_internal(void *buffer)
{
    const uint8_t *status;

    if (wifi_init_completed() == 0)
        return 1;

    if (buffer == 0)
        return 0;

    memcpy(&status, (const uint8_t *)buffer + 44, sizeof status);
    return status[19] == 1;
}
