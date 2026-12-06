/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t snap_elapsed_ms(uint32_t end, uint32_t start)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    const uint32_t wrapped = (end - start) & mask;
    const int32_t delta = wrapped <= UINT32_C(0x08000000)
        ? (int32_t)wrapped
        : -(int32_t)((start - end) & mask);

    return (uint32_t)((delta * 5) / 16);
}
