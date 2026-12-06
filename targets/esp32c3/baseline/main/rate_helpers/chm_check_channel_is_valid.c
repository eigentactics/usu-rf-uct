/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"

int chm_check_channel_is_valid(uint8_t channel)
{
    uint32_t flags;

    /* The configuration word is stored in the target's little-endian order. */
    memcpy(&flags, &g_wifi_nvs->band_mode, sizeof flags);

    if ((flags & 1u) != 0 && channel >= 1 && channel <= 14)
        return 1;

    if ((flags & 2u) == 0)
        return 0;

    if (channel >= 36 && channel <= 64)
        return (channel - 36) % 4 == 0;

    if (channel >= 100 && channel <= 144)
        return (channel - 100) % 4 == 0;

    if (channel >= 149 && channel <= 177)
        return (channel - 149) % 4 == 0;

    return 0;
}
