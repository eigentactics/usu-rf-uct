/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_app_ref_init(void)
{
    /* The original returns without modifying the incoming a0. */
    register uint32_t value __asm__("a0");
    __asm__("" : "=r"(value));
    return value;
}
