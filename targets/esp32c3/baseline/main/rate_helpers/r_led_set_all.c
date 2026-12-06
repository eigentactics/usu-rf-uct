/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so emit no prologue or return-value setup. */
__attribute__((naked))
uint32_t r_led_set_all(void)
{
    __asm__("ret");
}
