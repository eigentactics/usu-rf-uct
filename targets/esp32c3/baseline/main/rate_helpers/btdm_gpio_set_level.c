/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_gpio_set_level(uint32_t gpio, uint32_t level)
{
    if (gpio == UINT32_C(255))
        return gpio;

    uint32_t mask = UINT32_C(1) << (gpio & UINT32_C(31));
    uintptr_t address = level != 0 ? UINT32_C(0x60004008)
                                   : UINT32_C(0x6000400c);
    *(volatile uint32_t *)address = mask;
    return mask;
}
