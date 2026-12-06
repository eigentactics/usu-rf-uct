/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns without modifying a0. */
__attribute__((naked))
uint32_t r_unloaded_area_init(void)
{
    __asm__("ret");
}
