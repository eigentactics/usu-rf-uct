/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

int wifi_get_partial_ru_max_txpwr_process(void *arg)
{
    const unsigned char *bytes = arg;
    uint32_t word;

    if (bytes == NULL || bytes[8] == 0)
        return ESP_ERR_INVALID_ARG;

    memcpy(&word, bytes + 12, sizeof word);
    return word == 0 ? 258 : 0;
}
