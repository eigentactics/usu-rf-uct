/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t check_noise_floor1(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6001c018u;
    volatile const uint32_t *const sample_reg =
        (volatile const uint32_t *)(uintptr_t)0x6001c050u;
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;

    *control &= ~UINT32_C(0x00800000);
    *control |=  UINT32_C(0x02000000);
    *control &= ~UINT32_C(0x02000000);
    *control |=  UINT32_C(0x00800000);

    const uint32_t start = *timer;
    int timed_out = 0;

    for (;;) {
        const uint32_t status = *control;
        if ((status & UINT32_C(0x01000000)) != 0 || timed_out)
            break;

        const uint32_t now = *timer;
        timed_out = (uint32_t)(now - start) >= UINT32_C(10001);
    }

    int32_t sample = (int32_t)(*sample_reg & UINT32_C(0x3ff)) - 1024;
    if (sample < -392)
        sample = -392;
    if (sample > -352)
        sample = -352;

    return (uint32_t)(timed_out ? -sample : sample);
}
