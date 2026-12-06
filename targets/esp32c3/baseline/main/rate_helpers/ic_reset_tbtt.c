/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wDev_Reset_TBTT(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ic_reset_tbtt(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    return wDev_Reset_TBTT(a0, a1, a2, a3);
}
