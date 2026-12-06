/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_get_stack_usage(void)
{
    /* The original is just `ret`, so it returns the incoming value of a0. */
    register uint32_t result __asm__("a0");
    __asm__ volatile ("" : "=r" (result));
    return result;
}
