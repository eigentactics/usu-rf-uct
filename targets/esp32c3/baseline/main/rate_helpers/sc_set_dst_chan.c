/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns with a0 unchanged. */
__attribute__((naked))
uint32_t sc_set_dst_chan(void)
{
    __asm__("ret");
}
