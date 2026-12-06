/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int esp_wifi_get_sta_hw_key_idx_internal(uint32_t index, uint32_t flags)
{
    if ((flags & 32u) != 0u || (flags & 16u) == 0u)
        return 4;

    switch (index) {
    case 0u:
    case 2u:
        return 1;
    case 1u:
        return 0;
    default:
        return 4;
    }
}
