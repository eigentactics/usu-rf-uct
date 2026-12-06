/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t sw_cca_test(uint32_t arg0, uint32_t arg1)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60031018u;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x60031014u;
    volatile uint32_t *const cca = (volatile uint32_t *)(uintptr_t)0x60031360u;

    *control = *control | 0x00080000u;
    *cca = (*cca & ~0x000007f0u) | ((arg0 << 4) & 0x000007f0u);
    *cca = (*cca & ~0x0000000fu) | (arg1 & 0x0000000fu);
    *cca = *cca | 0x00000800u;

    while ((*status & 0x00080000u) == 0u) {
    }

    *cca = *cca & ~0x00000800u;
    *control = *control | 0x00080000u;

    int sample = (int)((*cca >> 12) & 0xffu);
    if (sample >= 128)
        sample -= 256;

    return (uint32_t)phy_printf("%d\n", sample);
}
