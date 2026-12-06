/*
 * Reconstructed EFR32xG21 RAIL raw transmit-power accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

enum {
    TX_POWER_LEVEL_OFFSET = 43,
    TX_POWER_MODE_OFFSET = 304,
    TX_POWER_MODE_NONE = 12,
};

uint8_t sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369(void *rail_handle)
{
    const unsigned char *handle = rail_handle;
    if (handle[TX_POWER_MODE_OFFSET] == TX_POWER_MODE_NONE) {
        return UINT8_MAX;
    }
    return handle[TX_POWER_LEVEL_OFFSET];
}
