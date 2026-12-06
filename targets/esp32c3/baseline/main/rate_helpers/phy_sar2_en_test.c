/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t phy_sar2_en_test(uint32_t flags)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x6000e05cu;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x6000e050u;
    uint16_t samples[8];

    if (flags & 1u)
        *control |= 0x00800000u;
    if (flags & 2u)
        *control |= 0x00200000u;
    if (flags & 4u)
        *control |= 0x00080000u;

    if (flags & 8u) {
        *status &= ~2u;
        *status |= 2u;
        while (((*status >> 24) & 7u) != 7u) {
        }
    }

    for (unsigned i = 0; i < 8; ++i) {
        uintptr_t address = (uintptr_t)0x6000e080u + 4u * i;
        samples[i] = (uint16_t)(*(volatile uint32_t *)address & 0x1fffu);
    }

    for (unsigned i = 0; i < 8; ++i)
        phy_printf("%d,", (int)samples[i]);

    uint32_t result = (uint32_t)phy_printf("\n");

    *control &= ~0x00800000u;
    *control &= ~0x00080000u;
    *control &= ~0x00200000u;

    return result;
}
