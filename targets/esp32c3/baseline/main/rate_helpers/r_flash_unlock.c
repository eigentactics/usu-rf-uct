/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_flash_unlock(void)
{
    /* Preserve the incoming a0 value as the return value. */
    __asm__("ret");
}
