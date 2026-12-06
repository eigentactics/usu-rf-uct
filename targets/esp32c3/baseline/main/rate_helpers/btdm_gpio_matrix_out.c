/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns without modifying the incoming value in a0. */
__attribute__((naked))
uint32_t btdm_gpio_matrix_out(void)
{
    __asm__("ret");
}
