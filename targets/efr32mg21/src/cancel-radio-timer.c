/*
 * Reconstructed EFR32xG21 RAIL protocol timer cancellation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_c9f5f82992a5491cdc5f474e9fb4397f(void *timer);
extern uint32_t sli_rail_03a02e949ccb07bdf2c116a95bc1063d(void *timer);

uint32_t sli_rail_46d4d880bf0f8a99b62c3197578ec82f(void *timer)
{
    uint32_t status = sli_rail_c9f5f82992a5491cdc5f474e9fb4397f(timer);
    if (status) {
        return status;
    }
    return sli_rail_03a02e949ccb07bdf2c116a95bc1063d(timer);
}
