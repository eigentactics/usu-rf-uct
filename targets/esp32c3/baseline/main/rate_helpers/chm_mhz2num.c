/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int chm_mhz2num(uint32_t mhz, uint32_t flags)
{
    if (mhz == 2484u)
        return 14;

    if (mhz < 2484u)
        return ((int)mhz - 2407) / 5;

    if ((flags & 0x80u) == 0u)
        return -1;

    /* The subtraction wraps at 32 bits before the unsigned division. */
    uint32_t offset = mhz - 2512u;
    return (int)(offset / 20u) + 15;
}
