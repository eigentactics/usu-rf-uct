/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_set_sta_beacon_filter(uint32_t filter)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60033004u;
    uint32_t old = *reg;
    *reg = (old & 0xf800ffffu) | ((filter << 16) & 0x07ff0000u);
}
