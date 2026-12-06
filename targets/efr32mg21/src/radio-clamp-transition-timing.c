/*
 * Reconstructed EFR32xG21 RAIL transition timing limits.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

uint32_t sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40(uint32_t delay)
{
    if (delay == 0 || delay == UINT32_MAX) {
        return delay;
    }
    if (delay < 100) {
        return 100;
    }
    return delay > 1000000 ? 1000000 : delay;
}
