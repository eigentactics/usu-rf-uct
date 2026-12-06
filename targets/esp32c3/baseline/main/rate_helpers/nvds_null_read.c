/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t nvds_null_read(void)
{
    /* The original is a bare ret, so it leaves the incoming a0 unchanged. */
    register uint32_t result __asm__("a0");
    __asm__ volatile ("" : "=r"(result));
    return result;
}
