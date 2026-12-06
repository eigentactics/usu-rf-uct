/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t ram_check_noise_floor(void)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x18u);
    volatile uint32_t *const timer = (volatile uint32_t *)(uintptr_t)0x60035000u;
    volatile uint32_t *const result = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x50u);

    *control &= ~0x00800000u;
    *control |=  0x02000000u;
    *control &= ~0x02000000u;
    *control |=  0x00800000u;

    const uint32_t start = *timer;
    uint32_t timed_out = 0;

    for (;;) {
        const uint32_t status = *control;
        if ((status & 0x01000000u) != 0u || timed_out)
            break;

        const uint32_t now = *timer;
        timed_out = (uint32_t)(now - start) >= 10001u;
    }

    int32_t noise = (int32_t)(*result & 0x3ffu) - 1024;
    if (noise < -392)
        noise = -392;
    if (noise > -352)
        noise = -352;

    return (uint32_t)(timed_out ? -noise : noise);
}
