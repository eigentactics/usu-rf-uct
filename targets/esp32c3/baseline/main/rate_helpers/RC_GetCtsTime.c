/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t RC_GetDuration(uint32_t, uint32_t);

uint16_t RC_GetCtsTime(uint32_t rate, uint32_t length, uint32_t extra)
{
    uint32_t overhead;

    if (rate <= 7u) {
        overhead = (rate <= 4u) ? 202u : 106u;
    } else if ((uint8_t)(rate - 41u) <= 1u) {
        overhead = 304u;
    } else {
        overhead = (rate <= 15u) ? 36u : 52u;
    }

    return (uint16_t)(RC_GetDuration(rate, length) + extra + overhead);
}
