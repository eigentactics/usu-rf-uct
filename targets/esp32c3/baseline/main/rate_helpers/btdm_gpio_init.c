/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_gpio_matrix_out(uint32_t gpio, uint32_t signal,
                                     uint32_t invert, uint32_t invert_enable);

uint32_t btdm_gpio_init(uint32_t gpio_addr, uint32_t count)
{
    if (count == 0)
        return gpio_addr;

    const uint8_t *gpio = (const uint8_t *)(uintptr_t)gpio_addr;
    uint32_t result;

    result = btdm_gpio_matrix_out(gpio[0], 107, 0, 0);
    if (count == 1)
        return result;

    result = btdm_gpio_matrix_out(gpio[1], 108, 0, 0);
    if (count == 2)
        return result;

    result = btdm_gpio_matrix_out(gpio[2], 106, 0, 0);
    if (count == 3)
        return result;

    result = btdm_gpio_matrix_out(gpio[3], 105, 0, 0);
    if (count == 4)
        return result;

    return btdm_gpio_matrix_out(gpio[4], 102, 0, 0);
}
