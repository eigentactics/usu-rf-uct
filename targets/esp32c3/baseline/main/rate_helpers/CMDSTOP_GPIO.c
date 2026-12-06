/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ini_gpio_val[88];

typedef uint32_t gpio_word_t __attribute__((__may_alias__));

uint32_t CMDSTOP_GPIO(void)
{
    const volatile gpio_word_t *saved =
        (const volatile gpio_word_t *)(const volatile void *)ini_gpio_val;

    for (uint32_t i = 0; i < 20; ++i) {
        uint32_t value = saved[i];
        *(volatile uint32_t *)((uintptr_t)0x60009004u + 4u * i) = value;
    }

    return 19u;
}
