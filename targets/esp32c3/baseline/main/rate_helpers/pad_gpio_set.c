/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t pad_gpio_set(void *pad, uint32_t enable)
{
    volatile uint32_t *reg = pad;
    uint32_t value = *reg;

    if (enable != 0) {
        *reg = value & ~UINT32_C(0x00002000);
        *reg = *reg | UINT32_C(0x00080000);
        *reg = *reg | UINT32_C(0x08000000);
        *reg = *reg & ~UINT32_C(0x10000000);
    } else {
        *reg = value & ~UINT32_C(0x08000000);
        *reg = *reg | UINT32_C(0x10000000);
    }

    return (uint32_t)(uintptr_t)pad;
}
