/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t pp_gettid(uint32_t addr)
{
    const unsigned char *frame = (const unsigned char *)(uintptr_t)addr;

    if ((frame[0] & 0x8cu) != 0x88u)
        return 16u;

    return frame[(frame[1] & 3u) == 3u ? 30u : 24u] & 0x0fu;
}
