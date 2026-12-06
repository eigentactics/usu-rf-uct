/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ftm_burst_dur_to_usec(uint8_t duration)
{
    if (duration < 2u || duration > 11u)
        return 0u;

    return UINT32_C(125) << (duration - 1u);
}
