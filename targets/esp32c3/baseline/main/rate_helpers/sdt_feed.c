/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t sdt_feed(void)
{
    /* Return with a0 unchanged, as in the original RV32 routine. */
    __asm__("ret");
}
