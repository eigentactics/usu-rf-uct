/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_rf_force_agc_enable(void)
{
    /* Return with the incoming value of a0 unchanged. */
    __asm__("ret");
}
