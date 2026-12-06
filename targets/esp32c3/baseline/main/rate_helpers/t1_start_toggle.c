/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t t1_start_toggle(void)
{
    /* Leave a0 untouched and let __start_toggle return directly to the caller. */
    __asm__("li a1, 1\n\t"
            "tail __start_toggle");
}
