/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int is_non_esp_oui(const uint8_t *ie)
{
    if (ie[1] <= 3)
        return 0;

    uint32_t oui = (uint32_t)ie[2]
                 | ((uint32_t)ie[3] << 8)
                 | ((uint32_t)ie[4] << 16);

    return oui != UINT32_C(0x34fe18);
}
