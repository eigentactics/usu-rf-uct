/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_led_init(void)
{
    /* Return without modifying a0. */
    __asm__ volatile ("ret");
}
